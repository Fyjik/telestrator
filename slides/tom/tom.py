"""Native Telestrator Slides, hosted locally, with one streaming Codex author."""

import argparse
import json
import os
from pathlib import Path
import socket
import tempfile
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
import re
import signal
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent.parent  # slides/
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]
import fast_agent
from inking import Inking
from plot_tool import expand
from tom_brief import LOOKS, instructions
from picture_search import PictureSearch
from tom_address import ADDRESS, CORRECTION, bare

AUTHOR = {"name": "Tom", "role": "author", "bridge": True}

# Interrupt for direct addresses and clear requests for visual changes.
# The server still delivers softer cues to the author on its next normal pull.
ASK_DRAWING = re.compile(
    r"(?i)\b(?:could|will|can|would) (?:you|the board) (?:please )?(?:draw|go back|show|zoom|circle|bring|mark|erase|highlight|speed up)\b|\b(?:previous|next|new) slide\b"
)


class Flight:
    def __init__(self, key, room, sid, through, partial):
        self.key, self.room, self.sid = key, room, sid
        self.cursor = through
        self.consumed = 0
        self.partial = partial
        self.retry_signal = None
        self.retry_count = 0
        self.uncertain = False
        self.pending = []
        self.posted = []
        self.started = time.monotonic()
        self.obsolete = False
        self.sending = threading.Event()
        self.sending.set()


class Ops(fast_agent.Pieces):
    def __init__(self, send):
        super().__init__(send, require_op=True)


class Tom:
    def __init__(
        self,
        port=8830,
        refs=None,
        log=None,
        model=None,
        *,
        commons=True,
        opening_look=None,
        private=False,
        attach=None,
    ):
        self.attached = bool(attach)
        self.author = dict(AUTHOR, name=attach or AUTHOR["name"])
        fast_agent.on_link = lambda slow: self._looking(slow, "link")
        self.private = bool(private)
        self.port = int(port)
        self.base = f"http://127.0.0.1:{self.port}/"
        self.url = self.base + "?go=1&clean=1&mic=0"
        # The browser's own recogniser: no key, no cost. Live transcription is asked for, on the page.
        self.live_url = self.base
        self.model = model or fast_agent.MODEL
        self.refs = Path(refs).resolve() if refs else None
        self.log = Path(log).resolve() if log else None
        self.room = "tom:" + str(uuid.uuid4())
        self.spare = self._warming_spare = None
        self._spare_lock = threading.Lock()
        self.opening_look = opening_look
        self.system = instructions(commons, opening_look)
        self.search = PictureSearch(self.request, ROOT) if commons else None
        self.server = self.worker = None
        self.hears = False
        self.hear_always = os.environ.get("TOM_HEAR") == "always"
        self.heard_at = time.monotonic()
        self.sound_dir = None
        self.stopped = threading.Event()
        self.available = False
        self.timing = {}
        self.issue = None
        self.saved_refs = []
        self.seq = 0
        self.unfinished = None
        self._loglock = threading.Lock()
        self._watching = threading.Event()
        self.watcher = self.flight = None
        self.pages = {}
        self.last_elapsed = None
        self.first_ink = []

    def _record(self, event, **values):
        if not self.log or self.private:
            return
        with self._loglock:
            with self.log.open("a") as out:
                out.write(
                    json.dumps(
                        dict(at=time.time(), event=event, **values), ensure_ascii=False
                    )
                    + "\n"
                )

    def request(self, path, data=None, timeout=5):
        body = (
            json.dumps(data, ensure_ascii=False).encode() if data is not None else None
        )
        req = urllib.request.Request(
            self.base + path, data=body, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=timeout) as fp:
            reply = json.load(fp)
        if path == "turn" and isinstance(reply, dict):
            # The switch can be flipped on the page mid-talk. The server says so on every turn.
            self.private = bool(reply.get("private_session"))
        return reply

    def _wake(self, sid):
        if self.available and not self.stopped.is_set() and self.sid == sid:
            self.request(
                "turn", dict(self.author, research_ready=True, expected_talk=sid), timeout=2
            )

    def _warm(self, room):
        if self.stopped.is_set() or room != self.room:
            return
        try:
            fast_agent.warmup(room, self.system, self.model, web_search=self.search is not None)
        except Exception as exc:
            self._record("warm_error", message=str(exc)[:120])
        finally:
            if self.stopped.is_set() or room != self.room:
                fast_agent.cancel(room)

    def _spare(self):
        """Opens the next talk's conversation ahead of time.

        A new talk is a new conversation, and opening one takes three to five
        seconds: the speaker's first sentences. With one kept ready, the first
        turn of a talk is as quick as any other.
        """
        # A reset can arrive while the last warmup is still in flight. Only
        # one worker may own the spare, even before it is ready to use.
        with self._spare_lock:
            if self.stopped.is_set() or self.spare or self._warming_spare:
                return
            room = self._warming_spare = "tom:" + str(uuid.uuid4())
        ready = False
        try:
            fast_agent.warmup(room, self.system, self.model, web_search=self.search is not None)
            ready = True
        except Exception as exc:
            self._record("warm_error", message=str(exc)[:120])
        with self._spare_lock:
            self._warming_spare = None
            if ready and not self.stopped.is_set():
                self.spare = room
                return
        fast_agent.cancel(room)

    def hear(self, text, final=True):
        return self.request(
            "say", {"text": str(text), "final": bool(final), "how": "realtime"}
        )

    def _launch_board(self):
        with socket.socket() as check:
            if check.connect_ex(("127.0.0.1", self.port)) == 0:
                raise OSError(f"Port {self.port} is in use.")
        env = dict(
            os.environ,
            SLIDES_LOCAL_ONLY="1",
            SLIDES_MANAGED_TOM="1",
            SLIDES_OPENING_LOOK=self.opening_look or "",
            SLIDES_PYTHON=sys.executable,
            SLIDES_PORT=str(self.port),
            SLIDES_REFS=str(
                self.refs or ROOT / "sessions" / self.room.replace(":", "-") / "norefs"
            ),
        )
        if self.private:
            env["SLIDES_PRIVATE"] = "1"
        if self.log:
            self.log.parent.mkdir(parents=True, exist_ok=True)
            env["SLIDES_TIMELINE"] = str(self.log)
        try:
            import imageio_ffmpeg

            env["SLIDES_FFMPEG"] = imageio_ffmpeg.get_ffmpeg_exe()
        except (ImportError, RuntimeError):
            pass
        self.server = subprocess.Popen(
            [sys.executable, "-B", str(ROOT / "server.py"), str(self.port)],
            cwd=ROOT,
            env=env,
            stdin=subprocess.DEVNULL,
        )
        for _ in range(900):
            if self.server.poll() is not None:
                raise RuntimeError("Telestrator could not start.")
            try:
                return self.request("state", timeout=0.4)
            except OSError:
                time.sleep(0.1)
        raise RuntimeError("Telestrator startup timed out.")

    def start(self):
        if self.worker or self.server:
            raise RuntimeError("Already started.")
        if not fast_agent.available():
            raise RuntimeError("Open the configured author client first.")
        if self.refs and not self.refs.is_dir():
            raise ValueError("Provide a folder of slide images.")
        try:
            try:
                state = self.request("state") if self.attached else self._launch_board()
            except urllib.error.URLError as error:
                raise RuntimeError(f"No board is running at {self.base}: start it first (slides/start.sh).") from error
            if self.attached and (state.get("author") or state.get("stopped")):
                raise RuntimeError("The board already has an author or has stopped.")
            if self.attached:
                self.refs = (ROOT / (os.environ.get("SLIDES_REFS") or "refs")).resolve()
            self.sid = state["talk"]
            self.private = bool(state.get("private", self.private))
            self.timing = fast_agent.warmup(self.room, self.system, self.model, web_search=self.search is not None)
            # A model that takes audio may ask to hear the room; the page then keeps
            # the last minute and a half of sound in the server's memory for it.
            self.hears = bool(self.timing.get("audio")) and os.environ.get("TOM_HEAR") != "0"
            # Register only after a real reply. Both the presenter and go.py
            # take the author's presence as permission to start talking.
            engine = {k: self.timing[k] for k in ("model", "tier")}
            if self.timing.get("speed_fallback"):
                engine["speed_fallback"] = True
            registration = self.request("turn", dict(self.author, post_only=True, ops=[], engine=engine, join=self.attached))
            if registration.get("busy"):
                raise RuntimeError("The board already has an author.")
            self.available = True
            if self.hears:
                self.request("hearing", {"on": True})
            self._record("ready", **self.timing)
            threading.Thread(target=self._spare, daemon=True).start()
            self.worker = threading.Thread(
                target=self.run, daemon=True, name=f"tom-{self.port}"
            )
            self.watcher = threading.Thread(
                target=self._watch, daemon=True, name=f"tom-speech-{self.port}"
            )
            self.watcher.start()
            self.worker.start()
            return self
        except BaseException:
            self.close()
            raise

    def _resolve_images(self, data, inspect=None):
        """Keep the current reference index across turns and Codex renewals."""
        paths, labels = [], []

        def attach(path, directory, label):
            if not path or not directory:
                return False
            p = Path(path).resolve()
            if (
                p.is_relative_to(directory.resolve())
                and p.is_file()
                and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
                and len(paths) < 6
                and sum(f.stat().st_size for f in paths) + p.stat().st_size < 15_000_000
            ):
                paths.append(p)
                labels.append(label)
                return True
            return False

        refs = data.pop("references", None) or data.pop("references_new", None)
        if refs and self.refs:
            # Both initial and incremental bridge packets are complete indexes.
            self.pages.clear()
            self.saved_refs = refs.get("decks", [])
            for deck in self.saved_refs:
                folder = deck.pop("page_images", None)
                for pg in deck.get("pages", []):
                    image = pg.pop("img", None)
                    if folder and image:
                        self.pages[deck["deck"], str(pg["page"])] = Path(folder) / image
            data["references"] = self.saved_refs
            sheet = refs.get("contact_sheet") or {}
            if not inspect and not (
                len(self.pages) > 5
                and attach(
                    sheet.get("path"),
                    self.refs,
                    sheet.get("order") or "Reference overview",
                )
            ):
                for (name, pg), p in list(self.pages.items())[:5]:
                    attach(p, self.refs, f"{name}, page {pg}")
        elif self.saved_refs:
            data["available_decks"] = [
                {"deck": d["deck"], "pages": len(d.get("pages", []))}
                for d in self.saved_refs
            ][:80]
        if self.search:
            self.search.collect(data, attach)
            if inspect and inspect[0] in self.search.results:
                item = self.search.results[inspect[0]]
                attach(self.search.root / item["src"][4:], self.search.root, inspect[0])
                inspect = None
        if inspect:
            name, pg = inspect
            if not attach(
                self.pages.get((name, str(pg))), self.refs, f"{name}, page {pg}"
            ):
                data.setdefault("warnings", []).append(
                    "Reference page unavailable. Ask for refs to see the current index."
                )
        pic = data.pop("a_picture_of_the_board", None)
        if pic and not attach(
            pic.get("path"),
            ROOT / "shots",
            "Current board with recent speech below it, for your eyes only",
        ):
            data.setdefault("warnings", []).append(
                "Current board image unavailable. Use the board listing."
            )
        if paths:
            data["image_order"] = labels
        return paths

    def _watch(self):
        """Observe settled phrases without advancing the author's native cursor."""
        while not self.stopped.is_set():
            if not self._watching.wait(0.5):
                continue
            active = self.flight
            if active is None:
                continue
            try:
                reply = self.request(
                    "words?"
                    + urlencode(dict(after=active.cursor, wait=0.65, talk=active.sid)),
                    timeout=3,
                )
                if self.flight is not active or self.stopped.is_set():
                    continue
                if reply["talk"] != active.sid or reply.get("stop"):
                    active.obsolete = True
                    self._watching.clear()
                    fast_agent.cancel(active.room)
                    continue
                self._follow(active, reply)
            except Exception as exc:
                if not self.stopped.is_set():
                    self._record("watch_error", message=str(exc)[:120])
                    self.stopped.wait(0.3)

    def _follow(self, active, reply):
        phrases = reply["phrases"]
        active.cursor = reply["next"]
        fresh = [p["text"] for p in phrases]
        if fresh and active.partial:
            # A final is often the very request GPT is already working on.
            # Send changed wording in full. Leave the native cursor untouched.
            # In a group it can settle as several, one for each voice.
            prior = re.findall(r"\w+", active.partial.casefold())
            while fresh and prior:
                settled = re.findall(r"\w+", bare(fresh[0]).casefold())
                if settled != prior[:len(settled)]:
                    prior = []
                    break
                fresh.pop(0)
                prior = prior[len(settled):]
            active.partial = " ".join(prior)
        active.pending.extend(fresh)
        direct = next((t for t in reversed(fresh) if ADDRESS.search(bare(t))), None)
        correction = next((t for t in reversed(fresh) if CORRECTION.search(t)), None)
        request = next((t for t in reversed(fresh) if ASK_DRAWING.search(bare(t))), None)
        if direct or correction or request:
            active.retry_signal = (direct, correction, request)
            active.retry_count = 0
            active.uncertain = False
        elif active.retry_signal:
            direct, correction, request = active.retry_signal
        # A busy classroom isn't an instruction to discard an unfinished
        # drawing. Ordinary speech is already queued for Tom's next turn.
        if not (direct or correction or request):
            return
        new = " ".join(active.pending)
        if active.obsolete or self.flight is not active:
            return
        cue = {
            "new": new[-5000:],
            "still_speaking": reply.get("unfinished", "")[:1200],
            "already_committed": list(active.posted)[-15:],
            "seconds_into_turn": round(time.monotonic() - active.started, 1),
            "delivery": "Fresh input during your turn. Only completed operations reached the room. Anything unfinished was discarded. Resume with a fresh JSON array. Keep useful work. If a picture got cut off, try sending its outline and details as separate operations in this array.",
        }
        if direct:
            self.answering = True
            cue["addressed_to_you"] = direct
        elif correction:
            cue["correction"] = correction
        elif request:
            cue["perhaps_to_you"] = request
        active.sending.clear()
        try:
            try:
                accepted = fast_agent.steer(active.room, cue, turn_key=active.key)
            except fast_agent.AgentError:
                active.uncertain = True
                accepted = False
            # A request can arrive while Codex is opening the turn. Retry
            # a definite refusal twice, never an unconfirmed delivery.
            active.retry_count += 1
            if accepted or active.uncertain or active.retry_count >= 3:
                active.retry_signal = None
            if accepted:
                active.consumed = active.cursor
                active.pending.clear()
            self._record(
                "steer",
                n=active.key,
                accepted=accepted,
                upto=active.cursor,
                reason="address"
                if direct
                else "correction"
                if correction
                else "request",
            )
        finally:
            active.sending.set()

    def _sound(self, seconds):
        """The room's last seconds as a WAV file for the model, or None when there is none."""
        if not getattr(self, "hears", False):
            return None
        try:
            with urllib.request.urlopen(f"{self.base}heard?s={seconds:g}", timeout=5) as fp:
                raw = fp.read()
        except OSError:
            return None
        if raw[:4] != b"RIFF":
            return None
        if self.sound_dir is None:
            self.sound_dir = tempfile.TemporaryDirectory(prefix="tom-sound-")
        path = Path(self.sound_dir.name) / "room.wav"
        path.write_bytes(raw)
        return path

    def _looking(self, busy, what="looking"):
        """Let the room see that something is being looked up, or that the connection is slow; the drawing never waits for it."""
        def tell():
            try:
                self.request("turn", {**self.author, what: busy, "expected_talk": self.sid}, timeout=3)
            except Exception:
                pass
        threading.Thread(target=tell, daemon=True).start()

    def _turn(self, data, inspect=None, hear=None):
        self.seq += 1
        n = self.seq
        flight = Flight(
            n, self.room, self.sid, data.pop("heardThrough"), data.get("unfinished", "")
        )
        images = self._resolve_images(data, inspect)
        asked = bool(hear)
        if not hear and self.hears and self.hear_always:
            # Listening throughout: every turn carries the sound since the last one,
            # so the model hears the talk itself and the words are only a guide.
            hear = max(3, min(20, round(time.monotonic() - self.heard_at + 1)))
        if hear:
            sound = self._sound(hear)
            self.heard_at = time.monotonic()
            if sound:
                images = [*images, sound]
                data["sound_of_the_room"] = (
                    f"Attached: the room's own sound, about the last {hear:g} seconds, ending now."
                    if asked
                    else f"Attached: the room's own sound since your last turn, about {hear:g} seconds. "
                    "The words in this turn are a recogniser's guess at the same speech: where the two differ, trust your ears."
                )
            elif not asked:
                pass
            else:
                data.setdefault("warnings", []).append(
                    "No sound of the room is available just now. Work from the words."
                )
        if "recovery" in data and self.saved_refs:
            data.setdefault("references", self.saved_refs)
        due = {}
        received = flight.started
        if self.last_elapsed is not None:
            data["secondsSpentOnLastTurn"] = round(self.last_elapsed, 1)
        if self.first_ink:
            data.setdefault("timing", {})["turn_to_first_op_s"] = round(
                statistics.median(self.first_ink), 2
            )
        self._record("input", n=n, payload=data, images=len(images))

        measured = started = False

        def post(batch):
            nonlocal measured
            if self.stopped.is_set() or flight.obsolete:
                return
            out = self.request(
                "turn",
                dict(
                    self.author,
                    ops=batch,
                    post_only=True,
                    expected_talk=flight.sid,
                ),
                timeout=9,
            )
            if out.get("ignored"):
                flight.obsolete = True
                return
            if out.get("warnings"):
                self._record("warnings", n=n, warnings=out["warnings"])
                self.issues.extend(out["warnings"])
            for op in batch:
                if op["op"] not in ("plan", "cue", "unhold") and not op.get(
                    "hold"
                ):
                    # A change of surface or removal of the listening dots
                    # can be many seconds ahead of the first actual ink.
                    if not measured and not out.get("warnings") and op["op"] not in (
                        "look", "wipe", "erase", "slide"
                    ):
                        measured = True
                        self.first_ink = (
                            self.first_ink + [time.monotonic() - received]
                        )[-9:]
                flight.posted.append(
                    {
                        k: str(op[k])[:120]
                        for k in ("op", "kind", "id", "text", "title", "hold")
                        if k in op
                    }
                )

        # An untitled page and its first picture may be many seconds apart
        # on the wire. Publish them together so the room keeps the old view.
        next_page = []

        def emit(op):
            name = op["op"]
            if name in ("search", "research"):
                if self.search:
                    self.search.wake = lambda sid=flight.sid: self._wake(sid)
                err = self.search.start(op) if self.search else "Web search is off."
                if err:
                    self.issues.append(err)
                return
            try:
                op = expand(op)
            except ValueError as error:
                self.issues.append(str(error))
                return
            op.pop("src", None)
            if op.get("kind") == "image" and str(op.get("ref", "")).startswith(
                "commons-"
            ):
                if not self.search or not self.search.use(op):
                    self.issues.append("Use a returned image ref from picture_results.")
                    return
            if name == "listen":
                try:
                    if "seconds" in op:
                        due.update(
                            pull="wait", parg=max(0.5, min(12, float(op["seconds"])))
                        )
                    elif "words" in op:
                        due.update(pull="words", parg=max(1, min(25, int(op["words"]))))
                    elif op.get("pause"):
                        due.update(pull="pause")
                    elif isinstance(op.get("until"), str) and op["until"].strip():
                        due.update(pull="until", parg=op["until"][:120])
                    else:
                        raise ValueError()
                except (ValueError, OverflowError, TypeError):
                    self.issues.append("listen accepts seconds, words, pause or until.")
            elif name == "continue":
                due.update(immediate=True, force=True)
            elif name == "see":
                due.update(see=True, immediate=True, force=True)
            elif name == "hear":
                try:
                    seconds = max(3.0, min(60.0, float(op.get("seconds", 15))))
                except (TypeError, ValueError):
                    seconds = 15.0
                due.update(hear=seconds, immediate=True, force=True)
            elif name == "refs":
                due.update(refs=True, immediate=True, force=True)
            elif name == "inspect":
                due.update(
                    inspect=(str(op.get("ref", "")), str(op.get("page", 1))),
                    immediate=True,
                    force=True,
                )
            elif op.get("kind") == "image" and not op.get("ref"):
                self.issues.append(
                    "Use a returned picture ref or a supplied page, or draw it yourself."
                )
            elif name == "slide" and set(op) <= {"op", "how"}:
                next_page[:] = [op]
            elif next_page and name == "look":
                next_page.append(op)
            else:
                post(next_page + [op])
                next_page.clear()

        # A picture goes up while it is being written: its first shapes as soon
        # as they are whole, then the rest.
        inking = Inking(emit)
        reader = Ops(lambda op: [emit(part) for part in inking.rest(op)])

        def stream(chunk):
            nonlocal started
            if not started and chunk:
                started = True
                self._record("first_delta", n=n, elapsed=time.monotonic() - received)
            reader.feed(chunk)
            if reader.pending and not flight.obsolete:
                inking.feed(reader.pending)

        def reset():
            # A steer can arrive in the middle of a JSON string. Preserve
            # published objects, drop only the unfinished object and draft.
            reader.clear()
            inking.clear()
            next_page.clear()
            due.clear()
            self._record("reset_pen", n=n)

        self.flight = flight
        self._watching.set()
        try:
            answer = fast_agent.generate(
                flight.room,
                self.system,
                data,
                model=self.model,
                on_delta=stream,
                web_search=self.search is not None,
                on_search=lambda item: self._record("web_search", n=n, query=item.get("query")),
                on_looking=self._looking,
                images=images,
                on_reset=reset,
                turn_key=n,
                timeout=50,
            )
        except Exception:
            if flight.obsolete:
                return {"immediate": True}
            raise
        finally:
            self._watching.clear()
            self.flight = None
            flight.sending.wait(0.15)
        if flight.obsolete or self.stopped.is_set():
            return {"immediate": True}
        if not reader.n and answer.strip():
            reader.clear()
            reader.feed(answer)
        # Incremental ink may already be on the board. Speech that was steered
        # in counts as heard only after a complete, valid response.
        try:
            parsed = fast_agent.parse_reply(answer)
            if not isinstance(parsed, list) or len(parsed) != reader.n:
                reader.invalid = True
        except ValueError:
            reader.invalid = True
        if reader.pending.strip() or reader.invalid:
            unread = " ".join([*reader.lost, reader.pending]).strip()
            self.issues.append(
                "A drawing command was incomplete or invalid. Check what landed before continuing."
                + (" Not drawn: " + unread[:200] if unread else "")
            )
            self._record("parse_error", n=n, unread=unread[:400])
            due.clear()
        else:
            if next_page:
                post(next_page)
            if flight.consumed:
                due["consumed"] = flight.consumed
        self.last_elapsed = time.monotonic() - received
        self._record(
            "answer", n=n, elapsed=self.last_elapsed, count=reader.n, answer=answer
        )
        return due

    def run(self):
        self.issues = []
        due = {}
        quiet = 0
        retry = missed_address = None
        self.answering = False      # someone who spoke to Tom is still being answered
        failures = 0
        delayed_refs = None
        last_approach = None
        while not self.stopped.is_set():
            try:
                again = due.pop("force", False)
                timed = due.get("pull") == "wait"
                inspect = due.pop("inspect", None)
                hear = due.pop("hear", None)
                if self.issues or again:
                    due["immediate"] = True
                self.answering &= bool(again)
                # The words that come meanwhile are in the turn it then takes. Someone who speaks to Tom ends the rest,
                # and there is none until they have their answer.
                due["rest"] = 0 if missed_address or self.answering else round(fast_agent.allowance.ease(), 1)
                asked_at = time.monotonic()
                data = self.request(
                    "turn",
                    dict(self.author, ops=[], expected_talk=self.sid, **due),
                    timeout=120,
                )
                due = {}
                if hear:        # as far back as when it asked
                    hear += time.monotonic() - asked_at
                if data.get("ignored"):
                    data = self.request(
                        "turn", dict(self.author, ops=[], immediate=True), timeout=5
                    )
                if data.get("stop") or self.stopped.is_set():
                    return
                if data["talk"] != self.sid:
                    self.sid = data["talk"]
                    fast_agent.cancel(self.room)
                    with self._spare_lock:
                        ready, self.spare = self.spare, None
                        self.room = ready or "tom:" + str(uuid.uuid4())
                    self.unfinished = None
                    self.last_elapsed = None
                    self.first_ink.clear()
                    if self.search:
                        self.search = PictureSearch(self.request, ROOT)
                    self.saved_refs = []
                    self.pages.clear()
                    self.issues = []
                    retry = missed_address = inspect = delayed_refs = None
                    self.answering = False
                    last_approach = None
                    again = timed = False
                    quiet = failures = 0
                    self._record("reset", sid=self.sid)
                    # A new talk is a new conversation: have it open before the first
                    # words, and the one after it opened behind the scenes.
                    if not ready:
                        threading.Thread(
                            target=self._warm, args=(self.room,), daemon=True
                        ).start()
                    threading.Thread(target=self._spare, daemon=True).start()
                if self.issues:
                    data["warnings"] = (data.get("warnings", []) + self.issues)[:6]
                    self.issues = []
                unfinished = data.get("unfinished")
                new = any(
                    data.get(k)
                    for k in (
                        "new",
                        "ended",
                        "addressed_to_you",
                        "perhaps_to_you",
                        "the_talk_moved_on",
                        "the_room_is_quiet",
                    )
                ) or (unfinished and self.unfinished != unfinished)
                self.unfinished = unfinished
                result_ready = self.search and not self.search.ready.empty()
                if (
                    not new
                    and (retry is None or failures > 2)
                    and not result_ready
                    # What the author asked for itself it gets, for as long as anyone could
                    # still be watching; an empty room is not drawn to all night.
                    and not (again and quiet < 20 or (timed or data.get("warnings")) and quiet < 3)
                ):
                    # A room may sit open for a long time before the speaker starts.
                    # Don't consume the slides on a silent housekeeping poll.
                    delayed_refs = (
                        data.get("references_new")
                        or data.get("references")
                        or delayed_refs
                    )
                    continue
                if delayed_refs is not None and not (
                    data.get("references_new") or data.get("references")
                ):
                    data["references"] = delayed_refs
                delayed_refs = None
                quiet = 0 if new else quiet + 1
                address = data.get("addressed_to_you")
                if retry is not None:
                    data["unanswered_speech"] = retry
                    if missed_address and not address:
                        data["addressed_to_you"] = missed_address
                    data["recovery"] = (
                        "A request failed. Check what already landed and whether anything "
                        "the speaker asked for still needs doing. Continue from the board as it is."
                    )
                # Keep unhandled speech if the model connection fails after
                # the server has advanced the delivery cursor.
                missed_address = address or missed_address
                settled = str(data.get("new") or "")
                # The address is often the same utterance as the final transcript.
                extra = address if address and address not in settled else None
                retry = " ".join(
                    str(x) for x in (retry, settled, unfinished, extra) if x
                )[-4000:]
                # Silent polls mustn't eat the preference. Give it once to the
                # conversation, so a later spoken request can take its place.
                approach = data.get("starting_approach")
                if approach == last_approach and "recovery" not in data:
                    data.pop("starting_approach", None)
                try:
                    due = self._turn(data, inspect, hear)
                    last_approach = approach
                finally:
                    # The room's sound is on disk only for the turn that asked for it.
                    if self.sound_dir is not None:
                        (Path(self.sound_dir.name) / "room.wav").unlink(missing_ok=True)
                self.answering |= bool(missed_address)
                retry = missed_address = None
                self.issue = None
                failures = 0
            except Exception as ex:
                if self.stopped.is_set():
                    return
                if self.attached and isinstance(ex, OSError):
                    try:
                        self.request("state", timeout=1)
                    except OSError:
                        return  # the board that invited us has closed
                self.issue = str(ex)
                self._record("error", message=self.issue)
                print("Telestrator author:", self.issue, file=sys.stderr, flush=True)
                failures += 1
                if self.stopped.wait(min(8, 0.6 * 2 ** min(failures - 1, 4))):
                    return
                due = {"immediate": True, "force": True} if failures <= 2 else {}
                if failures == 1 and retry is not None:
                    # A partly drawn scene is easier to resume with the actual view.
                    due["see"] = True
                # After repeated failures, wait for speech instead of spinning.
                # Keep the missed words for the next successful turn.

    def close(self):
        self.stopped.set()
        self._watching.set()
        if self.attached and self.available:
            try:
                if self.hears:
                    self.request("hearing", {"on": False}, timeout=1)
                self.request("turn", dict(self.author, ops=[], bye=True), timeout=1)
            except OSError:
                pass
        self.available = False
        if self.sound_dir is not None:
            self.sound_dir.cleanup()
            self.sound_dir = None
        active = self.flight
        if active:
            active.obsolete = True
        with self._spare_lock:
            spare = self.spare or self._warming_spare
            self.spare = None
        fast_agent.cancel(self.room)
        if spare:
            fast_agent.cancel(spare)
        if self.server and self.server.poll() is None:
            try:
                self.request("stop", timeout=0.6)
                if sys.platform == "win32":  # terminate() won't run server cleanup
                    self.request("private", {"end": True, "leaving": True})
                    self.request("deck", {"leaving": True}, timeout=600)
            except Exception:
                pass
            self.server.terminate()
            try:
                self.server.wait(timeout=600)  # allow long handouts and queued exports to finish
            except subprocess.TimeoutExpired:
                self.server.kill()
                self.server.wait()
        self.server = None
        for t in (self.worker, self.watcher):
            if t and t != threading.current_thread():
                t.join(timeout=1)
        fast_agent.cancel(self.room)

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.close()


def source_notes(log):
    """Extract the operator's source list from completed events, off the live path."""
    pictures, notes = {}, {}
    with Path(log).open() as events:
        for line in events:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("event") == "op":
                item = row.get("op", {})
                link = str(item.get("source", ""))
                if item.get("kind") == "image" and link.startswith(
                    "https://commons.wikimedia.org/wiki/File:"
                ):
                    pictures[link] = item.get("credit") or "Wikimedia Commons"
            if row.get("event") == "input":
                for result in row.get("payload", {}).get("web_results", []):
                    for src in result.get("sources", []):
                        link = src.get("url", "")
                        if link.startswith("https://"):
                            notes[link] = src.get("title") or "Reference"
    lines = []
    for title, group in (
        ("Images shown", pictures),
        ("Background reading returned to Tom · may be unused", notes),
    ):
        if group:
            lines.extend([title, ""])
            for link, label in group.items():
                lines.extend([" ".join(str(label).split()), link, ""])
    if lines:
        path = Path(log).with_suffix(".sources.txt")
        with path.open("x", encoding="utf-8") as out:
            out.write("\n".join(lines))
        return path


def open_board(url):
    """The listening page, in Chrome where there is one: its recogniser is the free ear."""
    if sys.platform == "darwin":
        for app in ("Google Chrome", "Microsoft Edge"):
            if subprocess.run(["open", "-a", app, url], check=False, stderr=subprocess.DEVNULL).returncode == 0:
                return
    import webbrowser

    for name in ("google-chrome", "chrome", "chromium", "windows-default"):
        try:
            if webbrowser.get(name).open(url):
                return
        except webbrowser.Error:
            pass
    webbrowser.open(url)


def main():
    signal.signal(signal.SIGTERM, signal.default_int_handler)     # stopped by a launcher or another author taking over: leave as Control-C does, and stop asking for the room's sound
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8830)
    parser.add_argument("--attach", metavar="NAME", help="Join a running board as its streaming author. The board keeps its own settings and lifetime.")
    parser.add_argument(
        "--model",
        choices=fast_agent.MODELS,
        default=fast_agent.MODEL,
    )
    parser.add_argument("--refs", type=Path)
    parser.add_argument(
        "--opening-look", choices=LOOKS, help="Initial surface, free for Tom to change."
    )
    parser.add_argument("--log", type=Path)
    parser.add_argument(
        "--commons",
        "--search",
        dest="commons",
        default=True,
        action=argparse.BooleanOptionalAction,
        help="Enable public web and Commons search. Use --no-search for a private subject.",
    )
    parser.add_argument(
        "--private",
        action="store_true",
        help="A private session: no record of the talk is kept on this computer. The page has the same switch.",
    )
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    if args.attach and (args.refs or args.private or args.log or args.open or args.opening_look):
        parser.error("Configure recording, materials and opening preferences on the existing board.")
    # Interactive launch only. Headless authors and Lab runs do not hold the display.
    os.environ["SLIDES_PRESENTING"] = "1"
    log = args.log or ROOT / "sessions" / (
        time.strftime("%y%m%d-%H%M%S") + "-native.jsonl"
    )
    if args.attach:
        log = None  # The existing board owns the record and its privacy switch.
    if args.commons:
        print(
            "Tom can look up public topics on the web and Wikimedia Commons. Use --no-search for confidential subjects."
        )
    if args.private:
        print("Private session: no record of this talk will be kept on this computer.")
    print(
        "Getting the board ready · connecting to "
        + ("the best model this Codex offers" if args.model == "auto" else args.model)
        + "…",
        flush=True,
    )
    with Tom(
        args.port,
        args.refs,
        log,
        args.model,
        commons=args.commons,
        opening_look=args.opening_look,
        private=args.private,
        attach=args.attach,
    ) as app:
        print(
            "Listening screen",
            app.live_url,
            "\nAudience",
            app.url,
            "\nModel",
            app.timing,
            flush=True,
        )
        if args.open:
            open_board(app.live_url)
        try:
            if app.attached:
                app.worker.join()
            else:
                while app.server.poll() is None:
                    time.sleep(0.5)
        except KeyboardInterrupt:
            pass
    if args.commons and log and log.is_file() and not app.private:
        try:
            sources = source_notes(log)
            if sources:
                print("Private source list", sources)
        except OSError:
            print("The original source links remain in", log, file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except fast_agent.AgentError as exc:
        sys.exit(f"Tom could not connect: {exc}")

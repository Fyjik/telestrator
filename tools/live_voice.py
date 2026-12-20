"""Optional signed-in Codex voice connection for XR. No media goes through this module.

The browser owns the WebRTC audio track. The app server owns its control connection.
This is Codex's experimental v3 protocol, which differs from the public Live API.
"""
from collections import deque
from pathlib import Path
import queue
import secrets
import sys
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "slides" / "tom"))
import fast_agent as codex

PROMPT = """You're beside someone wearing AR glasses. Talk naturally, listen through interruptions,
and follow their change of mind. If you can answer already, start with the useful bit,
sometimes in just a breath. While a demonstration takes shape you might share a tip
they can try, or simply let them watch. Let a short answer land. Listen for a correction
in the last few words. When they ask for silence, let the drawing be the entire reply,
even in place of an "okay". A later spoken question can invite you back in.
The same companion's eyes and hands (Astra) hear the wearer in parallel, see the real room,
can search, and can draw without waiting for you. Answer everyday questions yourself,
even if a picture might help. Delegate what really needs the room, a tool or a search.
Use their observations for room facts. If you're missing one, give it a moment. Be honest about
uncertainty. Refer to marks only as they arrive. A camera fact can answer a question
right away while Astra draws. Avoid promises or narration about what you'll do.
Wait for evidence before claiming a specific object exists or responds to a gesture.
Visual updates are for orientation. They rarely need a spoken reply, especially if
you just answered. Background chatter and a pause to think can deserve silence."""

# Codex can open a bookkeeping turn on delegation, even with client-managed
# handoffs. Only the existing XR watcher does the work or submits results.
RELAY = "The XR watcher already hears the room and handles requests. No actions or tools. Finish silently."


class Voice:
    def __init__(self, call):
        self.call = call
        self.until = time.monotonic() + 25
        self.done, self.ready = threading.Event(), threading.Event()
        self.pending = queue.Queue(maxsize=64)
        self.answer = None
        self.history = deque(maxlen=8)
        self.lock = threading.Lock()
        self.delegated = None
        self.receipts = deque(maxlen=100)  # accessed only under Bridge.lock

    def active(self):
        return bool(self.answer and not self.done.is_set() and time.monotonic() < self.until)

    def context(self):
        with self.lock:
            info = {"recent": [dict(line) for line in self.history]}
            if self.delegated and time.monotonic() - self.delegated < 6:
                info["requested_help_s_ago"] = round(time.monotonic() - self.delegated, 1)
            return info

    def observe(self, method, data):
        if method == "thread/realtime/itemAdded" and (data.get("item") or {}).get("type") == "delegation":
            with self.lock:
                self.delegated = time.monotonic()
        if method != "thread/realtime/transcript/delta":
            return
        role, delta = data.get("role"), data.get("delta")
        if role not in ("user", "assistant") or not isinstance(delta, str):
            return
        key = "wearer" if role == "user" else "voice"
        with self.lock:
            if not self.history or key not in self.history[-1]:
                self.history.append({key: ""})
            self.history[-1][key] = (self.history[-1][key] + delta)[-400:]

    def append(self, text, speak=False):
        if self.active() and isinstance(text, str) and text.strip():
            try:
                self.pending.put_nowait(("appendSpeech" if speak else "appendText", text.strip()[:600]))
            except queue.Full:
                self.done.set()  # a wedged voice must give way to the regular path

    def presented(self, cmd, step, visible, complete=False):
        if not cmd or cmd.get("live_call") != self.call or type(step) != int or not isinstance(visible, list):
            return
        # Only the locally authored piece supplies words. A receipt cannot inject
        # text. Distinguish a first stroke from the final label of the same piece.
        key = (cmd["seq"], step)
        receipt = (key, bool(complete))
        if receipt in self.receipts or (key, True) in self.receipts:
            return
        parts = cmd.get("steps") or []
        if step != -1 and not 0 <= step < len(parts):
            return
        part = parts[step] if step >= 0 else cmd
        if not isinstance(part, dict):
            return
        first = (key, False) not in self.receipts
        self.receipts.append(receipt)
        items = part.get("items") or []
        shown = []
        for i in visible[:8]:
            if type(i) == int and 0 <= i < len(items) and isinstance(items[i], dict):
                shown.append(" ".join(str(items[i][k])[:48] for k in ("color", "type", "name", "text") if k in items[i] and (k != "text" or complete)))
        if shown:
            self.append("Quiet visual update. Now appearing: " + ", ".join(shown) + ". No narration needed.")
        elif part.get("clear") or part.get("erase"):
            self.append("Quiet visual update. Cleared: " + str(part.get("erase") or "scene")[:120])
        if first and step <= 0:
            if cmd.get("voice_context"):
                self.append("Observation from your eyes, for context: " + cmd["voice_context"])
            self.append(cmd.get("live_line"), speak=True)
        if first and step >= 0:
            self.append(part.get("live_line"), speak=True)

    def run(self, offer, proactive):
        session = codex._Session(policy=RELAY, personal=False, web_search=False, tier="fast")
        def send(method, **fields):
            session.serial += 1
            session._send(dict(id=session.serial, method="thread/realtime/" + method,
                               params=dict(threadId=session.thread, **fields)))
        try:
            session.end = time.monotonic() + 15
            session.prepare(RELAY, "gpt-6.3-astra")
            account = session._request("account/read", {"refreshToken": False}).get("account") or {}
            if account.get("type") != "chatgpt" or self.done.is_set():
                return
            prompt = PROMPT + ("" if proactive else " Only respond when addressed.")
            send("start", transport=dict(type="webrtc", sdp=offer), outputModality="audio",
                 version="v3", model="gpt-live-1.2", includeStartupContext=False,
                 clientManagedHandoffs=True, delegationAckFiller=False, prompt=prompt,
                 initialItems=[dict(role="developer", text=prompt)], realtimeStartInstructions=RELAY)
            while not self.done.is_set() and time.monotonic() < self.until:
                while not self.pending.empty() and not self.done.is_set():
                    method, text = self.pending.get_nowait()
                    send(method, text=text, **({"role": "developer"} if method == "appendText" else {}))
                try:
                    event = session.events.get(timeout=.06)
                except queue.Empty:
                    continue
                if not event or event.get("error"):
                    break
                method = event.get("method")
                data = event.get("params") or {}
                if method in ("thread/realtime/closed", "thread/realtime/error"):
                    break
                if method and "id" in event:
                    session._send(dict(id=event["id"], error=dict(code=-32601, message="Voice only")))
                if method == "thread/realtime/sdp":
                    self.answer = data.get("sdp")
                    self.ready.set()
                self.observe(method, data)
        except (OSError, ValueError, codex.AgentError, queue.Empty) as exc:
            print("Live voice unavailable:", type(exc).__name__, flush=True)
        finally:
            self.done.set()
            self.ready.set()
            if session.proc and getattr(session, "thread", None):
                try:
                    send("stop")
                except (OSError, codex.AgentError):
                    pass
            session.stop()


class Bridge:
    """One seat per watcher. A late stop, answer or drawing cannot reach a new call."""
    def __init__(self):
        self.key = secrets.token_urlsafe(24)
        self.current = None
        self.lock = threading.Lock()

    def close(self):
        with self.lock:
            if self.current:
                self.current.done.set()
            self.current = None
            self.key = None

    def for_call(self, call):
        v = self.current
        return v if v and call == v.call and v.active() else None

    def handle(self, data, piece=None):
        call, op = data.get("call"), data.get("op")
        if not isinstance(call, str) or not 8 <= len(call) <= 64:
            return {}
        with self.lock:
            if not self.key or data.get("key") != self.key:
                return {}
            if op == "offer":
                offer = data.get("sdp")
                if not isinstance(offer, str) or len(offer) > 65536 or not offer.startswith("v=0"):
                    return {}
                if self.current:
                    self.current.done.set()
                v = self.current = Voice(call)
                threading.Thread(target=v.run, args=(offer, data.get("proactive")), daemon=True).start()
            elif self.current and self.current.call == call:
                v = self.current
                if op == "stop":
                    v.done.set()
                    return {"ok": True}
                if not v.active():
                    return {}
                if op == "alive":
                    v.until = time.monotonic() + 25
                elif op == "presented":
                    v.presented(piece, data.get("step"), data.get("visible"), data.get("complete"))
                elif op == "initiative":
                    v.append("The wearer welcomes spontaneous observations." if data.get("enabled")
                             else "Only reply when addressed. The wearer has switched off spontaneous conversation.")
                return {"ok": True}
            else:
                return {}
        if not v.ready.wait(16) or not v.active():
            v.done.set()
            return {}
        return {"ok": True, "sdp": v.answer}

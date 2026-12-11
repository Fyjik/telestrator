"""Record one native Telestrator projector in real time, feeding only a WAV to the mic.

From Showdown:
    python3 -Bu Lab/rehearse.py Lab/audio/scale.wav Lab/takes/scale 8950 --refs Lab/slides
    python3 -Bu Lab/rehearse.py Lab/audio/ask.wav Lab/takes/ask 8952 --start 138 --duration 56.8

Uses the signed-in author and OpenAI Realtime. Headless Chromium only. Each run
needs an unused loopback port, that port + 100, and a fresh output directory.
Keep the output private. It contains audio, transcripts and model responses.
"""

import argparse
import asyncio
import base64
import collections
import fcntl
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys
import threading
import time
import wave

from imageio_ffmpeg import get_ffmpeg_exe
from playwright.async_api import async_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tom import Tom, LOOKS  # noqa: E402

FPS = 24
LEAD = 1.4


def parse(argv=None):
    cli = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    cli.add_argument(
        "--recorders",
        type=int,
        choices=range(1, 7),
        default=2,
        help="Maximum simultaneous video encoders in this output folder",
    )
    cli.add_argument("source", type=Path, help="PCM WAV recording")
    cli.add_argument("out", type=Path, help="New directory for this take")
    cli.add_argument("port", type=int, help="Unused local port, e.g. 8950")
    cli.add_argument(
        "--commons",
        "--search",
        dest="commons",
        default=True,
        action=argparse.BooleanOptionalAction,
        help="Public web and Commons search is enabled unless --no-search is used.",
    )
    cli.add_argument(
        "--brief",
        default="",
        help="Optional private presenter direction, maximum 300 characters",
    )
    cli.add_argument("--opening-look", choices=LOOKS)
    cli.add_argument("--refs", type=Path, help="Optional prepared slides directory")
    cli.add_argument(
        "--start", type=float, default=0, help="Start in the recording, seconds"
    )
    cli.add_argument(
        "--duration", type=float, help="Excerpt length in seconds, default through end"
    )
    cli.add_argument(
        "--tail",
        type=float,
        default=10,
        help="Keep drawing for this many seconds after speech",
    )
    cli.add_argument(
        "--width",
        type=int,
        default=1600,
        choices=(1280, 1600, 1920),
        help="16:9 projector width",
    )
    a = cli.parse_args(argv)
    if len(a.brief) > 300:
        cli.error("Presenter brief is limited to 300 characters")
    a.source = a.source.expanduser().resolve()
    a.out = a.out.expanduser().resolve()
    if a.refs:
        a.refs = a.refs.expanduser().resolve()
        if not a.refs.is_dir():
            cli.error("No such refs directory")
    if a.out.exists():
        cli.error("Use a fresh directory for each take")
    if not 1024 <= a.port <= 65435 or a.port == 8830:
        cli.error("Use a dedicated rehearsal port, e.g. 8950")
    try:
        with wave.open(str(a.source)) as w:
            length = w.getnframes() / w.getframerate()
    except (wave.Error, OSError, EOFError) as e:
        cli.error(f"Cannot open PCM WAV: {e}")
    if not 0 <= a.start < length:
        cli.error("Start is outside recording")
    if a.duration is None:
        a.duration = length - a.start
    if not 0 < a.duration <= length - a.start + 0.02:
        cli.error("Duration is outside recording")
    if not math.isfinite(a.tail) or a.tail < 0:
        cli.error("Tail must be non-negative")
    a.frames = math.ceil((a.duration + a.tail) * FPS)
    a.height = a.width * 9 // 16
    return a


def prepare(a):
    a.out.mkdir(mode=0o700, parents=True)
    a.mic = a.out / "mic.wav"
    # Chromium can loop its fake microphone. Leave ample silence beyond the end
    # of the take, even if flushing the encoder or closing the browser is slow.
    subprocess.run(
        [
            get_ffmpeg_exe(),
            "-nostdin",
            "-loglevel",
            "error",
            "-ss",
            str(a.start),
            "-t",
            str(a.duration),
            "-i",
            str(a.source),
            "-ar",
            "48000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            "-af",
            f"adelay={round(LEAD * 1000)}:all=1,apad=pad_dur={a.tail + 30}",
            str(a.mic),
        ],
        check=True,
    )


class Capture:
    """Sample the projector on Chromium's compositor timeline at constant 24 fps."""

    def __init__(self, a):
        self.a = a
        self.q = collections.deque(maxlen=300)
        self.ready = asyncio.Event()
        self.stop = threading.Event()
        self.tmp = a.out / "tom.render.mp4"
        self.log = (a.out / "tom-frames.jsonl").open("w", buffering=1)
        self.last = 0
        self.n = 0
        self.skew = []
        self.enc = None
        self.overrun = False

    async def frame(self, d):
        rx = time.time()
        ts = float(d["metadata"].get("timestamp", rx))
        if abs(ts - rx) > 30:
            ts = rx
        if ts >= self.last and not self.stop.is_set():
            self.last = ts
            if self.n < 4000:
                self.skew.append(rx - ts)
            self.n += 1
            if len(self.q) == self.q.maxlen:
                self.overrun = True
            self.q.append((ts, d["data"]))
            self.log.write(json.dumps(dict(at=ts, received=rx, n=self.n)) + "\n")
            self.ready.set()
        try:
            await self.client.send(
                "Page.screencastFrameAck", {"sessionId": d["sessionId"]}
            )
        except Exception:
            if not self.stop.is_set():
                raise

    async def settle(self):
        """One fresh readback when a burst of compositor updates goes quiet.

        Chrome can skip the last animation frame if the CPU is busy. Sample
        the current state only. Never move that frame back on the timeline.
        """
        checked = 0
        while not self.stop.is_set():
            await asyncio.sleep(0.3)
            last = self.last
            if not last or last == checked or time.time() - last < 0.65:
                continue
            checked = last
            try:
                sample = await self.client.send(
                    "Page.captureScreenshot", dict(format="jpeg", quality=94)
                )
            except Exception:
                if not self.stop.is_set():
                    print("Compositor readback skipped", flush=True)
                continue
            if last != self.last or self.stop.is_set() or len(self.q) == self.q.maxlen:
                continue
            t = time.time()
            checked = self.last = t
            self.q.append((t, sample["data"]))
            self.log.write(
                json.dumps(dict(at=t, received=t, readback=True, n=self.n)) + "\n"
            )

    async def arm(self, page):
        a = self.a
        self.client = await page.context.new_cdp_session(page)
        self.client.on("Page.screencastFrame", self.frame)
        await self.client.send(
            "Page.startScreencast",
            dict(
                format="jpeg",
                quality=94,
                maxWidth=a.width,
                maxHeight=a.height,
                everyNthFrame=1,
            ),
        )
        await asyncio.wait_for(self.ready.wait(), 8)
        self.settler = asyncio.create_task(self.settle())
        cmd = [
            get_ffmpeg_exe(),
            "-hide_banner",
            "-loglevel",
            "error",
            "-threads",
            "1",
            "-framerate",
            str(FPS),
            "-f",
            "image2pipe",
            "-c:v",
            "mjpeg",
            "-i",
            "pipe:0",
            "-ss",
            str(LEAD),
            "-i",
            str(a.mic),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-vf",
            "scale=out_color_matrix=bt709,format=yuv420p",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            "-crf",
            "17",
            "-preset",
            "veryfast",
            "-g",
            str(FPS * 3),
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-movflags",
            "+faststart",
            "-t",
            str(a.frames / FPS),
            str(self.tmp),
        ]
        self.enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def write(self, stamp):
        a = self.a
        deadline = time.monotonic() + stamp - time.time()
        image = None
        cnt = 0
        maxlag = 0
        for n in range(a.frames):
            # Wait for late CDP messages without retiming any of the audio,
            # speech, model processing, ink or screen transitions.
            clock = deadline + n / FPS + 0.25
            if self.stop.wait(max(0, clock - time.monotonic())):
                return
            maxlag = max(maxlag, time.monotonic() - clock)
            frame = None
            while self.q and self.q[0][0] <= stamp + n / FPS:
                frame = self.q.popleft()
            if frame is None and image is None:
                frame = self.q.popleft()
            if frame is not None:
                image = base64.b64decode(frame[1])
                cnt += 1
            self.enc.stdin.write(image)
        self.enc.stdin.close()
        if self.enc.wait(timeout=45):
            raise RuntimeError("Encoding failed")
        if cnt < 2:
            raise RuntimeError("Projector recorded no updates")
        if self.overrun:
            raise RuntimeError(
                "Capture queue overflow. Try --width 1280 and less concurrency."
            )
        return dict(
            file="tom.mp4",
            captured=self.n,
            changes=cnt,
            size=self.tmp.stat().st_size,
            width=a.width,
            height=a.height,
            fps=FPS,
            frames=a.frames,
            duration=a.frames / FPS,
            wallStart=stamp,
            maxWriterLag=round(maxlag, 4),
            medianCaptureLag=round(statistics.median(self.skew), 4),
        )

    def close(self):
        self.stop.set()
        if hasattr(self, "settler"):
            self.settler.cancel()
        if self.enc and self.enc.poll() is None:
            self.enc.terminate()
            try:
                self.enc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.enc.kill()
                self.enc.wait()
        self.log.close()


async def run(a):
    prepare(a)
    app = Tom(
        a.port,
        log=a.out / "tom.jsonl",
        refs=a.refs,
        commons=a.commons,
        opening_look=a.opening_look,
    )
    cap = Capture(a)
    issues = []
    meta = dict(
        source=str(a.source),
        offset=a.start,
        seconds=a.duration,
        tail=a.frames / FPS - a.duration,
        leadRemoved=LEAD,
        refs=str(a.refs) if a.refs else None,
        port=a.port,
        brief=a.brief,
        opening_look=a.opening_look,
        commons=a.commons,
        status="starting",
        issues=issues,
    )

    def save():
        tmp = a.out / "meta.tmp"
        tmp.write_text(json.dumps(meta, ensure_ascii=False, indent=2))
        tmp.replace(a.out / "meta.json")

    save()
    writer = None
    try:
        await asyncio.to_thread(app.start)
        meta["model"] = app.timing
        print("author", app.timing, flush=True)
        async with async_playwright() as p:
            exe = next(
                Path.home().glob(
                    "Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell"
                ),
                None,
            )
            browser = await p.chromium.launch(
                headless=True,
                executable_path=str(exe) if exe else None,
                args=[
                    "--use-fake-device-for-media-stream",
                    "--use-fake-ui-for-media-stream",
                    "--use-file-for-fake-audio-capture=" + str(a.mic),
                    "--disable-background-timer-throttling",
                    "--disable-renderer-backgrounding",
                    "--disable-backgrounding-occluded-windows",
                ],
            )
            presenter = await browser.new_page(viewport={"width": 1280, "height": 720})
            wall = await browser.new_page(
                viewport={"width": a.width, "height": a.height}
            )
            for page in (presenter, wall):
                await page.add_init_script(path=Path(__file__).with_name("clocks.js"))
                page.on("pageerror", lambda e: issues.append(str(e)))
            # A service error must fail the take rather than use browser recognition.
            await presenter.add_init_script(
                "window.SpeechRecognition=window.webkitSpeechRecognition=undefined"
            )
            await wall.goto(app.url)
            await wall.wait_for_function("window.LIVE && LIVE.L.sid")
            await wall.evaluate("document.fonts.ready.then(()=>true)")
            await presenter.goto(app.live_url)
            await cap.arm(wall)
            if a.brief:
                await presenter.fill("#brief", a.brief)
            await presenter.click("#go")
            await presenter.wait_for_function(
                "window.LIVE && LIVE.L.audioAt>0", timeout=10000
            )
            mic_at = await presenter.evaluate(
                "(performance.timeOrigin+LIVE.L.audioAt)/1000"
            )
            stamp = mic_at + LEAD
            meta.update(at=stamp, micAt=mic_at, status="recording")
            save()
            writer = asyncio.create_task(asyncio.to_thread(cap.write, stamp))
            print(
                "source",
                a.source.name,
                "start",
                stamp,
                "duration",
                a.frames / FPS,
                flush=True,
            )
            while not writer.done():
                await asyncio.wait([writer], timeout=5)
                st = await presenter.evaluate("""({on:LIVE.L.on,how:LIVE.L.how,words:LIVE.L.st.words,
                    hand:LIVE.L.st.hand,seq:LIVE.L.seq,live:window.STT?.stats(),trouble:LIVE.L.trouble})""")
                print(round(time.time() - stamp, 2), st, "issue", app.issue, flush=True)
                if st["how"] != "live" or not st["on"]:
                    raise RuntimeError("Realtime microphone failed")
                if app.server.poll() is not None:
                    raise RuntimeError("Board exited")
                if time.time() - stamp > a.frames / FPS + 50:
                    raise RuntimeError("Writer stalled")
            meta["video"] = await writer
            clocks = {
                "mic": await presenter.evaluate("window.__times"),
                "wall": await wall.evaluate("window.__times"),
            }
            (a.out / "clocks.json").write_text(json.dumps(clocks))

            cap.stop.set()
            await cap.client.send("Page.stopScreencast")
            await wall.screenshot(path=str(a.out / "last.jpg"), quality=93)
            meta["words"] = await asyncio.to_thread(app.request, "words?wait=0")
            meta["listener"] = st
            if not meta["words"]["phrases"]:
                issues.append("No final transcripts")
            if not await wall.evaluate("!LIVE.L.on && LIVE.L.seq>1"):
                issues.append("Projector not drawing independently")
            if app.issue:
                issues.append(str(app.issue))
            await browser.close()
            if issues:
                raise RuntimeError(str(issues)[:500])
            cap.tmp.replace(a.out / "tom.mp4")
            meta["status"] = "complete"
            print("complete", a.out / "tom.mp4", meta["video"], flush=True)
    except BaseException as e:
        meta.update(status="failed", error=repr(e)[:600])
        raise
    finally:
        cap.close()
        if writer:
            await asyncio.gather(writer, return_exceptions=True)
        await asyncio.to_thread(app.close)
        save()


def reserve_recorder(a):
    """Avoid starving the microphone when recording a batch on the same Mac."""
    parent = a.out.parent
    parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    while True:
        for n in range(a.recorders):
            slot = (parent / f".recorder-{n}.lock").open("a")
            try:
                fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return slot
            except BlockingIOError:
                slot.close()
        time.sleep(1)


if __name__ == "__main__":
    args = parse()
    with reserve_recorder(args):
        asyncio.run(run(args))

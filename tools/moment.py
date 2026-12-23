#!/usr/bin/env python3
"""Review any part of the last minute or watch the next few seconds."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlencode
from urllib.request import urlopen
import wave

ROOT = Path(__file__).resolve().parents[1]
RATE = 16000
FF = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
DECODERS = ThreadPoolExecutor(max_workers=4)


def decode(text):
    return base64.b64decode(text.rsplit(",", 1)[1], validate=True)


def read_media(raw, *opts):
    # Browser MediaRecorder uses WebM or MP4. No paths, URLs or playlists.
    fmt = "matroska" if raw.startswith(b"\x1aE\xdf\xa3") else "mov" if raw[4:8] == b"ftyp" else "wav"
    args = [FF, "-loglevel", "error", "-nostdin", "-protocol_whitelist", "pipe",
            "-threads", "2", "-f", fmt, "-i", "pipe:0", *opts]
    return subprocess.run(args, input=raw, capture_output=True, timeout=7, check=True).stdout


@lru_cache(maxsize=48)
def pcm_of(raw):
    """A block of sound as samples. A question that is heard as it grows brings its first blocks again each time."""
    return read_media(raw, "-vn", "-ac", "1", "-ar", str(RATE), "-t", "35", "-f", "s16le", "pipe:1")


def listen(parts, start, duration, target):
    # Keep silence and real offsets between microphone chunks, so "this"
    # and "that" still line up with the right movement.
    samples = bytearray(round(duration * RATE) * 2)
    heard, parts = False, parts[-16:]
    blocks = [DECODERS.submit(lambda part: pcm_of(part["raw"] if isinstance(part.get("raw"), bytes) else decode(part["data"])), part) for part in parts]
    for part, block in zip(parts, blocks):
        try:
            offset = round((float(part["t0"]) - start)*RATE)*2
            pcm = block.result()
            a, b = max(0,offset), min(len(samples),offset+len(pcm))
            if b>a:
                samples[a:b] = pcm[a-offset:b-offset]
                heard = True
        except (ValueError, KeyError, IndexError, AttributeError, TypeError, OverflowError, OSError, subprocess.SubprocessError):
            continue
    if heard:
        with wave.open(str(target), "wb") as w:
            w.setparams((1, 2, RATE, 0, "NONE", ""))
            w.writeframes(samples)
        return target


def unpack(data, folder, count=4, sound=True, offset=0):
    """Resolve only bytes from the camera. Drawings stay on the original look."""
    seconds = min(20, max(.5, float(data.get("seconds", 4))))
    out = {"seconds": seconds, "frames": []}
    for name in ("why", "words", "ended_ago"):
        if data.get(name) is not None and (sound or name != "words"):
            out[name] = data[name]
    parts = data.get("audio", [])
    if data.get("movie"):
        raw = decode(data["movie"])
        path = folder / ("camera.webm" if raw.startswith(b"\x1aE\xdf\xa3") else "camera.mp4")
        path.write_bytes(raw)
        out["movie"] = str(path)
        parts = [dict(raw=raw, t0=-offset)]
        if count:
            try:
                read_media(raw, "-an", "-vf", f"trim=start={offset},setpts=PTS-STARTPTS,fps={count/seconds},scale=640:-2", "-frames:v",
                           str(count), "-q:v", "3", "-y", str(folder / "frame-%02d.jpg"))
                for i, frame in enumerate(sorted(folder.glob("frame-*.jpg"))):
                    out["frames"].append(dict(s=round((i+.5)*seconds/count,3), file=str(frame)))
            except (OSError, subprocess.SubprocessError):
                out["why"] = "Use the accompanying movie. Frame extraction needs ffmpeg."
    else:
        for i, frame in enumerate(data.get("frames", [])[:count]):
            raw = decode(frame["jpeg"])
            if raw.startswith(b"\xff\xd8\xff"):
                path = folder / f"recent-{i}.jpg"
                path.write_bytes(raw)
                out["frames"].append(dict(s=float(frame["s"]),file=str(path)))
    if sound and parts:
        path = listen(parts, 0, seconds, folder/"sound.wav")
        if path:
            out["sound"] = str(path)
        else:
            out["audio_note"] = "No usable microphone track. Try hear for words."
    if not any(out.get(k) for k in ("frames","words","sound","movie")):
        out["none"] = True
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("secs", nargs="?", type=float, default=4, help="length in seconds")
    ap.add_argument("--ago", type=float, default=0, help="end this long ago, or before --look")
    ap.add_argument("--look", help="end at this pinch instead of now")
    ap.add_argument("--frames", type=int, choices=range(7), default=4)
    ap.add_argument("--ahead", action="store_true", help="capture the next 0.5 to 4 seconds as a movie")
    audio = ap.add_mutually_exclusive_group()
    audio.add_argument("--silent", action="store_true", help="pictures only")
    audio.add_argument("--sound", action="store_true", help="also request microphone audio for a model that can hear")
    a = ap.parse_args()
    port = int(os.environ.get("TELE_PORT", "8822"))
    args = dict(secs=a.secs, ago=a.ago, frames=a.frames, look=a.look or "",
                ahead=int(a.ahead), sound=1 if a.sound else 0 if a.silent else "words")
    try:
        with urlopen(f"http://127.0.0.1:{port}/moment?"+urlencode(args), timeout=18) as resp:
            data = json.load(resp)
        if data.get("none"):
            print(json.dumps(data))
        else:
            folder = Path(tempfile.mkdtemp(prefix="moment-", dir=Path(os.getenv("TELE_DIR") or ROOT).resolve()/"looks"))
            print(json.dumps(unpack(data, folder, a.frames, not a.silent)))
    except (OSError, KeyError, IndexError, TypeError, ValueError, AttributeError, OverflowError) as e:
        sys.exit(f"Could not review this moment. Check the glasses and server. {type(e).__name__}")

"""Private asynchronous evidence for a single talk. Nothing here draws on the board."""

from queue import Empty, SimpleQueue
from urllib.parse import urlencode
import hashlib
import os
import re
import tempfile
import threading
import time

import web_notes


class PictureSearch:
    def __init__(self, request, root):
        self.request = request
        self.root = (root / "pictures").resolve()
        self.ready = SimpleQueue()
        self.results = {}
        self.pending = {}
        self.serial = 0
        self.wake = None

    def start(self, op):
        raw = op.get("q")
        if not isinstance(raw, str) or not re.fullmatch(r"[\w ,.'’()&+–-]{1,80}", raw):
            return "Search takes short public subject keywords only."
        query = " ".join(raw.split())
        if not query or len(query.split()) > 12 or re.search(r"\bsk-", query, re.I):
            return "Search takes short public subject keywords only."
        research = op.get("op") == "research"
        rank = op.get("index")
        if "index" in op and (type(rank) is not int or not 1 <= rank <= 12):
            return "Use a result index from 1 to 12."
        job = (query, "web" if research else rank)
        if job in self.pending.values():
            return
        if len(self.pending) >= 4:
            return "Four searches are in flight. Their results will arrive privately."
        self.serial += 1
        key = self.serial
        self.pending[key] = job
        threading.Thread(
            target=self._get, args=(key, *job, self.wake), daemon=True
        ).start()

    def _valid(self, hit):
        if not isinstance(hit, dict) or not re.fullmatch(
            r"pic/c-[a-f0-9]{10}\.(png|jpg)", str(hit.get("src"))
        ):
            return False
        file = self.root / hit["src"][4:]
        return (
            file.resolve().parent == self.root
            and file.is_file()
            and 0 < file.stat().st_size <= 4_000_000
            and all(
                isinstance(hit.get(k), str) and hit[k].strip()
                for k in ("source", "what", "credit")
            )
            and hit["source"].startswith("https://commons.wikimedia.org/wiki/File:")
            and type(hit.get("ratio")) in (float, int)
            and 0 < hit["ratio"] < 1000
        )

    def _preview(self, hits):
        # Compose off the author thread. Inspect and projection use the originals.
        if len(hits) < 2:
            return None
        try:
            from PIL import Image

            canvas = Image.new("RGB", (330 * len(hits), 312), "#eeeae4")
            for i, item in enumerate(hits):
                with Image.open(self.root / item["src"][4:]) as im:
                    if im.width * im.height > 20_000_000:
                        return None
                    im.thumbnail((320, 300))
                    image = im.convert("RGBA")
                    canvas.paste(
                        image,
                        (i * 330 + (330 - im.width) // 2, (312 - im.height) // 2),
                        image,
                    )
            name = hashlib.sha256(str([h["src"] for h in hits]).encode()).hexdigest()[
                :20
            ]
            path = self.root / ("preview-" + name + ".jpg")
            with tempfile.NamedTemporaryFile(dir=self.root, delete=False) as tmp:
                canvas.save(tmp, "JPEG", quality=86)
            os.replace(tmp.name, path)
            return path
        except (ImportError, OSError, ValueError):
            return None

    def _get(self, key, query, rank, wake):
        began = time.monotonic()
        result = None
        preview = None
        try:
            if rank == "web":
                result = web_notes.lookup(query)
            else:
                args = {"q": query, "where": "commons", "n": (rank or 1) - 1}
                if rank is None:
                    args["choices"] = 3
                response = self.request("picture?" + urlencode(args), timeout=15)
                if isinstance(response, dict):
                    batch = response.get(
                        "matches", [response] if response.get("found") else []
                    )
                    if isinstance(batch, list):
                        result = [h for h in batch[:3] if self._valid(h)]
                        preview = self._preview(result)
        except Exception:
            # A failed download must never strand a slot or the author.
            result = None
        finally:
            self.ready.put((key, result, preview, time.monotonic() - began))
            if wake:
                try:
                    wake()
                except (OSError, ValueError):
                    pass

    def collect(self, data, attach):
        while True:
            try:
                key, result, sheet, elapsed = self.ready.get_nowait()
            except Empty:
                break
            query, rank = self.pending.pop(key)
            entry = dict(query=query, seconds=round(elapsed, 2))
            if rank == "web":
                entry.update(result or {"unavailable": True})
                data.setdefault("web_results", []).append(entry)
                continue
            rows = data.setdefault("picture_results", [])
            if not result:
                rows.append(dict(entry, unavailable=True))
                continue
            names = [
                f"commons-{key}" + (f"-{i + 1}" if i else "")
                for i in range(len(result))
            ]
            overview = sheet and attach(
                sheet, self.root, "Left to right: " + ", ".join(names)
            )
            for i, (name, hit) in enumerate(zip(names, result)):
                self.results[name] = hit
                shown = overview or attach(self.root / hit["src"][4:], self.root, name)
                rows.append(
                    dict(
                        entry,
                        index=rank or i + 1,
                        ref=name,
                        preview=shown,
                        **{
                            k: hit[k][:160] if k == "credit" else hit.get(k)
                            for k in ("credit", "what", "about", "source", "others")
                            if not i or k != "others"
                        },
                    )
                )
        if self.pending:
            data["searching"] = list(self.pending.values())
        if self.results:
            data["web_pictures"] = {
                k: v["what"] for k, v in list(self.results.items())[-24:]
            }

    def use(self, op):
        hit = self.results.get(str(op.get("ref")))
        if not hit:
            return False
        # Keep the source of record independent of the author's optional caption.
        label = op.get("byline")
        op.update(
            src=hit["src"],
            credit=hit["credit"],
            source=hit["source"],
            byline=" ".join(label.split()) if isinstance(label, str) else "",
            framed=True,
        )
        if "crop" not in op:
            op["ratio"] = hit["ratio"]
        else:
            op.pop("ratio", None)
        return True

# Copyright (c) Thanh Duy-Steve Author (@thanhduykx) - original contributions. https://github.com/thanhduykx
"""Render the 3D garden banner (animated WebP) used by README.md.

Twelve islands, one per month; four trees each, one per week of the month
(days 1-7, 8-14, 15-21, 22-end). Taller tree = more contributions that week.
The Three.js scene in scripts/garden3d is rendered by headless Chrome or Edge.
Needs Python 3.9+, Pillow and a signed-in GitHub CLI. Run: python scripts/garden.py
"""
import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from datetime import date
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image

from contrib3d import OUT, fetch

SCENE = Path(__file__).resolve().parent / "garden3d"
FRAMES, FRAME_MS, TIMEOUT_S = 110, 40, 240  # 25 fps, 4.4 s loop
WIDTH, QUALITY = 1000, 55


def find_browser():
    roots = [os.environ.get(k, "") for k in ("ProgramFiles", "ProgramFiles(x86)", "LocalAppData")]
    for tail in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe"):
        for root in roots:
            if root and (Path(root) / tail).is_file():
                return str(Path(root) / tail)
    found = next(filter(None, map(shutil.which, ("google-chrome", "chromium", "msedge"))), None)
    return found or sys.exit("Chrome or Edge is required to render the garden")


def scene_data(calendar, frames):
    days = [d for w in calendar["weeks"] for d in w["contributionDays"]]
    latest = date.fromisoformat(days[-1]["date"])
    last = latest.year * 12 + latest.month - 1
    months = {i: [0, 0, 0, 0] for i in range(last - 11, last + 1)}
    for day in days:
        when = date.fromisoformat(day["date"])
        index = when.year * 12 + when.month - 1
        if index in months:
            months[index][min((when.day - 1) // 7, 3)] += day["contributionCount"]
    total = sum(map(sum, months.values()))
    return {"title": "Duy's garden", "frames": frames,
            "subtitle": f"{total:,} contributions in 12 months. One island a month, one tree a week.",
            "months": [{"month": i % 12 + 1, "label": date(2000, i % 12 + 1, 1).strftime("%b"),
                        "total": sum(weeks), "weeks": weeks} for i, weeks in months.items()]}


def render(data):
    frames, outcome, finished = {}, [], threading.Event()

    class Handler(SimpleHTTPRequestHandler):
        protocol_version = "HTTP/1.1"  # keep one connection open instead of one per frame
        extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}

        def log_message(self, *_):
            pass

        def do_GET(self):
            if self.path != "/data.json":
                return super().do_GET()
            self.reply(json.dumps(data).encode())

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if self.path.startswith("/frame/"):
                frames[int(self.path.rsplit("/", 1)[1])] = body
            self.reply(b"")
            if self.path == "/done":
                outcome.append(body.decode("utf-8", "replace"))
                finished.set()

        def reply(self, body):
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    class Server(ThreadingHTTPServer):
        def handle_error(self, request, client_address):
            if not isinstance(sys.exc_info()[1], ConnectionError):  # expected when the browser closes
                super().handle_error(request, client_address)

    server = Server(("127.0.0.1", 0), partial(Handler, directory=str(SCENE)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        browser = subprocess.Popen(
            [find_browser(), "--headless=new", "--no-first-run", "--mute-audio", "--enable-unsafe-swiftshader",
             f"--user-data-dir={profile}", f"http://127.0.0.1:{server.server_port}/index.html"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            finished.wait(TIMEOUT_S)
        finally:
            browser.terminate()
            browser.wait(15)
            server.shutdown()
    if not outcome or outcome[0] or len(frames) != data["frames"]:
        sys.exit(f"Render failed: {outcome[0] if outcome and outcome[0] else f'{len(frames)} frames before timeout'}")
    return [Image.open(io.BytesIO(frames[i])).convert("RGB") for i in range(data["frames"])]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--still", metavar="PNG", help="render one frame to this file instead of the banner")
    args = parser.parse_args()
    _, calendar, _ = fetch()
    images = render(scene_data(calendar, 1 if args.still else FRAMES))
    if args.still:
        images[0].save(args.still)
        return
    OUT.mkdir(exist_ok=True)
    path = OUT / "garden.webp"
    images = [im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS) for im in images]
    images[0].save(path, save_all=True, append_images=images[1:], duration=FRAME_MS, loop=0, quality=QUALITY, method=4)
    print(f"{path.name}: {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

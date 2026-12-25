"""Prints gallery/slides.html to gallery/slides.pdf. The server is our own, on a free port the system picks, and ends with this script."""
import functools, subprocess, sys, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

GALLERY = Path(__file__).resolve().parent.parent / "gallery"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(GALLERY)))
threading.Thread(target=server.serve_forever, daemon=True).start()
out = GALLERY / "slides.pdf"
subprocess.run([CHROME, "--headless=new", "--virtual-time-budget=4000", "--no-pdf-header-footer", f"--print-to-pdf={out}",
                f"http://127.0.0.1:{server.server_port}/slides.html"], check=True, capture_output=True, timeout=90)
server.shutdown()
pages = subprocess.run(["pdftotext", str(out), "-"], capture_output=True, text=True, check=True).stdout.split("\f")[:-1]
ok = len(pages) == 8 and all(f"{i} of 8" in p for i, p in enumerate(pages, 1))
print("slides.pdf:", len(pages), "pages" + ("" if ok else ", which is wrong"))
sys.exit(not ok)

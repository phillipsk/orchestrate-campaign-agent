"""Serve campaign reviews and supplied creative files on loopback only."""

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "/": (ROOT / "dashboard/index.html", "text/html; charset=utf-8"),
    "/methods.md": (ROOT / "code/methods.md", "text/markdown; charset=utf-8"),
    "/dashboard.js": (ROOT / "dashboard/dashboard.js", "text/javascript; charset=utf-8"),
    "/styles.css": (ROOT / "dashboard/styles.css", "text/css; charset=utf-8"),
}
JSON_TYPE = "application/json; charset=utf-8"
MEDIA = (ROOT / "dataset/media").resolve()
TYPES = {".jpg": "image/jpeg", ".png": "image/png", ".mp4": "video/mp4"}


def runs():
    """A local run takes precedence. A clean package has only scored JSONL."""
    scored = ROOT / "runs/scored.json"
    return {
        "scored": scored if scored.is_file() else ROOT / "evaluation/scored_traces.jsonl",
        "sample": ROOT / "runs/sample.json",
    }


class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        route = unquote(urlsplit(self.path).path)
        if route == "/runs.json":
            available = {name: path.is_file() for name, path in runs().items()}
            self.respond(json.dumps(available).encode(), JSON_TYPE)
            return
        resource = FILES.get(route)
        if route in ("/scored.json", "/sample.json"):
            name = route.removeprefix("/").removesuffix(".json")
            resource = (runs()[name], JSON_TYPE)
        if route.startswith("/media/"):
            path = (MEDIA / route.removeprefix("/media/")).resolve()
            if path.is_relative_to(MEDIA) and path.suffix in TYPES:
                resource = path, TYPES[path.suffix]
        if resource is None or not resource[0].is_file():
            self.send_error(404)
            return
        path, content_type = resource
        content = path.read_bytes()
        if path.suffix == ".jsonl":
            # Preserve the exact per-case objects. No data conversion or file
            # writes are needed to serve the trace as a JSON array.
            content = b"[" + b",".join(content.splitlines()) + b"]"
        self.respond(content, content_type)

    def respond(self, content, content_type):
        end = len(content) - 1
        start = 0
        if content_type == "video/mp4" and self.headers.get("Range", "").startswith("bytes="):
            try:
                first, last = self.headers["Range"][6:].split("-")
                start = int(first)
                end = min(int(last), end) if last else end
                if not 0 <= start <= end:
                    raise ValueError
            except ValueError:
                self.send_error(416)
                return
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{len(content)}")
        else:
            self.send_response(200)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(end-start+1))
        self.end_headers()
        self.wfile.write(content[start:end+1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    with ThreadingHTTPServer(("127.0.0.1", parser.parse_args().port), DashboardHandler) as server:
        print(f"Dashboard at http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()

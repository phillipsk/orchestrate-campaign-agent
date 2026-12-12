"""Serve the sample dashboard and its run data on loopback only."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "/": (ROOT / "dashboard/index.html", "text/html; charset=utf-8"),
    "/scored.json": (ROOT / "runs/scored.json", "application/json; charset=utf-8"),
    "/sample.json": (ROOT / "runs/sample.json", "application/json; charset=utf-8"),
}


class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        resource = FILES.get(self.path)
        if resource is None or not resource[0].is_file():
            self.send_error(404)
            return
        path, content_type = resource
        content = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    with ThreadingHTTPServer(("127.0.0.1", parser.parse_args().port), DashboardHandler) as server:
        print(f"Dashboard at http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()

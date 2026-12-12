"""Exercise the local case viewer with an isolated checkout and a trace-only package."""

from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dashboard import server


class QuietHandler(server.DashboardHandler):
    def log_message(self, *args):
        pass


class ViewerTest(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for directory in ("evaluation", "runs", "dataset/media"):
            (self.root / directory).mkdir(parents=True)
        patched = patch.multiple(server, ROOT=self.root, MEDIA=self.root / "dataset/media")
        patched.start()
        self.addCleanup(patched.stop)
        http = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        self.port = http.server_port
        thread = Thread(target=http.serve_forever, kwargs={"poll_interval": .03})
        thread.start()
        self.addCleanup(http.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(http.shutdown)

    def get(self, path, expected=200):
        conn = HTTPConnection("127.0.0.1", self.port, timeout=3)
        try:
            conn.request("GET", path)
            response = conn.getresponse()
            self.assertEqual(response.status, expected)
            return json.loads(response.read()) if expected == 200 else None
        finally:
            conn.close()

    def test_prefer_local_run_and_detect_samples(self):
        trace = self.root / "evaluation/scored_traces.jsonl"
        examples = [{"id": 1, "note": "line one\nline two"}, {"id": 2, "note": "café"}]
        trace.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in examples) + "\n", encoding="utf-8")
        self.assertEqual(self.get("/runs.json"), {"scored": True, "sample": False})
        self.assertEqual(self.get("/scored.json"), examples)
        self.get("/sample.json", 404)
        (self.root / "runs/sample.json").write_text("[1]")
        (self.root / "runs/scored.json").write_text("[2]")
        self.assertEqual(self.get("/runs.json"), {"scored": True, "sample": True})
        self.assertEqual(self.get("/sample.json"), [1])
        self.assertEqual(self.get("/scored.json"), [2])

    def test_empty_run_and_viewer_boundary(self):
        self.assertEqual(self.get("/runs.json"), {"scored": False, "sample": False})
        self.get("/scored.json", 404)
        (self.root / "log.txt").write_text("local-only")
        (self.root / "dataset/private.jpg").write_text("outside the media directory")
        for url in ("/log.txt", "/dataset/private.jpg", "/media/../private.jpg", "/media/%2e%2e/private.jpg"):
            with self.subTest(url=url):
                self.get(url, 404)


if __name__ == "__main__":
    unittest.main()

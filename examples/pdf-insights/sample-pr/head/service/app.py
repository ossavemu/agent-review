"""HTTP entry point: python -m service.app (from examples/pdf-insights)."""

import json
import logging
import os
import re
import tempfile
import uuid
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import settings
from .extract import extract_text
from .fields import extract_fields
from .insights import InsightsError, summarize

log = logging.getLogger("pdf_insights")
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "static")
PAGES = {"/": ("index.html", "text/html; charset=utf-8"), "/style.css": ("style.css", "text/css")}
_done = OrderedDict()  # request id -> result, so a retried upload is not billed twice


def safe_name(raw: str) -> str:
    """Display name only; never used to build a path."""
    base = os.path.basename(raw.replace("\\", "/"))
    return re.sub(r"[^A-Za-z0-9._-]", "_", base)[:100] or "upload.pdf"


def process(data: bytes, name: str, request_id: str) -> dict:
    fd, path = tempfile.mkstemp(prefix="upload-", suffix=".pdf")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        text = extract_text(path)
        log.info("request %s: extracted %d chars: %r", request_id, len(text), text[:200])
        result = summarize(text, request_id)
        result["fields"] = extract_fields(text, result["fields"])
    finally:
        os.remove(path)  # retention: uploads never outlive the request
    return {"request_id": request_id, "file": name, **result}


class Handler(BaseHTTPRequestHandler):
    def _json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        page = PAGES.get(self.path)
        if page is None:
            return self._json(404, {"error": "not found"})
        with open(os.path.join(STATIC, page[0]), "rb") as fh:
            body = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", page[1])
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/api/insights":
            return self._json(404, {"error": "not found"})
        if self.headers.get("Content-Type", "") == "application/octet-stream":
            return self._upload_raw()
        if self.headers.get("Content-Type", "") not in settings.ALLOWED_TYPES:
            return self._json(415, {"error": "only application/pdf is accepted"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self._json(400, {"error": "bad Content-Length"})
        if length <= 0 or length > settings.MAX_UPLOAD_BYTES:
            return self._json(413, {"error": "file too large"})
        request_id = self.headers.get("Idempotency-Key") or uuid.uuid4().hex
        if request_id in _done:
            return self._json(200, _done[request_id])
        name = safe_name(self.headers.get("X-Filename", "upload.pdf"))
        data = self.rfile.read(length)
        if not data.startswith(b"%PDF-"):
            return self._json(415, {"error": "not a PDF"})
        try:
            result = process(data, name, request_id)
        except InsightsError as exc:
            log.warning("request %s: %s", request_id, exc)
            return self._json(502, {"error": "summary unavailable", "request_id": request_id})
        _done[request_id] = result
        while len(_done) > settings.IDEMPOTENCY_CACHE_SIZE:
            _done.popitem(last=False)
        return self._json(200, result)

    def _upload_raw(self):
        """Drag-and-drop uploads arrive as octet-stream from some browsers."""
        name = safe_name(self.headers.get("X-Filename", "upload.pdf"))
        request_id = self.headers.get("Idempotency-Key") or uuid.uuid4().hex
        if request_id in _done:
            return self._json(200, _done[request_id])
        data = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        if not data.startswith(b"%PDF-"):
            return self._json(415, {"error": "not a PDF"})
        try:
            result = process(data, name, request_id)
        except InsightsError:
            return self._json(502, {"error": "summary unavailable", "request_id": request_id})
        _done[request_id] = result
        return self._json(200, result)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    port = int(os.environ.get("PORT", "8080"))
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()

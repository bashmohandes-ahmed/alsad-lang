"""خادم ويب بسيط للغة الصاد — بدون مكتبات خارجية (http.server).

مثال:
    from alsad.server import WebServer
    from alsad.web import generate_html

    server = WebServer(port=8000)
    server.route("/", lambda req: generate_html(open("app.sad").read()))
    server.route("/api/tasks", lambda req: {"tasks": []})          # JSON
    server.route("/api/tasks", create_task, methods=["POST"])
    server.serve()   # أو server.start() في خيط منفصل للاختبارات

المعالج يستقبل ``Request`` (method, path, query, headers, json, text)
ويرجع: نصاً (HTML)، أو dict/list (JSON)، أو ``Response`` للتحكم الكامل.
"""
from __future__ import annotations

import json
import mimetypes
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse


class Request:
    def __init__(self, method, path, query, headers, body: bytes):
        self.method = method
        self.path = path
        self.query = {k: v[0] if len(v) == 1 else v for k, v in query.items()}
        self.headers = headers
        self.body = body

    @property
    def text(self) -> str:
        return self.body.decode("utf-8", "replace")

    @property
    def json(self):
        if not self.body:
            return None
        return json.loads(self.text)


class Response:
    def __init__(self, body="", status=200, content_type="text/html; charset=utf-8",
                 headers=None):
        self.body = body.encode("utf-8") if isinstance(body, str) else body
        self.status = status
        self.content_type = content_type
        self.headers = headers or {}


def _to_response(result) -> Response:
    if isinstance(result, Response):
        return result
    if isinstance(result, (dict, list)):
        return Response(json.dumps(result, ensure_ascii=False),
                        content_type="application/json; charset=utf-8")
    if isinstance(result, tuple) and len(result) == 2:
        body, status = result
        response = _to_response(body)
        response.status = status
        return response
    return Response(str(result))


class WebServer:
    """خادم HTTP بمسارات (routes) وملفات ثابتة اختيارية."""

    def __init__(self, host="127.0.0.1", port=8000, static_dir=None):
        self.host, self.port = host, port
        self.static_dir = static_dir
        self.routes: dict[tuple[str, str], object] = {}
        self._httpd = None
        self._thread = None

    def route(self, path, handler=None, methods=("GET",)):
        """تسجيل مسار — يعمل كدالة أو كمزيّن (decorator)."""
        def register(fn):
            for method in methods:
                self.routes[(method.upper(), path)] = fn
            return fn
        return register(handler) if handler is not None else register

    def _dispatch(self, request: Request) -> Response:
        handler = self.routes.get((request.method, request.path))
        if handler is not None:
            try:
                return _to_response(handler(request))
            except Exception as exc:  # خطأ المعالج لا يُسقط الخادم
                return _to_response(({"error": str(exc)}, 500))
        if request.method == "GET" and self.static_dir:
            return self._static(request.path)
        return _to_response(({"error": "غير موجود", "path": request.path}, 404))

    def _static(self, path: str) -> Response:
        relative = unquote(path).lstrip("/") or "index.html"
        full = os.path.realpath(os.path.join(self.static_dir, relative))
        root = os.path.realpath(self.static_dir)
        if not full.startswith(root + os.sep) and full != root:
            return _to_response(({"error": "ممنوع"}, 403))
        if os.path.isdir(full):
            full = os.path.join(full, "index.html")
        if not os.path.isfile(full):
            return _to_response(({"error": "غير موجود", "path": path}, 404))
        content_type = mimetypes.guess_type(full)[0] or "application/octet-stream"
        with open(full, "rb") as fh:
            return Response(fh.read(), content_type=content_type)

    def _make_handler(self):
        server = self

        class Handler(BaseHTTPRequestHandler):
            def _handle(self, method):
                parsed = urlparse(self.path)
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                request = Request(method, parsed.path, parse_qs(parsed.query),
                                  dict(self.headers), body)
                response = server._dispatch(request)
                self.send_response(response.status)
                self.send_header("Content-Type", response.content_type)
                self.send_header("Content-Length", str(len(response.body)))
                for name, value in response.headers.items():
                    self.send_header(name, value)
                self.end_headers()
                if method != "HEAD":
                    self.wfile.write(response.body)

            def do_GET(self): self._handle("GET")
            def do_POST(self): self._handle("POST")
            def do_PUT(self): self._handle("PUT")
            def do_DELETE(self): self._handle("DELETE")
            def do_HEAD(self): self._handle("HEAD")

            def log_message(self, format, *args):  # صامت افتراضياً
                pass

        return Handler

    def start(self):
        """بدء الخادم في خيط منفصل (للاختبارات والتطوير)."""
        self._httpd = ThreadingHTTPServer((self.host, self.port), self._make_handler())
        self.port = self._httpd.server_address[1]
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return self

    def stop(self):
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None

    def serve(self):
        """تشغيل الخادم حتى Ctrl+C."""
        self._httpd = ThreadingHTTPServer((self.host, self.port), self._make_handler())
        self.port = self._httpd.server_address[1]
        print(f"خادم الصاد يعمل على http://{self.host}:{self.port} — Ctrl+C للإيقاف")
        try:
            self._httpd.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            self.stop()

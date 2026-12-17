"""AHP's endpoint: answers partners in their own languages, over plain HTTPS.

Any system that can send a JSON POST can talk to it, so nothing special is
needed on the partner's side beyond its generated adapter.

  POST {base}/greet          body: a hello   -> reply, header AHP-Handle
  POST {base}/greet          body: a finish, header AHP-Handle -> {"ok": true}
  POST {base}/frame          body: a frame,  header AHP-Handle -> a frame back

The handle is a random label for the session. It reveals nothing: the frames
themselves are in that session's secret words.

What AHP does with the messages it opens is up to the program that uses the
endpoint (on_message). By default it answers "ping" with "pong" and echoes data
back sealed, which is what the demo and the tests use.
"""
from __future__ import annotations

import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable

from . import protocol_core as pc

MAX_BODY = 1 << 20
PENDING_SECONDS = 60


def default_handler(session: pc.Session, kind: str, value: Any):
    if kind == "ping":
        return "pong", value
    if kind == "close":
        return None
    return "data", {"received": value, "partner": session.partner}


class Endpoint:
    def __init__(self, responder: pc.Responder,
                 on_message: Callable[[pc.Session, str, Any], Any] = default_handler):
        self.responder = responder
        self.on_message = on_message
        self._pending: dict[str, tuple[float, dict]] = {}
        self._sessions: dict[str, pc.Session] = {}
        self._lock = threading.Lock()
        self.log: list[str] = []

    def _note(self, text: str) -> None:
        self.log.append(time.strftime("%H:%M:%S ") + text)
        del self.log[:-500]

    def greet(self, wire: dict, handle: str | None) -> tuple[int, dict, str | None]:
        try:
            if handle is None:
                pending, reply = self.responder.accept(wire)
                handle = secrets.token_urlsafe(18)
                with self._lock:
                    now = time.time()
                    for h in [h for h, (t, _) in self._pending.items() if now - t > PENDING_SECONDS]:
                        del self._pending[h]
                    self._pending[handle] = (now, pending)
                self._note("greeting from " + self.responder.charters[pending["cid"]]["partner"]["name"])
                return 200, reply, handle
            with self._lock:
                t, pending = self._pending.pop(handle, (0, None))
            if pending is None or time.time() - t > PENDING_SECONDS:
                return 400, {"refused": "unknown or expired handle"}, None
            session = self.responder.finish(pending, wire)
            with self._lock:
                self._sessions[handle] = session
            self._note("session open with %s, suite %s" % (session.partner, session.suite))
            return 200, {"ok": True}, handle
        except pc.LanguageError as exc:
            self._note("greeting refused: " + str(exc))
            return 400, self.responder.refusal(wire, str(exc)), None

    def frame(self, wire: dict, handle: str) -> tuple[int, dict]:
        session = self._sessions.get(handle or "")
        if session is None:
            return 400, {"refused": "no such session"}
        try:
            kind, value = session.open(wire)
        except pc.LanguageError as exc:
            self._note("frame refused: " + str(exc))
            return 400, {"refused": "frame refused"}
        answer = self.on_message(session, kind, value)
        if kind == "close" or session.closed:
            with self._lock:
                self._sessions.pop(handle, None)
            return 200, {"ok": True}
        if answer is None:
            return 200, {"ok": True}
        out_kind, out_value = answer
        return 200, session.seal(out_value, out_kind)


def serve(endpoint: Endpoint, host: str = "127.0.0.1", port: int = 8765, base: str = "/ahp-il"):
    """Run the endpoint over HTTP. Put real HTTPS (a TLS front such as Render's)
    in front of it in production; the protocol does not depend on it."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # quiet
            pass

        def _send(self, code: int, obj: dict, handle: str | None = None):
            data = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            if handle:
                self.send_header("AHP-Handle", handle)
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_BODY:
                return self._send(413, {"refused": "size"})
            try:
                wire = json.loads(self.rfile.read(length))
            except ValueError:
                return self._send(400, {"refused": "not JSON"})
            handle = self.headers.get("AHP-Handle")
            if self.path == base + "/greet":
                code, obj, h = endpoint.greet(wire, handle)
                return self._send(code, obj, h)
            if self.path == base + "/frame":
                code, obj = endpoint.frame(wire, handle)
                return self._send(code, obj)
            return self._send(404, {"refused": "unknown path"})

    server = ThreadingHTTPServer((host, port), Handler)
    return server

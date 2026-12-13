"""Development server: rebuild on every change and reload the browser."""

from __future__ import annotations

import argparse
import contextlib
import sys
import threading
import time
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import TYPE_CHECKING

from .build import BuildError, build

if TYPE_CHECKING:
    import socket
    from socketserver import BaseServer

WATCHED = ("content", "translations", "templates", "static")
POLL_SECONDS = 0.5

LIVERELOAD_JS = b"""(() => {
  let last = null;
  const poll = async () => {
    try {
      const v = await (await fetch("/__version", { cache: "no-store" })).text();
      if (last !== null && v !== last) { location.reload(); return; }
      last = v;
    } catch { /* server restarting */ }
    setTimeout(poll, 700);
  };
  poll();
})();
"""


class State:
    """Shared between the watcher thread and the HTTP handlers."""

    def __init__(self) -> None:
        self.version = 0


def snapshot(root: Path) -> dict[Path, int]:
    """Modification time (ns) of every watched file."""
    return {
        path: path.stat().st_mtime_ns
        for name in WATCHED
        for path in (root / name).rglob("*")
        if path.is_file()
    }


def rebuild(root: Path, out: Path, state: State) -> None:
    try:
        codes = build(root, out, dev=True)
    except BuildError as exc:
        print(f"[{time.strftime('%H:%M:%S')}] build failed, keeping previous output:\n{exc}")
    else:
        state.version += 1
        print(f"[{time.strftime('%H:%M:%S')}] rebuilt ({', '.join(codes)})")


def watch(root: Path, out: Path, state: State) -> None:
    seen = snapshot(root)
    while True:
        time.sleep(POLL_SECONDS)
        # A file can vanish between listing and stat (editor save): retry on the next tick.
        with contextlib.suppress(FileNotFoundError):
            current = snapshot(root)
            if current != seen:
                seen = current
                rebuild(root, out, state)


def make_handler(out: Path, state: State) -> type[SimpleHTTPRequestHandler]:
    class Handler(SimpleHTTPRequestHandler):
        def __init__(
            self, request: socket.socket, client_address: tuple[str, int], server: BaseServer
        ) -> None:
            super().__init__(request, client_address, server, directory=str(out))

        def do_GET(self) -> None:
            if self.path == "/__version":
                self._send(str(state.version).encode(), "text/plain")
            elif self.path == "/__livereload.js":
                self._send(LIVERELOAD_JS, "application/javascript")
            else:
                super().do_GET()

        def _send(self, body: bytes, content_type: str) -> None:
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def end_headers(self) -> None:
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def log_message(self, format: str, *args: object) -> None:
            if "/__version" not in str(args[0]):
                super().log_message(format, *args)

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve the site and rebuild it on change")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root")
    parser.add_argument("--out", type=Path, default=None, help="output dir (default: <root>/dist)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    root: Path = args.root
    out: Path = args.out or root / "dist"

    state = State()
    try:
        build(root, out, dev=True)
    except BuildError as exc:
        print(f"Initial build failed:\n{exc}", file=sys.stderr)
        sys.exit(1)

    threading.Thread(target=watch, args=(root, out, state), daemon=True).start()
    try:
        server = ThreadingHTTPServer((args.host, args.port), make_handler(out, state))
    except OSError as exc:
        print(
            f"Cannot listen on {args.host}:{args.port}: {exc}\nTry --port <other>", file=sys.stderr
        )
        sys.exit(1)
    print(f"Serving http://{args.host}:{args.port} (watching {', '.join(WATCHED)}), Ctrl+C to stop")
    with contextlib.suppress(KeyboardInterrupt):
        server.serve_forever()
    server.server_close()

"""Zero-dependency local HTTP + JSON API server for MemBridge Visual UI."""

from __future__ import annotations

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
import webbrowser

from .. import __version__
from ..adapters import ADAPTER_CLASSES
from ..doctor import diagnose_memories
from ..sync import scan_all, sync_memories

INDEX_HTML_PATH = Path(__file__).parent / "index.html"


def _shorten_home(value: str, home: Path | None) -> str:
    """Replace the local home directory prefix with `~` for clean, privacy-safe UI display."""
    resolved = str((Path(home) if home is not None else Path.home()).resolve())
    raw_home = str(Path(home) if home is not None else Path.home())
    out = value
    for prefix in (resolved, raw_home):
        if prefix and prefix in out:
            out = out.replace(prefix, "~")
    return out


def _sanitize_dict(obj: Any, home: Path | None) -> Any:
    if isinstance(obj, str):
        return _shorten_home(obj, home)
    if isinstance(obj, list):
        return [_sanitize_dict(v, home) for v in obj]
    if isinstance(obj, dict):
        return {k: _sanitize_dict(v, home) for k, v in obj.items()}
    return obj


def make_handler(home: Path | None = None) -> type[BaseHTTPRequestHandler]:
    """Create a request handler bound to a specific home directory."""

    class MemBridgeHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            # Keep terminal output quiet unless debugging.
            return

        def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
            safe_payload = _sanitize_dict(payload, home)
            raw = json.dumps(safe_payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _send_html(self, html: str) -> None:
            raw = html.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_json_body(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length <= 0:
                return {}
            body = self.rfile.read(length)
            return json.loads(body.decode("utf-8"))

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path in ("/", "/index.html"):
                self._send_html(INDEX_HTML_PATH.read_text(encoding="utf-8"))
                return

            if parsed.path == "/api/overview":
                statuses, memories = scan_all(home=home)
                issues = diagnose_memories(memories)
                self._send_json(
                    {
                        "version": __version__,
                        "harnesses": [s.to_dict() for s in statuses],
                        "memories": [m.to_dict() for m in memories],
                        "issues": [i.to_dict() for i in issues],
                        "stats": {
                            "total_memories": len(memories),
                            "total_tokens": sum(m.token_estimate for m in memories),
                            "detected_harnesses": sum(1 for s in statuses if s.detected),
                            "issue_count": len(issues),
                        },
                    }
                )
                return

            if parsed.path == "/api/doctor":
                _, memories = scan_all(home=home)
                issues = diagnose_memories(memories)
                self._send_json({"issues": [i.to_dict() for i in issues]})
                return

            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

        def _is_trusted_post(self) -> tuple[bool, HTTPStatus, str]:
            content_type = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
            if content_type != "application/json":
                return (
                    False,
                    HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                    "Content-Type must be application/json",
                )

            sec_fetch_site = (self.headers.get("Sec-Fetch-Site") or "").strip().lower()
            if sec_fetch_site and sec_fetch_site not in ("same-origin", "none"):
                return (
                    False,
                    HTTPStatus.FORBIDDEN,
                    "Cross-site POST requests are rejected",
                )

            origin = (self.headers.get("Origin") or "").strip()
            if origin:
                parsed_origin = urlparse(origin)
                server_port = self.server.server_address[1]
                allowed_hosts = {"127.0.0.1", "localhost", "::1"}
                if (
                    parsed_origin.scheme != "http"
                    or parsed_origin.hostname not in allowed_hosts
                    or parsed_origin.port != server_port
                ):
                    return (
                        False,
                        HTTPStatus.FORBIDDEN,
                        "Untrusted Origin header",
                    )

            return True, HTTPStatus.OK, ""

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path not in ("/api/sync/preview", "/api/sync/apply"):
                self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
                return

            ok, err_status, err_msg = self._is_trusted_post()
            if not ok:
                self._send_json({"error": err_msg}, status=err_status)
                return

            try:
                payload = self._read_json_body()
                sources = payload.get("sources") or list(ADAPTER_CLASSES.keys())
                targets = payload.get("targets") or []
                memory_ids_raw = payload.get("memory_ids")
                memory_ids = set(memory_ids_raw) if memory_ids_raw is not None else None
                redact = bool(payload.get("redact", True))
                apply = parsed.path == "/api/sync/apply"

                results = sync_memories(
                    source_harnesses=sources,
                    target_harnesses=targets,
                    home=home,
                    memory_ids=memory_ids,
                    redact=redact,
                    apply=apply,
                )
                self._send_json({"results": [r.to_dict() for r in results]})
            except (ValueError, json.JSONDecodeError) as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)

    return MemBridgeHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    home: Path | None = None,
) -> ThreadingHTTPServer:
    """Create a configured ThreadingHTTPServer instance."""
    return ThreadingHTTPServer((host, port), make_handler(home=home))


def serve_ui(
    host: str = "127.0.0.1",
    port: int = 8765,
    home: Path | None = None,
    open_browser: bool = True,
) -> None:
    """Run the local MemBridge Visual UI server until Ctrl+C."""
    server = create_server(host=host, port=port, home=home)
    url = f"http://{host}:{port}"
    print(f"MemBridge Visual UI running at {url} (Press Ctrl+C to stop)")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down MemBridge UI.")
    finally:
        server.server_close()

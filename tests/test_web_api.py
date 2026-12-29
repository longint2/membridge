"""Integration tests for MemBridge local Visual UI HTTP server & REST API."""

from __future__ import annotations

import json
from pathlib import Path
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from membridge.web.server import create_server


def test_web_ui_and_sync_endpoints(tmp_path: Path) -> None:
    codex_mem = tmp_path / ".codex" / "memories_v2"
    codex_mem.mkdir(parents=True)
    (codex_mem / "memory_summary.md").write_text(
        "# Repo Convention\n\nUse conventional commits.\n",
        encoding="utf-8",
    )
    (tmp_path / ".config" / "opencode").mkdir(parents=True)

    server = create_server(host="127.0.0.1", port=0, home=tmp_path)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        # 1. HTML dashboard
        with urlopen(f"http://127.0.0.1:{port}/") as resp:
            assert resp.status == 200
            html = resp.read().decode("utf-8")
            assert "MemBridge" in html

        # 2. Overview API
        with urlopen(f"http://127.0.0.1:{port}/api/overview") as resp:
            data = json.loads(resp.read().decode("utf-8"))
            assert data["stats"]["total_memories"] == 1
            assert data["memories"][0]["harness"] == "codex"

        # 3. Preview sync via POST
        req = Request(
            f"http://127.0.0.1:{port}/api/sync/preview",
            data=json.dumps({"sources": ["codex"], "targets": ["opencode"]}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req) as resp:
            preview = json.loads(resp.read().decode("utf-8"))
            assert preview["results"][0]["changed"] is True
            assert preview["results"][0]["applied"] is False

        # 4. Apply sync via POST
        req_apply = Request(
            f"http://127.0.0.1:{port}/api/sync/apply",
            data=json.dumps({"sources": ["codex"], "targets": ["opencode"]}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req_apply) as resp:
            applied = json.loads(resp.read().decode("utf-8"))
            assert applied["results"][0]["applied"] is True
            assert (tmp_path / ".config" / "opencode" / "AGENTS.md").is_file()

        # 5. Reject text/plain and cross-origin CSRF POSTs
        req_text = Request(
            f"http://127.0.0.1:{port}/api/sync/apply",
            data=json.dumps({"sources": ["codex"], "targets": ["opencode"], "redact": False}).encode("utf-8"),
            headers={"Content-Type": "text/plain"},
            method="POST",
        )
        with pytest.raises(HTTPError) as exc_text:
            urlopen(req_text)
        assert exc_text.value.code == 415

        req_evil_origin = Request(
            f"http://127.0.0.1:{port}/api/sync/apply",
            data=json.dumps({"sources": ["codex"], "targets": ["opencode"], "redact": False}).encode("utf-8"),
            headers={"Content-Type": "application/json", "Origin": "https://evil.example"},
            method="POST",
        )
        with pytest.raises(HTTPError) as exc_origin:
            urlopen(req_evil_origin)
        assert exc_origin.value.code == 403
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

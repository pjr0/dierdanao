import json
import logging
import subprocess
from typing import Any

from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type, before_log

from .exceptions import OpenMemError, OpenMemTimeout, OpenMemNotFound
from .models import Memory, SearchResult

logger = logging.getLogger("open_mem_client")


class OpenMemClient:
    """Wraps the open-mem CLI with retry logic and typed return values.

    All methods call open-mem via subprocess, parse the JSON output,
    and return typed dataclasses. Transient errors are retried with
    exponential backoff (up to 3 attempts).
    """

    def __init__(self, open_mem_path: str = "open-mem"):
        self._open_mem_path = open_mem_path

    # ── internal subprocess runner with retry ──────────────────────────

    def _run(self, args: list[str]) -> str:
        try:
            result = subprocess.run(
                [self._open_mem_path, *args],
                capture_output=True,
                text=True,
                timeout=30,
            )
        except FileNotFoundError:
            raise OpenMemNotFound(
                f"open-mem executable not found at '{self._open_mem_path}'. "
                "Ensure open-mem is installed."
            )
        except subprocess.TimeoutExpired:
            raise OpenMemTimeout("open-mem command timed out (30s).")

        if result.returncode != 0:
            stderr = result.stderr.strip() or "unknown error"
            raise OpenMemError(f"open-mem exited with code {result.returncode}: {stderr}")

        return result.stdout

    _run = retry(
        retry=retry_if_exception_type((OpenMemError, OpenMemTimeout)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5),
        reraise=True,
        before=before_log(logger, logging.DEBUG),
    )(_run)  # type: ignore[method-assign]

    # ── high-level API methods ─────────────────────────────────────────

    def add(self, content: str, metadata: dict | None = None,
            skip_dedup: bool = False) -> dict[str, Any]:
        """Add a new memory. Returns the engine response dict."""
        cmd = ["add", content, "--json"]
        if skip_dedup:
            cmd.append("--no-dedup")
        if metadata:
            cmd.extend(["--meta", json.dumps(metadata, ensure_ascii=False)])
        out = self._run(cmd)
        return json.loads(out)

    def search(self, query: str, top_k: int = 5) -> list[SearchResult]:
        """Search for memories similar to *query*."""
        out = self._run(["search", query, "--top-k", str(top_k), "--json"])
        data = json.loads(out)
        if isinstance(data, list):
            raw = data
        elif isinstance(data, dict):
            raw = data.get("results", data.get("matches", []))
        else:
            raw = []
        return [SearchResult.from_dict(item) for item in raw]

    def list_memories(self, recent: int = 10) -> list[Memory]:
        """List recent memories."""
        out = self._run(["list", "--recent", str(recent), "--json"])
        data = json.loads(out)
        raw = data if isinstance(data, list) else []
        return [Memory.from_dict(item) for item in raw]

    def list_all(self) -> list[Memory]:
        """Fetch ALL memories by requesting a large number."""
        return self.list_memories(recent=99999)

    def stats(self) -> dict[str, Any]:
        """Get memory engine statistics."""
        out = self._run(["stats", "--json"])
        return json.loads(out)

    def delete(self, memory_id: str) -> dict[str, Any]:
        """Delete a memory by ID."""
        out = self._run(["delete", "--id", memory_id, "--json"])
        return json.loads(out)

    def update(self, memory_id: str, content: str) -> dict[str, Any]:
        """Update a memory's content."""
        out = self._run(["update", "--id", memory_id, "--content", content, "--json"])
        return json.loads(out)

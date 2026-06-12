import json
import subprocess
from unittest.mock import patch, MagicMock

import pytest

from dierdanao.open_mem_client import OpenMemClient, SearchResult, Memory
from dierdanao.open_mem_client.exceptions import OpenMemError, OpenMemTimeout, OpenMemNotFound


# ── helpers ──────────────────────────────────────────────────────────────

SAMPLE_MEMORY = {
    "id": "mem_abc123",
    "content": "微服务架构下每个服务有独立数据库",
    "metadata": {"source": "obsidian/notes.md"},
    "created_at": "2025-01-01T00:00:00",
    "updated_at": "2025-01-01T00:00:00",
    "is_compressed": False,
}

SAMPLE_SEARCH_RESULT = {
    "id": "mem_abc123",
    "content": "微服务架构下每个服务有独立数据库",
    "score": 0.87,
    "metadata": {},
    "created_at": "2025-01-01T00:00:00",
    "updated_at": "2025-01-01T00:00:00",
}


def mock_subprocess(stdout: str, returncode: int = 0, stderr: str = ""):
    m = MagicMock()
    m.stdout = stdout
    m.returncode = returncode
    m.stderr = stderr
    return m


# ── OpenMemClient tests ─────────────────────────────────────────────────

class TestClientAdd:
    # CLIENT-001
    def test_add_returns_dict(self):
        expected = {"status": "success", "memory_id": "mem_abc123", "content": "test"}
        with patch("subprocess.run", return_value=mock_subprocess(json.dumps(expected))):
            client = OpenMemClient()
            result = client.add("test")
        assert result["status"] == "success"
        assert result["memory_id"] == "mem_abc123"


class TestClientSearch:
    # CLIENT-003
    def test_search_returns_search_results(self):
        output = json.dumps([SAMPLE_SEARCH_RESULT])
        with patch("subprocess.run", return_value=mock_subprocess(output)):
            client = OpenMemClient()
            results = client.search("微服务")
        assert len(results) == 1
        assert isinstance(results[0], SearchResult)
        assert results[0].id == "mem_abc123"
        assert results[0].score == 0.87

    # CLIENT-003
    def test_search_handles_results_field(self):
        output = json.dumps({"status": "success", "results": [SAMPLE_SEARCH_RESULT]})
        with patch("subprocess.run", return_value=mock_subprocess(output)):
            client = OpenMemClient()
            results = client.search("微服务")
        assert len(results) == 1
        assert results[0].id == "mem_abc123"

    # CLIENT-003
    def test_search_handles_matches_field(self):
        output = json.dumps({"status": "success", "matches": [SAMPLE_SEARCH_RESULT]})
        with patch("subprocess.run", return_value=mock_subprocess(output)):
            client = OpenMemClient()
            results = client.search("微服务")
        assert len(results) == 1
        assert results[0].id == "mem_abc123"

    # CLIENT-003
    def test_search_empty(self):
        with patch("subprocess.run", return_value=mock_subprocess("[]")):
            client = OpenMemClient()
            results = client.search("nothing")
        assert results == []


class TestClientList:
    # CLIENT-004
    def test_list_returns_memories(self):
        output = json.dumps([SAMPLE_MEMORY])
        with patch("subprocess.run", return_value=mock_subprocess(output)):
            client = OpenMemClient()
            memories = client.list_memories()
        assert len(memories) == 1
        assert isinstance(memories[0], Memory)
        assert memories[0].id == "mem_abc123"

    # CLIENT-005
    def test_list_all(self):
        output = json.dumps([SAMPLE_MEMORY])
        with patch("subprocess.run", return_value=mock_subprocess(output)):
            client = OpenMemClient()
            memories = client.list_all()
        assert len(memories) == 1


class TestClientStats:
    # CLIENT-006
    def test_stats_returns_dict(self):
        output = json.dumps({"total_memories": 5, "vector_dimension": 768})
        with patch("subprocess.run", return_value=mock_subprocess(output)):
            client = OpenMemClient()
            stats = client.stats()
        assert stats["total_memories"] == 5


class TestClientDelete:
    # CLIENT-006
    def test_delete_returns_dict(self):
        output = json.dumps({"status": "success", "memory_id": "mem_abc"})
        with patch("subprocess.run", return_value=mock_subprocess(output)):
            client = OpenMemClient()
            result = client.delete("mem_abc")
        assert result["status"] == "success"


class TestClientUpdate:
    # CLIENT-006
    def test_update_returns_dict(self):
        output = json.dumps({"status": "success", "memory_id": "mem_abc", "content": "updated"})
        with patch("subprocess.run", return_value=mock_subprocess(output)):
            client = OpenMemClient()
            result = client.update("mem_abc", "updated")
        assert result["content"] == "updated"


# ── Error handling tests ────────────────────────────────────────────────

class TestClientErrors:
    # CLIENT-008
    def test_file_not_found(self):
        with patch("subprocess.run", side_effect=FileNotFoundError()):
            client = OpenMemClient()
            with pytest.raises(OpenMemNotFound):
                client.search("test")

    # CLIENT-008
    def test_timeout(self):
        with patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="open-mem", timeout=30)):
            client = OpenMemClient()
            with pytest.raises(OpenMemTimeout):
                client.search("test")

    # CLIENT-008
    def test_nonzero_exit(self):
        with patch("subprocess.run", return_value=mock_subprocess("", returncode=1, stderr="error msg")):
            client = OpenMemClient()
            with pytest.raises(OpenMemError, match="exited with code 1"):
                client.search("test")

    # CLIENT-008
    def test_invalid_json(self):
        with patch("subprocess.run", return_value=mock_subprocess("not json")):
            client = OpenMemClient()
            with pytest.raises(json.JSONDecodeError):
                client.search("test")


# ── Retry behavior tests ────────────────────────────────────────────────

class TestClientRetry:
    # CLIENT-007
    def test_retry_on_failure_then_succeed(self):
        fail = mock_subprocess("", returncode=1, stderr="transient error")
        success = mock_subprocess(json.dumps([SAMPLE_SEARCH_RESULT]))
        with patch("subprocess.run", side_effect=[fail, fail, success]) as mock_run:
            client = OpenMemClient()
            results = client.search("微服务")
        assert len(results) == 1
        assert mock_run.call_count == 3

    # CLIENT-007
    def test_retry_exhausted(self):
        fail = mock_subprocess("", returncode=1, stderr="persistent error")
        with patch("subprocess.run", return_value=fail) as mock_run:
            client = OpenMemClient()
            with pytest.raises(OpenMemError):
                client.search("test")
        # retry after 2 failed attempts = 3 total calls
        assert mock_run.call_count == 3


# ── Direct subprocess args tests ────────────────────────────────────────

class TestClientSubprocessArgs:
    # CLIENT-009
    def test_search_args(self):
        output = json.dumps([SAMPLE_SEARCH_RESULT])
        with patch("subprocess.run", return_value=mock_subprocess(output)) as mock_run:
            client = OpenMemClient("custom-open-mem")
            client.search("query text", top_k=3)
        args = mock_run.call_args[0][0]
        assert args[0] == "custom-open-mem"
        assert args[1] == "search"
        assert "query text" in args
        assert "--top-k" in args
        assert "3" in args

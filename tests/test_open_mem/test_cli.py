import json
import tempfile
import os
from pathlib import Path

import pytest
from typer.testing import CliRunner

from dierdanao.open_mem.cli import app
from dierdanao.open_mem.config import Settings

runner = CliRunner()


@pytest.fixture
def data_dir():
    with tempfile.TemporaryDirectory() as tmp:
        yield tmp


class TestCliAdd:
    # OPENMEM-001
    def test_add_basic(self, data_dir):
        result = runner.invoke(app, [
            "add", "hello world",
            "--data-dir", data_dir,
            "--json",
        ])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["status"] == "success"
        assert data["memory_id"].startswith("mem_")

    # OPENMEM-001
    def test_add_with_meta(self, data_dir):
        result = runner.invoke(app, [
            "add", "test memory",
            "--meta", '{"source": "test"}',
            "--data-dir", data_dir,
            "--json",
        ])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["metadata"]["source"] == "test"

    # OPENMEM-001
    def test_add_no_dedup(self, data_dir):
        runner.invoke(app, ["add", "unique content", "--data-dir", data_dir, "--json"])
        result = runner.invoke(app, [
            "add", "unique content",
            "--no-dedup",
            "--data-dir", data_dir,
            "--json",
        ])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["status"] == "success"


class TestCliSearch:
    # OPENMEM-002
    def test_search_basic(self, data_dir):
        runner.invoke(app, ["add", "machine learning", "--data-dir", data_dir, "--json"])
        result = runner.invoke(app, [
            "search", "machine",
            "--data-dir", data_dir,
            "--json",
        ])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert isinstance(data, list)
        assert len(data) >= 1

    # OPENMEM-002
    def test_search_empty(self, data_dir):
        result = runner.invoke(app, [
            "search", "nonexistent",
            "--data-dir", data_dir,
            "--json",
        ])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert isinstance(data, list)

    # OPENMEM-002
    def test_search_with_top_k(self, data_dir):
        for text in ["a", "b", "c", "d", "e"]:
            runner.invoke(app, ["add", f"search test memory {text}", "--data-dir", data_dir, "--json"])
        result = runner.invoke(app, [
            "search", "search test",
            "--top-k", "3",
            "--data-dir", data_dir,
            "--json",
        ])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert len(data) <= 3


class TestCliDelete:
    # OPENMEM-003
    def test_delete_existing(self, data_dir):
        add_result = runner.invoke(app, ["add", "to delete", "--data-dir", data_dir, "--json"])
        mid = json.loads(add_result.output)["memory_id"]
        result = runner.invoke(app, [
            "delete", "--id", mid,
            "--data-dir", data_dir,
            "--json",
        ])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["status"] == "success"

    # OPENMEM-003
    def test_delete_not_found(self, data_dir):
        result = runner.invoke(app, [
            "delete", "--id", "mem_nonexistent",
            "--data-dir", data_dir,
            "--json",
        ])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["status"] == "not_found"


class TestCliUpdate:
    # OPENMEM-004
    def test_update_content(self, data_dir):
        add_result = runner.invoke(app, ["add", "original", "--data-dir", data_dir, "--json"])
        mid = json.loads(add_result.output)["memory_id"]
        result = runner.invoke(app, [
            "update", "--id", mid, "--content", "updated",
            "--data-dir", data_dir,
            "--json",
        ])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["content"] == "updated"


class TestCliList:
    # OPENMEM-005
    def test_list_empty(self, data_dir):
        result = runner.invoke(app, ["list", "--data-dir", data_dir, "--json"])
        assert result.exit_code == 0

    # OPENMEM-005
    def test_list_with_memories(self, data_dir):
        runner.invoke(app, ["add", "first", "--data-dir", data_dir, "--json"])
        runner.invoke(app, ["add", "second", "--no-dedup", "--data-dir", data_dir, "--json"])
        result = runner.invoke(app, ["list", "--recent", "10", "--data-dir", data_dir, "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert len(data) >= 2


class TestCliStats:
    # OPENMEM-006
    def test_stats(self, data_dir):
        runner.invoke(app, ["add", "test stat", "--data-dir", data_dir, "--json"])
        result = runner.invoke(app, ["stats", "--data-dir", data_dir, "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "total_memories" in data
        assert data["total_memories"] >= 1


class TestCliInit:
    # OPENMEM-020
    def test_init(self, data_dir):
        result = runner.invoke(app, ["init", "--data-dir", data_dir, "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["status"] == "success"
        assert data["dimension"] == 1024


class TestCliHelp:
    # OPENMEM-019
    def test_help(self):
        result = runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "open-mem" in result.output
        assert "add" in result.output
        assert "search" in result.output
        assert "delete" in result.output
        assert "compress" in result.output
        assert "list" in result.output
        assert "stats" in result.output
        assert "inspect" in result.output
        assert "init" in result.output


class TestCliReindex:
    # OPENMEM-013
    def test_reindex_empty(self, data_dir):
        result = runner.invoke(app, ["reindex", "--data-dir", data_dir, "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["status"] == "success"
        assert data["reindexed_count"] == 0

    # OPENMEM-013
    def test_reindex_after_add(self, data_dir):
        runner.invoke(app, ["add", "memory A", "--data-dir", data_dir, "--json"])
        runner.invoke(app, ["add", "memory B", "--no-dedup", "--data-dir", data_dir, "--json"])
        result = runner.invoke(app, ["reindex", "--data-dir", data_dir, "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["reindexed_count"] == 2
        assert data["dimension"] > 0


class TestCliCompress:
    # OPENMEM-007
    def test_compress_no_memories(self, data_dir):
        result = runner.invoke(app, ["compress", "--topic", "test", "--data-dir", data_dir, "--json"])
        assert result.exit_code == 0

    # OPENMEM-007
    def test_compress_with_memories(self, data_dir):
        runner.invoke(app, ["add", "kubernetes is great for orchestration", "--data-dir", data_dir, "--json"])
        runner.invoke(app, ["add", "kubernetes helps with scaling", "--no-dedup", "--data-dir", data_dir, "--json"])
        runner.invoke(app, ["add", "kubernetes manages containers", "--no-dedup", "--data-dir", data_dir, "--json"])
        result = runner.invoke(app, ["compress", "--topic", "kubernetes", "--data-dir", data_dir, "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["status"] == "success"

    # OPENMEM-007
    def test_compress_keep_originals(self, data_dir):
        runner.invoke(app, ["add", "docker container management", "--data-dir", data_dir, "--json"])
        runner.invoke(app, ["add", "docker image building", "--no-dedup", "--data-dir", data_dir, "--json"])
        runner.invoke(app, ["add", "docker compose services", "--no-dedup", "--data-dir", data_dir, "--json"])
        result = runner.invoke(app, [
            "compress", "--topic", "docker",
            "--keep-originals", "--data-dir", data_dir, "--json",
        ])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["status"] == "success"


class TestCliInspect:
    # OPENMEM-012
    def test_inspect_not_found(self, data_dir):
        result = runner.invoke(app, ["inspect", "--id", "mem_nonexistent", "--data-dir", data_dir, "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["status"] == "not_found"

    # OPENMEM-012
    def test_inspect_existing(self, data_dir):
        add_result = runner.invoke(app, ["add", "test memory", "--data-dir", data_dir, "--json"])
        mid = json.loads(add_result.output)["memory_id"]
        result = runner.invoke(app, ["inspect", "--id", mid, "--data-dir", data_dir, "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["id"] == mid
import json
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from dierdanao.contradiction_finder.cli import app, _output_json, _output_markdown
from dierdanao.contradiction_finder.models import Contradiction, Evidence, Memory

runner = CliRunner()


def test_cli_help():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "similarity-threshold" in result.output


# CONTR-008
def test_cli_open_mem_not_found():
    result = runner.invoke(
        app, ["--open-mem-path", "/nonexistent/open-mem"]
    )
    assert result.exit_code == 1
    assert "Error" in result.output


def test_output_json_format(monkeypatch):
    mem_a = Memory(id="a", content="单体数据库很方便", keywords=["单体", "数据库"])
    mem_b = Memory(id="b", content="微服务架构应该避免共享数据库", keywords=["微服务", "共享数据库"])
    c = Contradiction(
        memory_a=mem_a,
        memory_b=mem_b,
        similarity=0.83,
        evidence=[Evidence(type="对立关键词", detail="test")],
    )
    result = _output_json([c], 2, 0.75, "2026-05-15T16:00:00Z")
    data = json.loads(result)
    assert data["total_memories"] == 2
    assert len(data["contradictions"]) == 1
    assert data["contradictions"][0]["similarity"] == 0.83
    assert data["contradictions"][0]["evidence"][0]["type"] == "对立关键词"


# CONTR-005
def test_output_json_empty():
    result = _output_json([], 0, 0.75, "2026-05-15T16:00:00Z")
    data = json.loads(result)
    assert data["contradictions"] == []


# CONTR-007
def test_output_markdown_with_contradictions():
    mem_a = Memory(id="a", content="单体应用共享数据库，跨表 JOIN 很方便", keywords=["单体"])
    mem_b = Memory(id="b", content="微服务架构应该避免共享数据库", keywords=["微服务"])
    c = Contradiction(
        memory_a=mem_a,
        memory_b=mem_b,
        similarity=0.83,
        evidence=[Evidence(type="对立关键词", detail="共享数据库被肯定 vs 被否定")],
    )
    result = _output_markdown([c], 2, 0.75, "2026-05-15T16:00:00Z")
    assert "潜在矛盾报告" in result
    assert "0.83" in result
    assert "对立关键词" in result


# CONTR-005
def test_output_markdown_empty():
    result = _output_markdown([], 0, 0.75, "2026-05-15T16:00:00Z")
    assert "未发现潜在矛盾" in result


def test_cli_invalid_output_format():
    result = runner.invoke(app, ["--output", "xml"])
    assert result.exit_code == 0
    assert "潜在矛盾报告" in result.output


# CONTR-003
def test_cli_similarity_threshold_high(monkeypatch):
    """High --similarity-threshold returns no contradictions for low-sim pairs."""
    from dierdanao.contradiction_finder.models import Memory as Mem
    mock_memories = [
        Mem(id="a", content="单体应用共享数据库很方便", keywords=["单体", "数据库"]),
        Mem(id="b", content="微服务架构应该避免共享数据库", keywords=["微服务", "数据库"]),
    ]
    monkeypatch.setattr(
        "dierdanao.contradiction_finder.cli.fetch_memories",
        lambda path: mock_memories,
    )
    result = runner.invoke(app, ["--similarity-threshold", "0.99", "--output", "json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert len(data["contradictions"]) == 0


# CONTR-003
def test_cli_similarity_threshold_low(monkeypatch):
    """Low --similarity-threshold returns contradictions."""
    from dierdanao.contradiction_finder.models import Memory as Mem
    mock_memories = [
        Mem(id="a", content="单体应用共享数据库很方便", keywords=["单体", "数据库"]),
        Mem(id="b", content="微服务架构应该避免共享数据库", keywords=["微服务", "数据库"]),
    ]
    monkeypatch.setattr(
        "dierdanao.contradiction_finder.cli.fetch_memories",
        lambda path: mock_memories,
    )
    result = runner.invoke(app, ["--similarity-threshold", "0.0", "--output", "json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert len(data["contradictions"]) >= 1


def test_cli_max_pairs(monkeypatch):
    """--max-pairs limits contradiction output count."""
    from dierdanao.contradiction_finder.models import Memory as Mem
    mock_memories = [
        Mem(id=f"mem_{i}", content=f"content number {i} about database", keywords=["database"])
        for i in range(20)
    ]
    monkeypatch.setattr(
        "dierdanao.contradiction_finder.cli.fetch_memories",
        lambda path: mock_memories,
    )
    result = runner.invoke(app, ["--max-pairs", "3", "--similarity-threshold", "0.0", "--output", "json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert len(data["contradictions"]) <= 3


# CONTR-004
def test_cli_dictionary_not_found():
    """--dictionary pointing to nonexistent file returns error."""
    result = runner.invoke(app, ["--dictionary", "/nonexistent/dict.json"])
    assert result.exit_code == 1

import json

from typer.testing import CliRunner

from dierdanao.knowledge_synthesis.cli import app, _output_json, _output_markdown
from dierdanao.knowledge_synthesis.synthesis import Memory, DuplicatePair, SynthesisResult

runner = CliRunner()


def test_cli_help():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "topic" in result.output
    assert "min-count" in result.output


# SYNTH-007
def test_cli_open_mem_not_found():
    result = runner.invoke(
        app, ["--open-mem-path", "/nonexistent/open-mem"]
    )
    assert result.exit_code == 1
    assert "Error" in result.output or "error" in result.output


def test_output_json_ready():
    mems = [
        Memory(id="mem_001", content="微服务架构独立数据库", created_at="2026-05-15T12:00:00Z"),
        Memory(id="mem_002", content="Saga 模式处理分布式事务", created_at="2026-05-14T09:00:00Z"),
    ]
    dups = [
        DuplicatePair(
            memory_a=mems[0], memory_b=mems[1], similarity=0.95
        )
    ]
    result = SynthesisResult(
        topic="微服务数据库",
        candidates=mems,
        duplicates=dups,
        status="ready",
        scan_time="2026-05-15T18:00:00Z",
        time_span={"earliest": "2026-05-14T09:00:00Z", "latest": "2026-05-15T12:00:00Z"},
    )
    output = _output_json(result)
    data = json.loads(output)
    assert data["topic"] == "微服务数据库"
    assert data["status"] == "ready"
    assert data["total_candidates"] == 2
    assert len(data["candidates"]) == 2
    assert len(data["duplicates"]) == 1
    assert data["duplicates"][0]["similarity"] == 0.95


def test_output_json_insufficient():
    result = SynthesisResult(
        topic="容器安全",
        candidates=[],
        duplicates=[],
        status="insufficient",
        scan_time="2026-05-15T18:00:00Z",
        message="该主题仅 3 条记忆，不足最低合成阈值 5 条。",
    )
    output = _output_json(result)
    data = json.loads(output)
    assert data["topic"] == "容器安全"
    assert data["status"] == "insufficient"
    assert "不足最低合成阈值" in data["message"]


def test_output_json_empty_candidates():
    result = SynthesisResult(
        topic="test",
        candidates=[],
        duplicates=[],
        status="ready",
        scan_time="2026-05-15T18:00:00Z",
        time_span=None,
    )
    output = _output_json(result)
    data = json.loads(output)
    assert data["total_candidates"] == 0
    assert data["candidates"] == []


def test_output_json_error():
    result = SynthesisResult(
        topic="test",
        candidates=[],
        duplicates=[],
        status="error",
        scan_time="2026-05-15T18:00:00Z",
        message="open-mem executable not found",
    )
    output = _output_json(result)
    data = json.loads(output)
    assert data["status"] == "error"
    assert "not found" in data["message"]


# SYNTH-006
def test_output_markdown_ready():
    mems = [
        Memory(id="mem_001", content="微服务架构独立数据库", created_at="2026-05-15T12:00:00Z"),
    ]
    result = SynthesisResult(
        topic="微服务数据库",
        candidates=mems,
        duplicates=[],
        status="ready",
        scan_time="2026-05-15T18:00:00Z",
        time_span={"earliest": "2026-05-14T00:00:00Z", "latest": "2026-05-15T00:00:00Z"},
    )
    output = _output_markdown(result)
    assert "知识合成候选包" in output
    assert "微服务数据库" in output
    assert "合成建议" in output


# SYNTH-006
def test_output_markdown_insufficient():
    result = SynthesisResult(
        topic="容器安全",
        candidates=[],
        duplicates=[],
        status="insufficient",
        scan_time="2026-05-15T18:00:00Z",
        message="该主题仅 3 条记忆，不足最低合成阈值 5 条。",
    )
    output = _output_markdown(result)
    assert "记忆不足" in output
    assert "3 条" in output


def test_output_markdown_error():
    result = SynthesisResult(
        topic="test",
        candidates=[],
        duplicates=[],
        status="error",
        scan_time="",
        message="open-mem not found",
    )
    output = _output_markdown(result)
    assert "Error" in output
    assert "not found" in output


# SYNTH-006
def test_output_markdown_with_duplicates():
    mem_a = Memory(id="mem_001", content="微服务架构中每个服务有自己独立的数据库")
    mem_b = Memory(id="mem_002", content="微服务架构中每个服务有自己独立的数据库")
    dups = [DuplicatePair(memory_a=mem_a, memory_b=mem_b, similarity=0.99)]
    result = SynthesisResult(
        topic="微服务",
        candidates=[mem_a, mem_b],
        duplicates=dups,
        status="ready",
        scan_time="2026-05-15T18:00:00Z",
    )
    output = _output_markdown(result)
    assert "高度重复记忆" in output
    assert "0.99" in output


def test_cli_default_output_format():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "--output" in result.output


def test_cli_invalid_output_format():
    result = runner.invoke(app, ["--output", "xml"])
    assert result.exit_code == 0

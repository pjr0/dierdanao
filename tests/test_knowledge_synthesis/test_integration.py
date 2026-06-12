from types import SimpleNamespace

import pytest

from dierdanao.knowledge_synthesis.synthesis import (
    Memory,
    auto_select_topic,
    detect_duplicates,
    fetch_memories,
    synthesize,
)


def _sr(**kw):
    d = dict(id="x", content="test", score=0.9, metadata={}, created_at="", updated_at="")
    d.update(kw)
    return SimpleNamespace(**d)


def _mr(**kw):
    d = dict(id="x", content="test", metadata={}, created_at="", updated_at="", is_compressed=False)
    d.update(kw)
    return SimpleNamespace(**d)


def test_fetch_memories_mocked_with_topic(monkeypatch):
    def mock_search(self, query, top_k=30):
        return [
            _sr(
                id="mem_001",
                content="微服务架构中每个服务有自己独立的数据库",
                created_at="2026-05-15T12:00:00Z",
                metadata={"title": "微服务数据库设计"},
            ),
            _sr(
                id="mem_002",
                content="Saga 模式适合分布式事务",
                created_at="2026-05-14T09:00:00Z",
                metadata={},
            ),
        ]

    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.search",
        mock_search,
    )
    memories = fetch_memories("open-mem", topic="微服务", search_k=30)
    assert len(memories) == 2
    assert memories[0].id == "mem_001"
    assert memories[0].metadata["title"] == "微服务数据库设计"
    assert memories[1].created_at == "2026-05-14T09:00:00Z"


def test_fetch_memories_mocked_list(monkeypatch):
    def mock_list(self, recent=10):
        return [
            _mr(
                id="mem_001",
                content="记忆一",
                created_at="2026-05-10T09:00:00Z",
                metadata={},
            ),
        ]

    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.list_memories",
        mock_list,
    )
    memories = fetch_memories("open-mem")
    assert len(memories) == 1
    assert memories[0].id == "mem_001"


# SYNTH-001
def test_end_to_end_with_topic(monkeypatch):
    def mock_search(self, query, top_k=30):
        return [
            _sr(id="mem_001", content="微服务架构中每个服务有自己独立的数据库", created_at="2026-05-15T12:00:00Z"),
            _sr(id="mem_002", content="Saga 模式处理分布式事务", created_at="2026-05-14T09:00:00Z"),
            _sr(id="mem_003", content="CQRS 模式用于跨服务查询", created_at="2026-05-13T09:00:00Z"),
            _sr(id="mem_004", content="数据库拆分面临事务一致性挑战", created_at="2026-05-12T09:00:00Z"),
            _sr(id="mem_005", content="微服务独立数据库实现松耦合", created_at="2026-05-11T09:00:00Z"),
            _sr(id="mem_006", content="API 网关统一入口管理", created_at="2026-05-10T09:00:00Z"),
        ]

    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.search",
        mock_search,
    )
    result = synthesize(topic="微服务", min_count=5)
    assert result.status == "ready"
    assert result.topic == "微服务"
    assert len(result.candidates) == 6
    assert result.candidates[0].id == "mem_001"


# SYNTH-002
def test_end_to_end_insufficient(monkeypatch):
    def mock_search(self, query, top_k=30):
        return [
            _sr(id="mem_001", content="容器安全最佳实践", created_at="2026-05-15T12:00:00Z"),
            _sr(id="mem_002", content="Docker 镜像扫描", created_at="2026-05-14T09:00:00Z"),
            _sr(id="mem_003", content="K8s 安全上下文", created_at="2026-05-13T09:00:00Z"),
        ]

    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.search",
        mock_search,
    )
    result = synthesize(topic="容器安全", min_count=5)
    assert result.status == "insufficient"
    assert "3 条记忆" in result.message


# SYNTH-004
def test_end_to_end_with_duplicates(monkeypatch):
    def mock_search(self, query, top_k=30):
        return [
            _sr(id="mem_001", content="微服务每个服务独立数据库实现松耦合", created_at="2026-05-15T12:00:00Z"),
            _sr(id="mem_002", content="微服务每个服务独立数据库实现松耦合", created_at="2026-05-14T09:00:00Z"),
            _sr(id="mem_003", content="Saga 处理分布式事务", created_at="2026-05-13T09:00:00Z"),
            _sr(id="mem_004", content="CQRS 跨服务查询", created_at="2026-05-12T09:00:00Z"),
            _sr(id="mem_005", content="数据库拆分事务一致性挑战", created_at="2026-05-11T09:00:00Z"),
        ]

    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.search",
        mock_search,
    )
    result = synthesize(topic="微服务", min_count=3)
    assert result.status == "ready"
    assert len(result.duplicates) >= 1


# SYNTH-005
def test_empty_library(monkeypatch):
    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.list_memories",
        lambda self, recent=10: [],
    )
    result = synthesize(min_count=5)
    assert result.status == "insufficient"


# SYNTH-006
def test_markdown_output_from_cli(monkeypatch):
    def mock_search(self, query, top_k=30):
        return [
            _sr(id="mem_001", content="微服务独立数据库", created_at="2026-05-15T12:00:00Z"),
            _sr(id="mem_002", content="Saga 分布式事务", created_at="2026-05-14T09:00:00Z"),
            _sr(id="mem_003", content="CQRS 跨服务查询", created_at="2026-05-13T09:00:00Z"),
            _sr(id="mem_004", content="数据库拆分挑战", created_at="2026-05-12T09:00:00Z"),
            _sr(id="mem_005", content="API 网关管理", created_at="2026-05-11T09:00:00Z"),
        ]

    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.search",
        mock_search,
    )
    from typer.testing import CliRunner
    from dierdanao.knowledge_synthesis.cli import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["--topic", "微服务", "--min-count", "3", "--output", "markdown"],
    )
    assert result.exit_code == 0
    assert "知识合成候选包" in result.output
    assert "|" in result.output
    assert "合成建议" in result.output


def test_json_output_from_cli(monkeypatch):
    import json

    def mock_search(self, query, top_k=30):
        return [
            _sr(id="mem_001", content="微服务独立数据库", created_at="2026-05-15T12:00:00Z"),
            _sr(id="mem_002", content="Saga 分布式事务", created_at="2026-05-14T09:00:00Z"),
            _sr(id="mem_003", content="CQRS 跨服务查询", created_at="2026-05-13T09:00:00Z"),
            _sr(id="mem_004", content="数据库拆分挑战", created_at="2026-05-12T09:00:00Z"),
            _sr(id="mem_005", content="API 网关管理", created_at="2026-05-11T09:00:00Z"),
        ]

    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.search",
        mock_search,
    )
    from typer.testing import CliRunner
    from dierdanao.knowledge_synthesis.cli import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["--topic", "微服务", "--min-count", "3", "--output", "json"],
    )
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data["status"] == "ready"
    assert data["topic"] == "微服务"
    assert len(data["candidates"]) == 5


# SYNTH-003
def test_auto_select_topic_selects_largest_cluster(monkeypatch):
    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.list_memories",
        lambda self, recent=10: [
            _mr(id="mem_001", content="微服务架构独立数据库", created_at="2026-05-15T12:00:00Z"),
            _mr(id="mem_002", content="微服务 Saga 分布式事务", created_at="2026-05-14T09:00:00Z"),
            _mr(id="mem_003", content="微服务 CQRS 跨服务查询", created_at="2026-05-13T09:00:00Z"),
            _mr(id="mem_004", content="微服务数据库拆分挑战", created_at="2026-05-12T09:00:00Z"),
            _mr(id="mem_005", content="微服务 API 网关管理", created_at="2026-05-11T09:00:00Z"),
            _mr(id="mem_006", content="今天天气很好适合跑步", created_at="2026-05-10T09:00:00Z"),
            _mr(id="mem_007", content="Python 是一种流行的编程语言", created_at="2026-05-09T09:00:00Z"),
        ],
    )
    topic, memories = auto_select_topic("open-mem", min_count=2)
    assert topic is not None
    assert len(memories) >= 2


# SYNTH-003
def test_auto_select_topic_insufficient(monkeypatch):
    """Auto mode returns None topic when all clusters are below min_count."""
    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.list_memories",
        lambda self, recent=10: [
            _mr(id="mem_001", content="microservices architecture", created_at="2026-05-15T12:00:00Z"),
            _mr(id="mem_002", content="kubernetes containers", created_at="2026-05-14T09:00:00Z"),
            _mr(id="mem_003", content="python programming", created_at="2026-05-13T09:00:00Z"),
        ],
    )
    topic, memories = auto_select_topic("open-mem", min_count=10)
    assert topic is None
    # Function returns the memories even if insufficient
    assert len(memories) == 3

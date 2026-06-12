from types import SimpleNamespace

import pytest

from dierdanao.knowledge_synthesis.synthesis import (
    Memory,
    compute_similarities,
    detect_duplicates,
    extract_keywords,
    fetch_memories,
    synthesize,
)
from dierdanao.open_mem_client import OpenMemError


def _sr(**kw):
    d = dict(id="x", content="test", score=0.9, metadata={}, created_at="", updated_at="")
    d.update(kw)
    return SimpleNamespace(**d)


def _mr(**kw):
    d = dict(id="x", content="test", metadata={}, created_at="", updated_at="", is_compressed=False)
    d.update(kw)
    return SimpleNamespace(**d)


# ── compute_similarities ────────────────────────────────────────────────


# SYNTH-005
def test_compute_similarities_empty():
    sim = compute_similarities([])
    assert sim.shape == (0, 0)


def test_compute_similarities_identical():
    sim = compute_similarities(["hello world", "hello world"])
    assert sim[0][1] > 0.99


def test_compute_similarities_different():
    sim = compute_similarities(["hello world", "Python programming language"])
    assert sim[0][1] < 0.9


# ── detect_duplicates ───────────────────────────────────────────────────


# SYNTH-005
def test_detect_duplicates_empty():
    assert detect_duplicates([]) == []


def test_detect_duplicates_single():
    mem = Memory(id="a", content="test")
    assert detect_duplicates([mem]) == []


# SYNTH-004
def test_detect_duplicates_identical():
    mem_a = Memory(id="a", content="微服务架构中每个服务有自己独立的数据库")
    mem_b = Memory(id="b", content="微服务架构中每个服务有自己独立的数据库")
    pairs = detect_duplicates([mem_a, mem_b], threshold=0.92)
    assert len(pairs) == 1
    assert pairs[0].similarity >= 0.92


def test_detect_duplicates_below_threshold():
    mem_a = Memory(id="a", content="微服务架构中每个服务有自己独立的数据库")
    mem_b = Memory(id="b", content="今天天气很好适合出去散步")
    pairs = detect_duplicates([mem_a, mem_b], threshold=0.92)
    assert len(pairs) == 0


def test_detect_duplicates_sorts_by_similarity():
    mems = [
        Memory(id="a", content="微服务架构中每个服务有自己独立的数据库"),
        Memory(id="b", content="微服务架构中每个服务有自己独立的数据库"),
        Memory(id="c", content="微服务架构中每个服务有自己独立的数据库"),
    ]
    pairs = detect_duplicates(mems, threshold=0.92)
    assert len(pairs) >= 2
    for i in range(len(pairs) - 1):
        assert pairs[i].similarity >= pairs[i + 1].similarity


# ── extract_keywords ────────────────────────────────────────────────────


def test_extract_keywords_empty():
    assert extract_keywords([]) == []


def test_extract_keywords_returns_terms():
    texts = ["微服务架构数据库设计", "微服务独立数据库", "数据库拆分策略"]
    keywords = extract_keywords(texts, top_n=3)
    assert len(keywords) <= 3


# ── synthesize (with topic mocks) ────────────────────────────────────────


# SYNTH-002
def test_synthesize_with_topic_insufficient(monkeypatch):
    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.search",
        lambda self, query, top_k=30: [],
    )
    result = synthesize(topic="nonexistent", min_count=5, search_k=30)
    assert result.status == "insufficient"


# SYNTH-002
def test_synthesize_without_topic_insufficient(monkeypatch):
    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.list_memories",
        lambda self, recent=10: [],
    )
    result = synthesize(min_count=999)
    assert result.status == "insufficient"
    assert "不足最低合成阈值" in result.message


# ── fetch_memories ──────────────────────────────────────────────────────


# SYNTH-007
def test_fetch_memories_not_found():
    with pytest.raises(RuntimeError, match="open-mem executable not found"):
        fetch_memories("/nonexistent/open-mem-binary")


def test_fetch_memories_failed(monkeypatch):
    def mock_list(self, recent=10):
        raise OpenMemError("open-mem command failed")

    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.list_memories",
        mock_list,
    )
    with pytest.raises(RuntimeError, match="open-mem command failed"):
        fetch_memories("open-mem")


# SYNTH-007
def test_synthesize_with_topic_error(monkeypatch):
    def mock_search(self, query, top_k=30):
        raise OpenMemError("something went wrong")

    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.search",
        mock_search,
    )
    result = synthesize(topic="test", open_mem_path="open-mem")
    assert result.status == "error"


# ── candidate sorting / duplicates / time_span ──────────────────────────


def test_candidate_sorting(monkeypatch):
    def mock_search(self, query, top_k=30):
        return [
            _sr(id="mem_001", content="旧记忆内容", created_at="2026-05-10T09:00:00Z"),
            _sr(id="mem_002", content="新记忆内容", created_at="2026-05-15T12:00:00Z"),
        ]

    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.search",
        mock_search,
    )
    result = synthesize(topic="test", min_count=1)
    assert result.status == "ready"
    assert result.candidates[0].id == "mem_002"
    assert result.candidates[1].id == "mem_001"


# SYNTH-004
def test_duplicate_in_result(monkeypatch):
    def mock_search(self, query, top_k=30):
        return [
            _sr(id="mem_001", content="微服务架构中每个服务有自己独立的数据库", created_at="2026-05-10T09:00:00Z"),
            _sr(id="mem_002", content="微服务架构中每个服务有自己独立的数据库", created_at="2026-05-15T12:00:00Z"),
        ]

    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.search",
        mock_search,
    )
    result = synthesize(topic="微服务", min_count=1)
    assert result.status == "ready"
    assert len(result.duplicates) >= 1


def test_time_span_in_result(monkeypatch):
    def mock_search(self, query, top_k=30):
        return [
            _sr(id="mem_001", content="第一条记忆", created_at="2026-05-10T09:00:00Z"),
            _sr(id="mem_002", content="第二条记忆", created_at="2026-05-15T12:00:00Z"),
        ]

    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.search",
        mock_search,
    )
    result = synthesize(topic="test", min_count=1)
    assert result.status == "ready"
    assert result.time_span is not None
    assert result.time_span["earliest"] == "2026-05-10T09:00:00Z"


# SYNTH-008
def test_fetch_memories_relevance_filter(monkeypatch):
    """fetch_memories with relevance_threshold filters low-score results."""
    def mock_search(self, query, top_k=30):
        return [
            _sr(id="mem_001", content="高度相关", score=0.9),
            _sr(id="mem_002", content="中度相关", score=0.5),
            _sr(id="mem_003", content="不相关", score=0.1),
        ]

    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.search",
        mock_search,
    )
    # Default threshold 0.0 — all pass
    all_results = fetch_memories(topic="test")
    assert len(all_results) == 3

    # Threshold 0.3 — filters the 0.1 result
    filtered = fetch_memories(topic="test", relevance_threshold=0.3)
    assert len(filtered) == 2
    ids = [m.id for m in filtered]
    assert "mem_001" in ids
    assert "mem_002" in ids
    assert "mem_003" not in ids

    # Threshold 0.8 — only 0.9 passes
    strict = fetch_memories(topic="test", relevance_threshold=0.8)
    assert len(strict) == 1
    assert strict[0].id == "mem_001"


# SYNTH-008
def test_cli_relevance_threshold(monkeypatch):
    """synthesize with relevance_threshold filters through fetch_memories."""
    def mock_search(self, query, top_k=30):
        return [
            _sr(id="mem_001", content="相关记忆", score=0.95),
            _sr(id="mem_002", content="不太相关", score=0.2),
        ]

    monkeypatch.setattr(
        "dierdanao.open_mem_client.client.OpenMemClient.search",
        mock_search,
    )
    result = synthesize(topic="test", min_count=1, relevance_threshold=0.5)
    assert result.status == "ready"
    contents = [m.content for m in result.candidates]
    assert "相关记忆" in contents
    assert "不太相关" not in contents

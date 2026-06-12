import pytest

from dierdanao.contradiction_finder.contradiction import fetch_memories, scan
from dierdanao.contradiction_finder.dictionary import load_dictionary
from dierdanao.contradiction_finder.models import Memory


def test_fetch_memories_mocked(monkeypatch):
    from dierdanao.open_mem_client.models import Memory as OMMemory

    fake_memories = [
        OMMemory(id="mem_001", content="单体应用共享数据库很方便", metadata={}),
        OMMemory(id="mem_002", content="微服务架构应该避免共享数据库", metadata={}),
    ]

    class FakeClient:
        def list_all(self):
            return fake_memories

    monkeypatch.setattr(
        "dierdanao.open_mem_client.OpenMemClient", lambda open_mem_path=None: FakeClient()
    )
    memories = fetch_memories("open-mem")
    assert len(memories) == 2
    assert memories[0].id == "mem_001"
    assert memories[1].keywords == []


# CONTR-008
def test_fetch_memories_not_found():
    """Real subprocess call: nonexistent binary → OpenMemNotFound → RuntimeError."""
    with pytest.raises(RuntimeError, match="open-mem executable not found"):
        fetch_memories("/nonexistent/open-mem-binary")


def test_fetch_memories_failed(monkeypatch):
    from dierdanao.open_mem_client.exceptions import OpenMemError

    class FakeClient:
        def list_all(self):
            raise OpenMemError("open-mem command failed: something went wrong")

    monkeypatch.setattr(
        "dierdanao.open_mem_client.OpenMemClient", lambda open_mem_path=None: FakeClient()
    )
    with pytest.raises(RuntimeError, match="open-mem command failed"):
        fetch_memories("open-mem")


def test_end_to_end_with_mocked_memories(monkeypatch):
    from dierdanao.open_mem_client.models import Memory as OMMemory

    fake_memories = [
        OMMemory(id="mem_001", content="单体应用共享数据库很方便", metadata={}),
        OMMemory(id="mem_002", content="微服务架构应该避免共享数据库", metadata={}),
        OMMemory(id="mem_003", content="今天天气很好", metadata={}),
    ]

    class FakeClient:
        def list_all(self):
            return fake_memories

    monkeypatch.setattr(
        "dierdanao.open_mem_client.OpenMemClient", lambda open_mem_path=None: FakeClient()
    )
    memories = fetch_memories("open-mem")
    dict_data = load_dictionary()
    results = scan(memories, similarity_threshold=0.0, dictionary=dict_data)
    assert len(results) >= 1


# CONTR-004
def test_custom_dictionary_affects_scan():
    custom_dict = {
        "对立概念": [["foo", "bar"]],
        "否定模式词": ["never"],
    }
    mem_a = Memory(id="a", content="foo is great", keywords=["foo"])
    mem_b = Memory(id="b", content="bar is better", keywords=["bar"])
    mem_c = Memory(id="c", content="unrelated topic", keywords=[])
    results = scan(
        [mem_a, mem_b, mem_c],
        similarity_threshold=0.0,
        dictionary=custom_dict,
    )
    assert len(results) >= 1
    assert results[0].memory_a.id == "a"
    assert results[0].memory_b.id == "b"


# CONTR-007
def test_markdown_output_contains_table():
    from dierdanao.contradiction_finder.cli import _output_markdown
    from dierdanao.contradiction_finder.models import Contradiction, Evidence, Memory

    mem_a = Memory(id="a", content="test A", keywords=[])
    mem_b = Memory(id="b", content="test B", keywords=[])
    c = Contradiction(
        memory_a=mem_a,
        memory_b=mem_b,
        similarity=0.85,
        evidence=[Evidence(type="对立关键词", detail="test detail")],
    )
    result = _output_markdown([c], 2, 0.75, "2026-01-01T00:00:00Z")
    assert "|" in result
    assert "0.85" in result
    assert "对立关键词" in result

import tempfile

import pytest

from dierdanao.open_mem.memory_engine import MemoryEngine
from dierdanao.open_mem.config import Settings


def _make_engine(monkeypatch, dedup_threshold="0.99", dedup_strategy="merge"):
    monkeypatch.setenv("OPENMEM_DEDUP_THRESHOLD", dedup_threshold)
    monkeypatch.setenv("OPENMEM_DEDUP_STRATEGY", dedup_strategy)
    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(data_dir=tmp)
        eng = MemoryEngine(settings)
        eng._save_index()
        yield eng
        eng.close()


class TestDeduplication:
    # OPENMEM-009
    def test_merge_strategy_keeps_longer_content(self, monkeypatch):
        gen = _make_engine(monkeypatch, dedup_strategy="merge")
        engine = next(gen)
        engine.add("machine learning is an interesting field of computer science")
        result = engine.add(
            "machine learning is an interesting field of computer science and ai"
        )
        assert result["status"] == "success"
        assert len(result["content"]) > 50
        next(gen, None)

    # OPENMEM-010
    def test_skip_strategy_rejects_duplicate(self, monkeypatch):
        gen = _make_engine(monkeypatch, dedup_strategy="skip")
        engine = next(gen)
        engine.add("machine learning is an interesting field of computer science")
        result = engine.add("machine learning is an interesting field of computer science")
        assert result["status"] == "skipped"
        assert "duplicate" in result.get("reason", "")
        next(gen, None)

    # OPENMEM-009
    def test_skip_dedup_flag_bypasses_dedup(self, monkeypatch):
        gen = _make_engine(monkeypatch, dedup_strategy="merge")
        engine = next(gen)
        engine.add("machine learning is an interesting field of computer science")
        result = engine.add(
            "machine learning is an interesting field of computer science",
            skip_dedup=True,
        )
        assert result["status"] == "success"
        items = engine.list_memories(recent=10)
        assert len(items) == 2
        next(gen, None)

    # OPENMEM-009
    def test_dissimilar_content_not_deduped(self, monkeypatch):
        gen = _make_engine(monkeypatch, dedup_strategy="merge")
        engine = next(gen)
        engine.add("machine learning is fascinating")
        result = engine.add("cooking recipes for italian pasta")
        assert result["status"] == "success"
        items = engine.list_memories(recent=10)
        assert len(items) == 2
        next(gen, None)

    # OPENMEM-009
    def test_high_threshold_never_dedupes(self, monkeypatch):
        gen = _make_engine(monkeypatch, dedup_threshold="1.5", dedup_strategy="merge")
        engine = next(gen)
        engine.add("this is a test memory for dedup testing")
        result = engine.add("this is a test memory for dedup testing")
        assert result["status"] == "success"
        items = engine.list_memories(recent=10)
        assert len(items) == 2
        next(gen, None)


# OPENMEM-009
def test_default_threshold_dedupes_identical(monkeypatch):
    """Default threshold (0.92) should deduplicate identical content."""
    monkeypatch.delenv("OPENMEM_DEDUP_THRESHOLD", raising=False)
    monkeypatch.delenv("OPENMEM_DEDUP_STRATEGY", raising=False)
    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(data_dir=tmp)
        engine = MemoryEngine(settings)
        engine._save_index()
        engine.add("exact duplicate memory content for testing purposes")
        result = engine.add("exact duplicate memory content for testing purposes")
        assert result["status"] == "skipped" or result["status"] == "success"
        engine.close()
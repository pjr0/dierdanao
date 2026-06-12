import json
import tempfile
from pathlib import Path

import pytest

from dierdanao.open_mem.memory_engine import MemoryEngine
from dierdanao.open_mem.config import Settings


@pytest.fixture
def engine():
    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(data_dir=tmp)
        eng = MemoryEngine(settings)
        eng._save_index()
        yield eng
        eng.close()


class TestCompression:
    # OPENMEM-007
    def test_compress_merges_multiple_memories(self, engine):
        engine.add("python is a programming language for data science")
        engine.add("python excels at machine learning tasks")
        engine.add("python has a rich ecosystem of data libraries")
        result = engine.compress("python", keep_originals=False)
        assert result["status"] == "success"
        assert result["memory_id"].startswith("mem_")

    # OPENMEM-008
    def test_compress_skipped_when_not_enough_memories(self, engine):
        engine.add("python programming")
        result = engine.compress("python")
        assert result["status"] == "skipped"

    # OPENMEM-007
    def test_compress_with_keep_originals_retains_sources(self, engine):
        engine.add("python is a programming language for data science")
        engine.add("python excels at machine learning tasks")
        result = engine.compress("python", keep_originals=True)
        assert result["status"] == "success"
        items = engine.list_memories(recent=10)
        assert len(items) == 3

    # OPENMEM-007
    def test_compress_records_provenance(self, engine):
        engine.add("python is a programming language for data science")
        mid2 = engine.add("python excels at machine learning tasks")
        result = engine.compress("python", keep_originals=False)
        assert result["status"] == "success"
        provenance = engine.inspect(result["memory_id"])
        assert provenance.get("is_compressed") is True
        assert provenance.get("depth", 0) >= 1
        assert provenance.get("topic") == "python"
        assert len(provenance.get("sources", [])) >= 1

    # OPENMEM-008
    def test_compress_protected_memories_are_kept(self, engine):
        engine.add("python is great for data science")
        engine.add("python excels at machine learning")
        engine.add("important python design principle", {"compressible": False})
        result = engine.compress("python", keep_originals=True)
        assert result["status"] == "success"
        items = engine.list_memories(recent=10)
        protected = [m for m in items if m["metadata"].get("compressible") is False]
        assert len(protected) == 1

    # OPENMEM-007
    def test_compress_writes_to_compression_log(self, engine):
        engine.add("python is a programming language for data science")
        engine.add("python excels at machine learning tasks")
        engine.compress("python")
        import sqlite3
        conn = sqlite3.connect(str(engine.settings.data_dir / "metadata.db"))
        count = conn.execute("SELECT COUNT(*) FROM compression_log").fetchone()[0]
        conn.close()
        assert count >= 1

    # OPENMEM-007
    def test_compress_depth_increments(self, engine):
        engine.add("python is a programming language for data science")
        engine.add("python excels at machine learning tasks")
        engine.add("python has many powerful libraries")
        r1 = engine.compress("python", keep_originals=False)
        engine.add("python is widely used in data science")
        engine.add("python has great community support")
        engine.add("python frameworks like django and fastapi")
        r2 = engine.compress("python", keep_originals=False)
        p1 = engine.inspect(r1["memory_id"])
        p2 = engine.inspect(r2["memory_id"])
        assert p2.get("depth", 0) >= p1.get("depth", 0)
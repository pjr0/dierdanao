"""Persistence tests: FAISS index save/load and reindex from SQLite."""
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


@pytest.fixture
def populated_engine():
    """Engine with 3 memories, then closed (index saved to disk)."""
    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(data_dir=tmp)
        eng = MemoryEngine(settings)
        eng.add("memory one about microservices")
        eng.add("memory two about kubernetes")
        eng.add("memory three about databases")
        eng.close()
        yield tmp


class TestPersistence:
    # OPENMEM-015
    def test_save_and_load_index(self, engine):
        """Verify index survives engine close + reopen."""
        engine.add("persistent memory")
        mid = engine.add("another memory")["memory_id"]
        data_dir = engine.settings.data_dir
        engine.close()

        # Reopen with same data directory
        settings2 = Settings(data_dir=data_dir)
        eng2 = MemoryEngine(settings2)
        results = eng2.search("another memory", top_k=5)
        ids = [r["id"] for r in results]
        assert mid in ids
        eng2.close()

    # OPENMEM-013
    def test_reindex_from_sqlite(self, populated_engine):
        """reindex() rebuilds FAISS index from SQLite after index loss."""
        data_dir = Path(populated_engine)
        # Delete the FAISS index file to simulate corruption
        faiss_path = data_dir / "faiss.index"
        assert faiss_path.exists()
        faiss_path.unlink()
        assert not faiss_path.exists()

        # Reopen engine (will create empty index) and reindex
        settings = Settings(data_dir=str(data_dir))
        eng = MemoryEngine(settings)
        result = eng.reindex()

        assert result["status"] == "success"
        assert result["reindexed_count"] == 3
        assert result["dimension"] > 0

        # Verify search works after reindex
        results = eng.search("kubernetes", top_k=5)
        assert len(results) >= 1
        contents = [r["content"] for r in results]
        assert any("kubernetes" in c for c in contents)
        eng.close()

    # OPENMEM-013
    def test_reindex_empty_database(self, engine):
        """reindex() handles empty SQLite gracefully."""
        result = engine.reindex()
        assert result["status"] == "success"
        assert result["reindexed_count"] == 0

    # OPENMEM-014
    def test_reindex_remaps_faiss_ids(self, populated_engine):
        """reindex() produces continuous faiss_id sequence (0, 1, 2...)."""
        import sqlite3
        data_dir = Path(populated_engine)
        faiss_path = data_dir / "faiss.index"
        faiss_path.unlink()

        # Manually create a gap in faiss_id via SQLite
        conn = sqlite3.connect(str(data_dir / "metadata.db"))
        conn.execute("UPDATE memories SET faiss_id = faiss_id * 10")
        conn.commit()
        conn.close()

        settings = Settings(data_dir=str(data_dir))
        eng = MemoryEngine(settings)
        result = eng.reindex()
        assert result["status"] == "success"
        assert result["reindexed_count"] == 3

        # Verify all memories searchable after reindex
        results = eng.search("memory", top_k=10)
        assert len(results) == 3
        eng.close()

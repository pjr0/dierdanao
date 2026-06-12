import pytest
import json
import tempfile
import multiprocessing
from pathlib import Path
from dierdanao.open_mem.memory_engine import MemoryEngine, LockError
from dierdanao.open_mem.config import Settings


@pytest.fixture
def engine():
    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(data_dir=tmp)
        eng = MemoryEngine(settings)
        eng._save_index()
        yield eng
        eng.close()


class TestCrud:
    # OPENMEM-001
    def test_add(self, engine):
        result = engine.add("hello world", {"source": "test"})
        assert result["status"] == "success"
        assert result["memory_id"].startswith("mem_")
        assert result["content"] == "hello world"

    # OPENMEM-002
    def test_search(self, engine):
        engine.add("machine learning is fun")
        engine.add("deep learning with neural networks")
        results = engine.search("neural networks", top_k=2)
        assert len(results) >= 1
        assert results[0]["score"] > 0

    # OPENMEM-002
    def test_search_empty(self, engine):
        results = engine.search("nothing", top_k=5)
        assert results == []

    # OPENMEM-003
    def test_delete(self, engine):
        result = engine.add("to be deleted")
        mid = result["memory_id"]
        del_result = engine.delete(mid)
        assert del_result["status"] == "success"

    # OPENMEM-003
    def test_delete_not_found(self, engine):
        result = engine.delete("mem_nonexistent")
        assert result["status"] == "not_found"

    # OPENMEM-004
    def test_update(self, engine):
        result = engine.add("original content")
        mid = result["memory_id"]
        update_result = engine.update(mid, "updated content")
        assert update_result["status"] == "success"
        assert update_result["content"] == "updated content"

    # OPENMEM-005
    def test_list(self, engine):
        engine.add("first memory")
        engine.add("second memory", skip_dedup=True)
        items = engine.list_memories(recent=10)
        assert len(items) == 2

    # OPENMEM-006
    def test_stats(self, engine):
        engine.add("test memory")
        s = engine.stats()
        assert s["total_memories"] == 1
        assert s["vector_dimension"] > 0

    def test_compress(self, engine):
        engine.add("python is a programming language")
        engine.add("python has many libraries")
        result = engine.compress("python", keep_originals=False)
        assert result["status"] == "success"
        assert result["memory_id"].startswith("mem_")


class TestPersistence:
    # OPENMEM-015
    def test_reload_index(self, engine):
        engine.add("persistent memory")
        engine._save_index()
        engine.close()
        eng2 = MemoryEngine(engine.settings)
        results = eng2.search("persistent memory", top_k=1)
        assert len(results) == 1
        assert results[0]["content"] == "persistent memory"
        eng2.close()

    # OPENMEM-015
    def test_sqlite_readable(self, engine):
        engine.add("sqlite test")
        import sqlite3
        conn = sqlite3.connect(str(engine.settings.data_dir / "metadata.db"))
        row = conn.execute("SELECT content FROM memories").fetchone()
        assert row[0] == "sqlite test"
        conn.close()


class TestConcurrency:
    # OPENMEM-016
    def test_lock_prevents_concurrent_access(self):
        """Two processes cannot hold the write lock simultaneously."""
        with tempfile.TemporaryDirectory() as tmp:
            settings = Settings(data_dir=tmp)
            eng1 = MemoryEngine(settings)
            eng1._save_index()

            queue = multiprocessing.Queue()

            def try_add(data_dir, q):
                try:
                    s = Settings(data_dir=data_dir)
                    eng2 = MemoryEngine(s)
                    eng2.close()
                    q.put("ok")
                except LockError:
                    q.put("locked")
                except Exception as e:
                    q.put(f"err:{e}")

            p = multiprocessing.Process(target=try_add, args=(tmp, queue))
            p.start()
            p.join(timeout=10)
            eng1.close()

            result = queue.get(timeout=5)
            assert result == "locked", f"Expected locked, got {result}"

    # OPENMEM-016
    def test_lock_released_after_close(self):
        """After close(), a new process can acquire the lock."""
        with tempfile.TemporaryDirectory() as tmp:
            settings = Settings(data_dir=tmp)
            eng1 = MemoryEngine(settings)
            eng1._save_index()
            eng1.close()

            queue = multiprocessing.Queue()

            def try_add(data_dir, q):
                try:
                    s = Settings(data_dir=data_dir)
                    eng2 = MemoryEngine(s)
                    eng2._save_index()
                    eng2.add("released test")
                    eng2.close()
                    q.put("ok")
                except LockError:
                    q.put("locked")
                except Exception as e:
                    q.put(f"err:{e}")

            p = multiprocessing.Process(target=try_add, args=(tmp, queue))
            p.start()
            p.join(timeout=10)

            result = queue.get(timeout=5)
            assert result == "ok", f"Expected ok, got {result}"

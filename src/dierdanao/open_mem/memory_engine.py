import json
import uuid
import math
import time
import random
import datetime
import logging
import sqlite3
import fcntl
import numpy as np
import faiss
from pathlib import Path
from dierdanao.open_mem.config import Settings, setup_logging
from dierdanao.open_mem.embedding import embed_text, get_embedding_dim


class LockError(RuntimeError):
    """Raised when all retry attempts to acquire the write lock have been exhausted."""
    def __init__(self, message: str = "写入冲突，重试后仍无法获取锁"):
        super().__init__(message)


LOCK_FILENAME = ".write_lock"


class MemoryEngine:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.settings.ensure_dirs()
        setup_logging(self.settings.verbose, self.settings.data_dir / "logs")
        self.logger = logging.getLogger("open_mem.engine")
        self.index_path: Path = self.settings.data_dir / "faiss.index"
        self.db_path: Path = self.settings.data_dir / "metadata.db"
        self._lock_fd: int | None = None
        self._lock_path: Path = self.settings.data_dir / LOCK_FILENAME
        self._acquire_lock()
        self.dim: int = self._init_dim()
        self.index: faiss.IndexIDMap = self._init_index()
        self.conn: sqlite3.Connection = self._init_db()
        self.logger.info("Engine initialized | data_dir=%s | dim=%d", self.settings.data_dir, self.dim)

    def _acquire_lock(self, max_retries: int = 5, base_delay: float = 0.1, max_delay: float = 5.0):
        """Acquire an exclusive file lock on the data directory.

        Only one process may hold this lock at a time (LOCK_NB = non-blocking).
        Retries with exponential backoff + jitter if another process holds the lock.
        The lock is released when close() is called.
        """
        last_error: OSError | None = None
        for attempt in range(max_retries):
            try:
                self._lock_fd = open(self._lock_path, "w")
                fcntl.flock(self._lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                if attempt > 0:
                    self.logger.info("Lock acquired on retry %d", attempt + 1)
                return
            except (IOError, OSError) as e:
                last_error = e
                if self._lock_fd is not None:
                    self._lock_fd.close()
                    self._lock_fd = None
                if attempt < max_retries - 1:
                    delay = min(base_delay * (2 ** attempt), max_delay)
                    jitter = random.uniform(0, delay * 0.1)
                    self.logger.warning(
                        "Lock held by another process (attempt %d/%d), retrying in %.2fs",
                        attempt + 1, max_retries, delay + jitter,
                    )
                    time.sleep(delay + jitter)
        raise LockError() from last_error

    def _release_lock(self):
        if self._lock_fd is not None:
            try:
                fcntl.flock(self._lock_fd, fcntl.LOCK_UN)
            except (IOError, OSError):
                pass
            self._lock_fd.close()
            self._lock_fd = None

    def _init_dim(self) -> int:
        try:
            idx = faiss.read_index(str(self.index_path))
            return idx.d
        except (RuntimeError, FileNotFoundError):
            return get_embedding_dim(self.settings)

    def _init_index(self) -> faiss.IndexIDMap:
        try:
            idx = faiss.read_index(str(self.index_path))
            if isinstance(idx, faiss.IndexIDMap):
                return idx
            faiss_id_map = faiss.IndexIDMap(idx)
            return faiss_id_map
        except (RuntimeError, FileNotFoundError):
            base = faiss.IndexFlatIP(self.dim)
            return faiss.IndexIDMap(base)

    def _init_db(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id          TEXT PRIMARY KEY,
                content     TEXT NOT NULL,
                metadata    TEXT DEFAULT '{}',
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                faiss_id    INTEGER NOT NULL,
                is_compressed BOOLEAN DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS compression_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                topic       TEXT,
                source_ids  TEXT,
                result_id   TEXT,
                depth       INTEGER DEFAULT 1,
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        return conn

    def _next_faiss_id(self) -> int:
        if self.index.ntotal == 0:
            return 0
        ids = faiss.vector_to_array(self.index.id_map)
        return int(max(ids)) + 1

    def add(self, content: str, metadata: dict | None = None,
            skip_dedup: bool = False) -> dict:
        if not skip_dedup:
            dup = self._deduplicate(content)
            if dup:
                return dup

        vec = embed_text(content, self.settings)
        memory_id = f"mem_{uuid.uuid4().hex}"
        faiss_id = self._next_faiss_id()

        self.index.add_with_ids(vec.reshape(1, -1), np.array([faiss_id]))
        is_compressed = bool(metadata and "compressed_from" in metadata)
        self.conn.execute(
            "INSERT INTO memories (id, content, metadata, faiss_id, is_compressed) VALUES (?, ?, ?, ?, ?)",
            (memory_id, content, json.dumps(metadata or {}), faiss_id, int(is_compressed)),
        )
        self.conn.commit()
        self._save_index()

        self.logger.info("Added memory %s | preview=%s", memory_id, content[:60])

        return {
            "status": "success",
            "memory_id": memory_id,
            "content": content,
            "metadata": metadata or {},
        }

    def _deduplicate(self, content: str) -> dict | None:
        results = self.search(content, top_k=3)
        if not results:
            return None
        top = results[0]
        if top["score"] >= self.settings.dedup_threshold:
            strategy = self.settings.dedup_strategy
            if strategy == "skip":
                return {
                    "status": "skipped",
                    "memory_id": top["id"],
                    "content": top["content"],
                    "metadata": top["metadata"],
                    "reason": "duplicate",
                }
            elif strategy == "merge":
                merged = self._merge_by_length(content, top["content"])
                self.delete(top["id"])
                return self.add(merged, skip_dedup=True)
        return None

    def _merge_by_length(self, new_content: str, old_content: str) -> str:
        """Merge by keeping the longer version (preserves more information)."""
        return new_content if len(new_content) >= len(old_content) else old_content

    def search(self, query_text: str, top_k: int = 5) -> list[dict]:
        if self.index.ntotal == 0:
            return []
        q = embed_text(query_text, self.settings).reshape(1, -1)
        scores, indices = self.index.search(q, top_k)
        results = []
        now = datetime.datetime.now()
        self.logger.info("Searched '%s' | top_k=%d", query_text[:80], top_k)
        for score, faiss_id in zip(scores[0], indices[0]):
            if faiss_id == -1:
                continue
            row = self.conn.execute(
                "SELECT id, content, metadata, created_at, updated_at, is_compressed "
                "FROM memories WHERE faiss_id = ?",
                (int(faiss_id),),
            ).fetchone()
            if not row:
                continue
            final_score = float(score)
            if self.settings.enable_time_decay:
                age = (now - datetime.datetime.fromisoformat(row[4])).days
                final_score *= (1 + self.settings.decay_alpha * math.exp(-self.settings.decay_beta * age))
            results.append({
                "id": row[0],
                "content": row[1],
                "metadata": json.loads(row[2]),
                "created_at": row[3],
                "updated_at": row[4],
                "is_compressed": bool(row[5]),
                "score": round(final_score, 4),
            })
        return results

    def delete(self, memory_id: str) -> dict:
        row = self.conn.execute(
            "SELECT faiss_id FROM memories WHERE id = ?", (memory_id,)
        ).fetchone()
        if not row:
            return {"status": "not_found"}
        faiss_id = row[0]
        id_map = faiss.vector_to_array(self.index.id_map)
        remove_idxs = [i for i, v in enumerate(id_map) if v == faiss_id]
        if remove_idxs:
            self.index.remove_ids(np.array([faiss_id]))
        self.conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        self.conn.commit()
        self._save_index()
        self.logger.info("Deleted memory %s", memory_id)
        return {"status": "success", "memory_id": memory_id}

    def update(self, memory_id: str, content: str) -> dict:
        self.delete(memory_id)
        result = self.add(content, skip_dedup=True)
        self.logger.info("Updated memory %s", memory_id)
        return result

    def list_memories(self, recent: int = 10) -> list[dict]:
        rows = self.conn.execute(
            "SELECT id, content, metadata, created_at, updated_at, is_compressed "
            "FROM memories ORDER BY created_at DESC LIMIT ?",
            (recent,),
        ).fetchall()
        return [
            {
                "id": r[0],
                "content": r[1],
                "metadata": json.loads(r[2]),
                "created_at": r[3],
                "updated_at": r[4],
                "is_compressed": bool(r[5]),
            }
            for r in rows
        ]

    def inspect(self, memory_id: str) -> dict:
        """Trace the compression lineage of a memory."""
        row = self.conn.execute(
            "SELECT id, content, metadata, created_at, is_compressed FROM memories WHERE id = ?",
            (memory_id,),
        ).fetchone()
        if not row:
            return {"status": "not_found", "memory_id": memory_id}

        meta = json.loads(row[2]) if row[2] else {}
        result: dict = {
            "id": row[0],
            "content": row[1][:200],
            "created_at": row[3],
            "is_compressed": bool(row[4]),
            "metadata": meta,
        }

        compressed_from = meta.get("compressed_from")
        if compressed_from:
            source_ids = json.loads(compressed_from)
            sources = []
            for sid in source_ids:
                srow = self.conn.execute(
                    "SELECT id, content, created_at, is_compressed FROM memories WHERE id = ?",
                    (sid,),
                ).fetchone()
                if srow:
                    source_entry = {
                        "id": srow[0],
                        "content": srow[1][:200],
                        "created_at": srow[2],
                        "is_compressed": bool(srow[3]),
                    }
                    if srow[3]:
                        source_entry["sources"] = self.inspect(srow[0]).get("sources", [])
                    sources.append(source_entry)
                else:
                    sources.append({"id": sid, "content": "(deleted)", "created_at": ""})
            result["sources"] = sources
            result["depth"] = meta.get("compression_depth", 1)
            result["topic"] = meta.get("compressed_topic", "")

        return result

    def stats(self) -> dict:
        total = self.conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
        compressed = self.conn.execute(
            "SELECT COUNT(*) FROM memories WHERE is_compressed = 1"
        ).fetchone()[0]
        return {
            "total_memories": total,
            "compressed_memories": compressed,
            "vector_dimension": self.dim,
            "faiss_ntotal": self.index.ntotal,
        }

    def reindex(self) -> dict:
        """Rebuild the FAISS index from scratch using all memories in SQLite.

        Useful after a crash or Add 500 error that left FAISS and SQLite
        out of sync.  Reads all memories from SQLite, regenerates embeddings,
        and rewrites the FAISS index while preserving (repairing) faiss_id
        continuity.
        """
        rows = self.conn.execute(
            "SELECT id, content, faiss_id FROM memories ORDER BY faiss_id"
        ).fetchall()

        if not rows:
            self.logger.info("Reindex: no memories to index — resetting FAISS")
            dim = get_embedding_dim(self.settings)
            base = faiss.IndexFlatIP(dim)
            self.index = faiss.IndexIDMap(base)
            self._save_index()
            return {"status": "success", "reindexed_count": 0, "dimension": dim}

        dim = get_embedding_dim(self.settings)
        base = faiss.IndexFlatIP(dim)
        new_index = faiss.IndexIDMap(base)

        # Remap faiss_id to be contiguous so there are no gaps
        repaired = []
        for new_faiss_id, (mem_id, content, old_faiss_id) in enumerate(rows):
            vec = embed_text(content, self.settings)
            new_index.add_with_ids(vec.reshape(1, -1), np.array([new_faiss_id]))
            repaired.append((new_faiss_id, mem_id))

        self.index = new_index
        for new_faiss_id, mem_id in repaired:
            self.conn.execute(
                "UPDATE memories SET faiss_id = ? WHERE id = ?",
                (new_faiss_id, mem_id),
            )
        self.conn.commit()
        self._save_index()

        self.logger.info("Reindexed %d memories | dim=%d", len(rows), dim)
        return {
            "status": "success",
            "reindexed_count": len(rows),
            "dimension": dim,
        }

    def compress(self, topic: str, keep_originals: bool = False) -> dict:
        results = self.search(topic, top_k=self.settings.compression_threshold)
        if len(results) < 2:
            return {"status": "skipped", "reason": "not enough memories to compress"}

        # ── P0/P2: Layer filtering ──
        protected = [r for r in results if not r["metadata"].get("compressible", True)]
        compressible = [r for r in results if r["metadata"].get("compressible", True)]
        non_compressed = [r for r in compressible if not r["is_compressed"]]

        if len(non_compressed) < 2:
            return {"status": "skipped", "reason": "not enough compressible raw memories to compress"}

        # ── P3: Pick best representative using vector similarity ──
        summary = self._extract_best_representative(non_compressed)

        # ── P1: Provenance depth ──
        prev = self.conn.execute(
            "SELECT MAX(depth) FROM compression_log WHERE topic = ?", (topic,)
        ).fetchone()[0]
        depth = (prev or 0) + 1

        result = self.add(summary, metadata={
            "compressed_from": json.dumps([r["id"] for r in non_compressed]),
            "compressed_topic": topic,
            "compression_depth": depth,
            "original_count": len(non_compressed),
        }, skip_dedup=True)

        if not keep_originals:
            for r in non_compressed:
                self.delete(r["id"])

        source_ids = json.dumps([r["id"] for r in non_compressed])
        self.conn.execute(
            "INSERT INTO compression_log (topic, source_ids, result_id, depth) VALUES (?, ?, ?, ?)",
            (topic, source_ids, result["memory_id"], depth),
        )
        self.conn.commit()
        self.logger.info(
            "Compressed '%s' | %d memories → %s | depth=%d",
            topic, len(non_compressed), result["memory_id"], depth,
        )
        return {"status": "success", "memory_id": result["memory_id"], "summary": summary}

    def _extract_best_representative(self, memories: list[dict]) -> str:
        """Pick the memory whose embedding is closest to the topic query vector.
        The search() call already returns memories sorted by inner-product similarity;
        we select the one with the highest score among the filtered set.
        """
        best = max(memories, key=lambda r: r["score"])
        return best["content"]

    def _save_index(self):
        faiss.write_index(self.index, str(self.index_path))

    def close(self):
        self._save_index()
        self.conn.close()
        self._release_lock()
        self.logger.debug("Engine closed | index=%s", self.index_path)

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import KMeans
from dierdanao.open_mem_client import OpenMemClient, OpenMemError, OpenMemNotFound, OpenMemTimeout


@dataclass
class Memory:
    id: str
    content: str
    created_at: str = ""
    metadata: dict = field(default_factory=dict)


@dataclass
class DuplicatePair:
    memory_a: Memory
    memory_b: Memory
    similarity: float


@dataclass
class SynthesisResult:
    topic: str
    candidates: list[Memory]
    duplicates: list[DuplicatePair]
    status: str
    scan_time: str = ""
    message: str = ""
    time_span: Optional[dict] = None
    compression_candidates: Optional[dict] = None


def fetch_memories(
    open_mem_path: str = "open-mem",
    topic: Optional[str] = None,
    search_k: int = 30,
    relevance_threshold: float = 0.0,
) -> list[Memory]:
    try:
        client = OpenMemClient(open_mem_path=open_mem_path)
        if topic:
            results = client.search(query=topic, top_k=search_k)
            if relevance_threshold > 0:
                results = [r for r in results if r.score >= relevance_threshold]
        else:
            results = client.list_memories(recent=99999)
    except OpenMemNotFound:
        raise RuntimeError(
            f"open-mem executable not found at '{open_mem_path}'. "
            "Ensure open-mem is installed and accessible."
        )
    except (OpenMemError, OpenMemTimeout) as e:
        raise RuntimeError(f"open-mem command failed: {e}")

    return [
        Memory(
            id=item.id,
            content=item.content,
            created_at=item.created_at or "",
            metadata=item.metadata or {},
        )
        for item in results
    ]


def compute_similarities(texts: list[str]) -> np.ndarray:
    if not texts:
        return np.zeros((0, 0))
    vectorizer = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(2, 4),
        max_features=5000,
    )
    tfidf = vectorizer.fit_transform(texts)
    return cosine_similarity(tfidf)


def detect_duplicates(
    memories: list[Memory],
    threshold: float = 0.92,
) -> list[DuplicatePair]:
    if len(memories) < 2:
        return []

    texts = [m.content for m in memories]
    sim_matrix = compute_similarities(texts)

    pairs = []
    for i in range(len(memories)):
        for j in range(i + 1, len(memories)):
            sim = float(sim_matrix[i][j])
            if sim >= threshold:
                pairs.append(
                    DuplicatePair(
                        memory_a=memories[i],
                        memory_b=memories[j],
                        similarity=round(sim, 2),
                    )
                )

    pairs.sort(key=lambda p: p.similarity, reverse=True)
    return pairs


def extract_keywords(texts: list[str], top_n: int = 5) -> list[str]:
    if not texts:
        return []
    vectorizer = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(2, 4),
        max_features=5000,
        stop_words=None,
    )
    tfidf = vectorizer.fit_transform(texts)
    feature_names = vectorizer.get_feature_names_out()
    summed = np.array(tfidf.sum(axis=0)).flatten()
    top_indices = summed.argsort()[-top_n:][::-1]
    return [feature_names[i] for i in top_indices if summed[i] > 0]


def auto_select_topic(
    open_mem_path: str = "open-mem",
    min_count: int = 5,
) -> tuple[Optional[str], list[Memory]]:
    all_memories = fetch_memories(open_mem_path)
    if len(all_memories) < min_count:
        return None, all_memories

    texts = [m.content for m in all_memories]
    if not texts:
        return None, []

    vectorizer = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(2, 4),
        max_features=5000,
    )
    tfidf = vectorizer.fit_transform(texts)

    n_clusters = min(5, len(all_memories))
    if n_clusters < 2:
        keywords = extract_keywords(texts, top_n=3)
        topic = " ".join(keywords) if keywords else "general"
        return topic, all_memories

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init="auto")
    labels = kmeans.fit_predict(tfidf)

    cluster_sizes = {}
    cluster_indices = {}
    for idx, label in enumerate(labels):
        cluster_sizes[label] = cluster_sizes.get(label, 0) + 1
        cluster_indices.setdefault(label, []).append(idx)

    largest_label = max(cluster_sizes, key=cluster_sizes.get)
    largest_indices = cluster_indices[largest_label]
    cluster_memories = [all_memories[i] for i in largest_indices]

    cluster_texts = [all_memories[i].content for i in largest_indices]
    keywords = extract_keywords(cluster_texts, top_n=3)
    topic = " ".join(keywords) if keywords else f"cluster_{largest_label}"

    return topic, cluster_memories


def synthesize(
    open_mem_path: str = "open-mem",
    topic: Optional[str] = None,
    min_count: int = 5,
    search_k: int = 30,
    relevance_threshold: float = 0.0,
) -> SynthesisResult:
    scan_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    try:
        if topic:
            memories = fetch_memories(
                open_mem_path, topic=topic, search_k=search_k,
                relevance_threshold=relevance_threshold,
            )
            resolved_topic = topic
        else:
            resolved_topic, memories = auto_select_topic(open_mem_path, min_count)
            if resolved_topic is None:
                return SynthesisResult(
                    topic="",
                    candidates=[],
                    duplicates=[],
                    status="insufficient",
                    scan_time=scan_time,
                    message=f"记忆库中共 {len(memories)} 条记忆，不足最低合成阈值 {min_count} 条。建议继续积累。",
                )
    except RuntimeError as e:
        return SynthesisResult(
            topic=topic or "",
            candidates=[],
            duplicates=[],
            status="error",
            scan_time=scan_time,
            message=str(e),
        )

    if len(memories) < min_count:
        return SynthesisResult(
            topic=resolved_topic,
            candidates=memories,
            duplicates=[],
            status="insufficient",
            scan_time=scan_time,
            message=f"该主题仅 {len(memories)} 条记忆，不足最低合成阈值 {min_count} 条。建议继续积累。",
        )

    memories.sort(
        key=lambda m: m.created_at if m.created_at else "",
        reverse=True,
    )

    duplicates = detect_duplicates(memories)

    time_span = None
    timestamps = [m.created_at for m in memories if m.created_at]
    if timestamps:
        time_span = {
            "earliest": min(timestamps),
            "latest": max(timestamps),
        }

    compressible_count = sum(
        1 for m in memories if m.metadata.get("compressible", True)
    )
    protected_count = len(memories) - compressible_count

    return SynthesisResult(
        topic=resolved_topic,
        candidates=memories,
        duplicates=duplicates,
        status="ready",
        scan_time=scan_time,
        time_span=time_span,
        compression_candidates={
            "total_count": len(memories),
            "compressible_count": compressible_count,
            "protected_count": protected_count,
            "recommendation": (
                f"{compressible_count} 条可压缩记忆"
                if compressible_count >= 2
                else "可压缩记忆不足 2 条"
            ),
        },
    )

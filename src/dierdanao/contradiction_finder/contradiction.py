from pathlib import Path
from typing import Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .dictionary import load_dictionary
from .models import Contradiction, Evidence, Memory


def fetch_memories(open_mem_path: str = "open-mem") -> list[Memory]:
    from dierdanao.open_mem_client import OpenMemClient

    client = OpenMemClient(open_mem_path=open_mem_path)
    raw_memories = client.list_all()
    memories = []
    for item in raw_memories:
        metadata = item.metadata or {}
        memories.append(
            Memory(
                id=item.id,
                content=item.content,
                keywords=[],
                stance=metadata.get("stance"),
                viewpoint=metadata.get("viewpoint"),
            )
        )
    return memories


def compute_similarities(
    texts: list[str],
) -> np.ndarray:
    if not texts:
        return np.zeros((0, 0))
    vectorizer = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(2, 4),
        max_features=5000,
    )
    tfidf = vectorizer.fit_transform(texts)
    return cosine_similarity(tfidf)


def extract_keywords(text: str) -> list[str]:
    import re
    # Detect CJK characters — use character ngrams for proper tokenization
    if re.search(r'[一-鿿㐀-䶿]', text):
        tokens = []
        for n in (2, 3, 4):
            tokens.extend(text[i:i+n] for i in range(len(text) - n + 1))
        return list(set(tokens))
    tokens = re.findall(r"[\w]+", text)
    return [t for t in tokens if len(t) > 1]


def detect_opposition_keywords(
    mem_a: Memory, mem_b: Memory, dictionary: dict
) -> Optional[Evidence]:
    concepts = dictionary.get("对立概念", [])
    kw_a = set(k.lower() for k in mem_a.keywords)
    kw_b = set(k.lower() for k in mem_b.keywords)
    all_kw_a = kw_a | set(k.lower() for k in extract_keywords(mem_a.content))
    all_kw_b = kw_b | set(k.lower() for k in extract_keywords(mem_b.content))

    for pair in concepts:
        if len(pair) != 2:
            continue
        c1, c2 = pair[0].lower(), pair[1].lower()
        has_c1_a = c1 in all_kw_a
        has_c2_a = c2 in all_kw_a
        has_c1_b = c1 in all_kw_b
        has_c2_b = c2 in all_kw_b
        if (has_c1_a and has_c2_b) or (has_c2_a and has_c1_b):
            return Evidence(
                type="对立关键词",
                detail=f"关键概念 '{pair[0]}' vs '{pair[1]}' 分别在两条记忆中出现",
            )

    return None


def detect_negation(
    mem_a: Memory, mem_b: Memory, dictionary: dict
) -> Optional[Evidence]:
    negations = dictionary.get("否定模式词", [])
    content_a = mem_a.content.lower()
    content_b = mem_b.content.lower()

    a_has_neg = any(n in content_a for n in negations)
    b_has_neg = any(n in content_b for n in negations)

    if a_has_neg and not b_has_neg:
        found = [n for n in negations if n in content_a]
        return Evidence(
            type="否定词",
            detail=f"记忆 A 包含否定词 ({', '.join(found)})，记忆 B 为肯定表述",
        )
    if b_has_neg and not a_has_neg:
        found = [n for n in negations if n in content_b]
        return Evidence(
            type="否定词",
            detail=f"记忆 B 包含否定词 ({', '.join(found)})，记忆 A 为肯定表述",
        )

    return None


def detect_metadata_conflict(mem_a: Memory, mem_b: Memory) -> Optional[Evidence]:
    for field in ("stance", "viewpoint"):
        va = getattr(mem_a, field, None)
        vb = getattr(mem_b, field, None)
        if va and vb and va.lower() != vb.lower():
            return Evidence(
                type="元数据冲突",
                detail=f"元数据 {field} 字段相反: '{va}' vs '{vb}'",
            )
    return None


def _has_cjk(text: str) -> bool:
    import re
    return bool(re.search(r'[一-鿿㐀-䶿]', text))


def scan(
    memories: list[Memory],
    similarity_threshold: float = 0.75,
    max_pairs: int = 20,
    dictionary: Optional[dict] = None,
) -> list[Contradiction]:
    if dictionary is None:
        dictionary = load_dictionary()

    if len(memories) < 2:
        return []

    # Auto-lower threshold for CJK-dominated content where TF-IDF similarity is lower
    if similarity_threshold == 0.75 and memories:
        cjk_count = sum(1 for m in memories if _has_cjk(m.content))
        if cjk_count > len(memories) * 0.5:
            similarity_threshold = 0.10

    texts = [m.content for m in memories]
    sim_matrix = compute_similarities(texts)

    candidates = []
    for i in range(len(memories)):
        for j in range(i + 1, len(memories)):
            sim = float(sim_matrix[i][j])
            if sim >= similarity_threshold:
                evidence = []
                kw_ev = detect_opposition_keywords(memories[i], memories[j], dictionary)
                if kw_ev:
                    evidence.append(kw_ev)
                neg_ev = detect_negation(memories[i], memories[j], dictionary)
                if neg_ev:
                    evidence.append(neg_ev)
                md_ev = detect_metadata_conflict(memories[i], memories[j])
                if md_ev:
                    evidence.append(md_ev)

                if evidence:
                    candidates.append(
                        Contradiction(
                            memory_a=memories[i],
                            memory_b=memories[j],
                            similarity=sim,
                            evidence=evidence,
                        )
                    )

    candidates.sort(key=lambda c: c.similarity, reverse=True)
    return candidates[:max_pairs]

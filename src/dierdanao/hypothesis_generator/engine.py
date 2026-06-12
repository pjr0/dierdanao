import itertools
import random
import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .rules import (
    rule_analogy_transfer,
    rule_causal_inversion,
    rule_trend_extrapolation,
    rule_opposite_completion,
    rule_gap_backward,
    rule_combinatorial_innovation,
)


def build_similarity_matrix(texts: list[str]) -> np.ndarray:
    if len(texts) < 2:
        return np.eye(len(texts))
    vectorizer = TfidfVectorizer(max_features=1000, analyzer="char", ngram_range=(2, 4))
    matrix = vectorizer.fit_transform(texts)
    return cosine_similarity(matrix)


def build_vectorizer(texts: list[str]) -> TfidfVectorizer:
    vectorizer = TfidfVectorizer(max_features=1000, analyzer="char", ngram_range=(2, 4))
    if texts:
        vectorizer.fit(texts)
    return vectorizer


def compute_novelty(statement: str, texts: list[str], vectorizer: TfidfVectorizer) -> float:
    if not texts:
        return 1.0
    try:
        stmt_vec = vectorizer.transform([statement])
        text_vecs = vectorizer.transform(texts)
        sims = cosine_similarity(stmt_vec, text_vecs)[0]
        return 1.0 - float(np.max(sims)) if len(sims) > 0 else 1.0
    except Exception:
        return 0.5


def generate_hypotheses(
    memories: list[dict],
    topic: str | None = None,
    enabled_rules: list[str] | None = None,
    max_hypotheses: int = 10,
    novelty_threshold: float = 0.7,
    search_k: int = 15,
) -> list[dict]:
    if not memories:
        return []

    texts = [m.get("content", "") or "(empty)" for m in memories]
    memory_ids = []
    for i, m in enumerate(memories):
        mid = m.get("id") or m.get("memory_id") or f"mem_{i}"
        memory_ids.append(mid)

    sim_matrix = build_similarity_matrix(texts)
    vectorizer = build_vectorizer(texts)
    rng = random.Random(42)
    id_counter = itertools.count(1)

    all_rules = {
        "类比迁移": rule_analogy_transfer,
        "因果倒置": rule_causal_inversion,
        "趋势外推": rule_trend_extrapolation,
        "对立补全": rule_opposite_completion,
        "空白反推": rule_gap_backward,
        "组合创新": rule_combinatorial_innovation,
    }

    if enabled_rules is not None and len(enabled_rules) > 0:
        active_rules = {k: v for k, v in all_rules.items() if k in enabled_rules}
    else:
        active_rules = dict(all_rules)

    hypotheses = []
    for rule_name, rule_func in active_rules.items():
        try:
            result = rule_func(
                memories, sim_matrix, memory_ids, texts,
                rng, id_counter, vectorizer, topic,
            )
            hypotheses.extend(result)
        except Exception:
            continue

    seen = set()
    unique = []
    for h in hypotheses:
        key = h["statement"][:40]
        if key not in seen:
            seen.add(key)
            unique.append(h)

    for h in unique:
        novelty = compute_novelty(h["statement"], texts, vectorizer)
        h["novelty"] = round(float(novelty), 4)

    unique.sort(key=lambda x: x["novelty"], reverse=True)

    filtered = []
    for h in unique:
        sim_to_existing = 1.0 - h["novelty"]
        if sim_to_existing < novelty_threshold:
            filtered.append(h)

    return filtered[:max_hypotheses]

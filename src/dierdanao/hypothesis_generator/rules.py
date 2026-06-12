import itertools
import random
import re
from collections import Counter

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def _tokenize(text: str) -> list[str]:
    tokens = [w for w in re.split(r'[\s,，。；;：:、！!？?()（）【】\[\]{}""''…—-]+', text) if len(w) >= 2]
    if len(tokens) < 2:
        chars = [ch for ch in text if '\u4e00' <= ch <= '\u9fff' or ch.isalnum()]
        tokens = []
        for i in range(len(chars) - 1):
            tokens.append(chars[i] + chars[i+1])
    if not tokens:
        tokens = [text[:4]] if text else ["unknown"]
    return tokens


def _extract_terms(texts: list[str], top_n: int = 5) -> list[str]:
    flat = []
    for t in texts:
        flat.extend(_tokenize(t))
    common = [w for w, _ in Counter(flat).most_common(top_n)]
    return common


def _build_similarity_matrix(texts: list[str]) -> np.ndarray:
    if len(texts) < 2:
        return np.eye(len(texts))
    vectorizer = TfidfVectorizer(max_features=1000)
    matrix = vectorizer.fit_transform(texts)
    return cosine_similarity(matrix)


def rule_analogy_transfer(
    memories: list[dict],
    sim_matrix: np.ndarray,
    memory_ids: list[str],
    texts: list[str],
    rng: random.Random,
    id_counter: itertools.count,
    vectorizer: TfidfVectorizer,
    topic: str | None = None,
) -> list[dict]:
    if len(memories) < 4:
        return []

    threshold = 0.08
    n = len(memories)
    groups = []
    assigned = set()

    for i in range(n):
        if i in assigned:
            continue
        group = [i]
        assigned.add(i)
        for j in range(i + 1, n):
            if j in assigned:
                continue
            if sim_matrix[i][j] >= threshold:
                group.append(j)
                assigned.add(j)
        groups.append(group)

    groups = [g for g in groups if len(g) >= 2]
    if len(groups) < 2:
        return []

    hypotheses = []
    seen_pairs = set()

    for gi, gj in itertools.combinations(range(len(groups)), 2):
        g1 = groups[gi]
        g2 = groups[gj]
        pair_key = (min(gi, gj), max(gi, gj))
        if pair_key in seen_pairs:
            continue
        seen_pairs.add(pair_key)

        g1_texts = [texts[i] for i in g1]
        g2_texts = [texts[i] for i in g2]
        terms1 = _extract_terms(g1_texts, 4)
        terms2 = _extract_terms(g2_texts, 4)

        if len(terms1) < 2 or len(terms2) < 2:
            continue

        domains_a = "、".join(terms1[:3])
        domains_b = "、".join(terms2[:3])
        method = terms1[0]

        statement = f"「{domains_a}」中的「{method}」方法可能适用于「{domains_b}」领域"

        hypotheses.append({
            "id": f"hyp_{next(id_counter):03d}",
            "statement": statement,
            "rule": "类比迁移",
            "basis": [
                {"memory_id": memory_ids[g1[0]], "content_preview": texts[g1[0]][:80]},
                {"memory_id": memory_ids[g2[0]], "content_preview": texts[g2[0]][:80]},
            ],
            "reasoning": f"领域「{domains_a}」与「{domains_b}」具有结构相似性，前者使用的「{method}」可能在后者中同样有效",
            "verifiability": f"搜索「{domains_a} {method} {domains_b} 应用」相关实践或案例",
        })

    return hypotheses


def rule_causal_inversion(
    memories: list[dict],
    sim_matrix: np.ndarray,
    memory_ids: list[str],
    texts: list[str],
    rng: random.Random,
    id_counter: itertools.count,
    vectorizer: TfidfVectorizer,
    topic: str | None = None,
) -> list[dict]:
    causal_pattern = re.compile(r'(导致|引起|使得|造成|引发|因为|所以|因而|因此|前提|基础|取决于|依赖于)')
    hypotheses = []

    for i, mem in enumerate(memories):
        text = texts[i]
        matches = causal_pattern.findall(text)
        if not matches:
            continue

        tokens = _tokenize(text)
        if len(tokens) < 3:
            continue

        mid = len(tokens) // 2
        part_a = "".join(tokens[:mid])
        part_b = "".join(tokens[mid:])
        if len(part_a) < 2 or len(part_b) < 2:
            continue

        statement = f"{part_b} 可能反过来影响甚至决定 {part_a}"
        hypotheses.append({
            "id": f"hyp_{next(id_counter):03d}",
            "statement": statement,
            "rule": "因果倒置",
            "basis": [{"memory_id": memory_ids[i], "content_preview": text[:80]}],
            "reasoning": f"原记忆存在因果或依赖关系，反向推导是否「{part_b[:30]}」才是「{text[:30]}」的根本原因",
            "verifiability": f"搜索「{part_b[:20]} {part_a[:20]} 因果关系」相关研究",
        })

    return hypotheses


def rule_trend_extrapolation(
    memories: list[dict],
    sim_matrix: np.ndarray,
    memory_ids: list[str],
    texts: list[str],
    rng: random.Random,
    id_counter: itertools.count,
    vectorizer: TfidfVectorizer,
    topic: str | None = None,
) -> list[dict]:
    trend_pattern = re.compile(r'(越来越|逐年|日益|不断.*?增长|持续.*?上升|趋势|正在|即将|将来|未来|预计|普及|推广|流行|主流|兴起|升高|增长|下降|减少)')
    hypotheses = []

    for i, mem in enumerate(memories):
        text = texts[i]
        if not trend_pattern.search(text):
            continue

        tokens = _tokenize(text)
        if len(tokens) < 2:
            continue

        subject = "".join(tokens[:min(3, len(tokens))])
        statement = f"{subject} 相关趋势可能进一步加剧，导致现有模式被颠覆或淘汰"
        hypotheses.append({
            "id": f"hyp_{next(id_counter):03d}",
            "statement": statement,
            "rule": "趋势外推",
            "basis": [{"memory_id": memory_ids[i], "content_preview": text[:80]}],
            "reasoning": f"记忆表明「{subject}」相关趋势在增强，推测其未来会进一步发展",
            "verifiability": f"查询 Gartner/IDC 等行业报告中关于「{subject}」的趋势预测",
        })

    return hypotheses


def rule_opposite_completion(
    memories: list[dict],
    sim_matrix: np.ndarray,
    memory_ids: list[str],
    texts: list[str],
    rng: random.Random,
    id_counter: itertools.count,
    vectorizer: TfidfVectorizer,
    topic: str | None = None,
) -> list[dict]:
    positive_pattern = re.compile(r'(优点|优势|好处|价值|便利|高效|强大|灵活|简洁|易用|优秀|出色|领先)')
    negative_pattern = re.compile(r'(缺点|劣势|问题|挑战|不足|局限|风险|复杂性|困难|瓶颈|缺陷|弊端|隐患)')
    hypotheses = []

    for i, mem in enumerate(memories):
        text = texts[i]
        tokens = _tokenize(text)
        if len(tokens) < 2:
            continue

        subject = "".join(tokens[:min(4, len(tokens))])

        if positive_pattern.search(text):
            statement = f"「{subject}」在特定场景下可能弊大于利，带来意想不到的副作用"
            hypotheses.append({
                "id": f"hyp_{next(id_counter):03d}",
                "statement": statement,
                "rule": "对立补全",
                "basis": [{"memory_id": memory_ids[i], "content_preview": text[:80]}],
                "reasoning": f"原记忆正面描述了「{subject}」，从对立面考虑其可能的负面效应",
                "verifiability": f"搜索「{subject} 缺点 问题 局限性」相关实践报告",
            })
        elif negative_pattern.search(text):
            statement = f"「{subject}」虽然存在不足，但特定条件下可能仍是更优选择"
            hypotheses.append({
                "id": f"hyp_{next(id_counter):03d}",
                "statement": statement,
                "rule": "对立补全",
                "basis": [{"memory_id": memory_ids[i], "content_preview": text[:80]}],
                "reasoning": f"原记忆负面描述了「{subject}」，从对立面考虑其可能被忽视的优势",
                "verifiability": f"搜索「{subject} 适用场景 最佳实践」相关资料",
            })

    return hypotheses


def rule_gap_backward(
    memories: list[dict],
    sim_matrix: np.ndarray,
    memory_ids: list[str],
    texts: list[str],
    rng: random.Random,
    id_counter: itertools.count,
    vectorizer: TfidfVectorizer,
    topic: str | None = None,
) -> list[dict]:
    if len(memories) < 3:
        return []

    n = len(memories)
    densities = []
    for i in range(n):
        sims = [sim_matrix[i][j] for j in range(n) if j != i]
        if sims:
            densities.append((i, float(np.mean(sims))))
        else:
            densities.append((i, 0.0))

    densities.sort(key=lambda x: x[1])
    sparse_count = max(1, n // 5)
    sparse_indices = [idx for idx, _ in densities[:sparse_count]]

    hypotheses = []
    for idx in sparse_indices:
        text = texts[idx]
        tokens = _tokenize(text)
        if len(tokens) < 2:
            continue
        subject = "".join(tokens[:min(3, len(tokens))])
        statement = f"「{subject}」领域存在知识空白，需要补充基础性关键知识"
        hypotheses.append({
            "id": f"hyp_{next(id_counter):03d}",
            "statement": statement,
            "rule": "空白反推",
            "basis": [{"memory_id": memory_ids[idx], "content_preview": text[:80]}],
            "reasoning": f"「{subject}」相关记忆孤立、密度低，推测存在未被覆盖的基础知识点",
            "verifiability": f"查阅「{subject}」领域入门指南或知识图谱，确认缺失的基础概念",
        })

    return hypotheses


def rule_combinatorial_innovation(
    memories: list[dict],
    sim_matrix: np.ndarray,
    memory_ids: list[str],
    texts: list[str],
    rng: random.Random,
    id_counter: itertools.count,
    vectorizer: TfidfVectorizer,
    topic: str | None = None,
) -> list[dict]:
    if len(memories) < 4:
        return []

    n = len(memories)
    pairs = []
    for i in range(n):
        for j in range(i + 1, n):
            sim = sim_matrix[i][j]
            if sim < 0.15:
                pairs.append((i, j, sim))

    if not pairs:
        n1 = rng.randint(0, n - 1)
        n2 = rng.randint(0, n - 1)
        while n2 == n1:
            n2 = rng.randint(0, n - 1)
        pairs = [(n1, n2, 0.0)]

    rng.shuffle(pairs)
    max_pairs = min(5, len(pairs))
    selected = pairs[:max_pairs]

    hypotheses = []
    for i, j, sim in selected:
        tokens_i = _tokenize(texts[i])
        tokens_j = _tokenize(texts[j])
        set_i = set(tokens_i)
        set_j = set(tokens_j)
        common = set_i & set_j
        if len(common) > 0 and len(set_i - common) < 1 and len(set_j - common) < 1:
            continue

        left = "".join(tokens_i[:3]) if tokens_i else "未知领域"
        right = "".join(tokens_j[:3]) if tokens_j else "未知领域"
        combi_term = (tokens_i[0] if tokens_i else "") + "+" + (tokens_j[0] if tokens_j else "")

        statement = f"「{left}」与「{right}」结合可能产生协同效应"
        hypotheses.append({
            "id": f"hyp_{next(id_counter):03d}",
            "statement": statement,
            "rule": "组合创新",
            "basis": [
                {"memory_id": memory_ids[i], "content_preview": texts[i][:80]},
                {"memory_id": memory_ids[j], "content_preview": texts[j][:80]},
            ],
            "reasoning": f"两个独立领域「{left}」与「{right}」语义差异大，结合可能催生新方法",
            "verifiability": f"搜索「{combi_term} 结合 协同」相关研究或实践",
        })

    return hypotheses

import itertools
import random

import numpy as np
from dierdanao.hypothesis_generator.rules import (
    rule_analogy_transfer,
    rule_causal_inversion,
    rule_trend_extrapolation,
    rule_opposite_completion,
    rule_gap_backward,
    rule_combinatorial_innovation,
)


def _make_sim_matrix(texts):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    if len(texts) < 2:
        return np.eye(len(texts))
    vec = TfidfVectorizer(max_features=1000, analyzer="char", ngram_range=(2, 4))
    m = vec.fit_transform(texts)
    return cosine_similarity(m)


def _make_vec(texts):
    from sklearn.feature_extraction.text import TfidfVectorizer

    vec = TfidfVectorizer(max_features=1000, analyzer="char", ngram_range=(2, 4))
    if texts:
        vec.fit(texts)
    return vec


def _run_rule(rule_func, memories, texts=None):
    if texts is None:
        texts = [m.get("content", "") for m in memories]
    sim_matrix = _make_sim_matrix(texts)
    ids = [m.get("id", f"mem_{i}") for i, m in enumerate(memories)]
    vec = _make_vec(texts)
    rng = random.Random(42)
    counter = itertools.count(1)
    return rule_func(memories, sim_matrix, ids, texts, rng, counter, vec)


# HYPO-001
def test_analogy_transfer_generates_hypothesis():
    memories = [
        {"id": "mem_1", "content": "微服务 架构 数据库 拆分 服务发现"},
        {"id": "mem_2", "content": "微服务 通信 消息队列 事件驱动"},
        {"id": "mem_3", "content": "Kubernetes 容器 编排 自动扩缩容"},
        {"id": "mem_4", "content": "Kubernetes 部署 配置管理 灰度发布"},
        {"id": "mem_5", "content": "分布式 事务 Saga 最终一致性"},
        {"id": "mem_6", "content": "分布式 系统 CAP 定理 共识"},
    ]
    results = _run_rule(rule_analogy_transfer, memories)
    assert len(results) >= 1
    for r in results:
        assert r["rule"] == "类比迁移"
        assert "statement" in r
        assert "reasoning" in r
        assert "verifiability" in r
        assert len(r["basis"]) >= 2


def test_analogy_transfer_not_enough_memories():
    memories = [
        {"id": "mem_1", "content": "微服务架构"},
        {"id": "mem_2", "content": "Kubernetes"},
    ]
    results = _run_rule(rule_analogy_transfer, memories)
    assert len(results) == 0


def test_causal_inversion_detects_causal_language():
    memories = [
        {"id": "mem_1", "content": "数据库拆分导致分布式事务变得更加复杂需要 Saga 模式"},
        {"id": "mem_2", "content": "容器化普及使得部署效率大幅提升"},
    ]
    results = _run_rule(rule_causal_inversion, memories)
    assert len(results) >= 1
    for r in results:
        assert r["rule"] == "因果倒置"
        assert "statement" in r


def test_causal_inversion_no_causal():
    memories = [
        {"id": "mem_1", "content": "微服务架构是一种设计风格"},
    ]
    results = _run_rule(rule_causal_inversion, memories)
    assert len(results) == 0


def test_trend_extrapolation_detects_trend():
    memories = [
        {"id": "mem_1", "content": "容器化比例逐年升高 越来越多的企业采用 K8s"},
        {"id": "mem_2", "content": "无服务器计算正在成为主流部署模式"},
    ]
    results = _run_rule(rule_trend_extrapolation, memories)
    assert len(results) >= 1
    for r in results:
        assert r["rule"] == "趋势外推"
        assert "statement" in r


def test_trend_extrapolation_no_trend():
    memories = [
        {"id": "mem_1", "content": "微服务架构是一种设计风格"},
    ]
    results = _run_rule(rule_trend_extrapolation, memories)
    assert len(results) == 0


# HYPO-002
def test_opposite_completion_positive_to_negative():
    memories = [
        {"id": "mem_1", "content": "微服务架构具有高度灵活性和可扩展性等优点"},
    ]
    results = _run_rule(rule_opposite_completion, memories)
    assert len(results) >= 1
    assert results[0]["rule"] == "对立补全"
    assert "弊大于利" in results[0]["statement"] or "反面" in results[0]["statement"]


# HYPO-002
def test_opposite_completion_negative_to_positive():
    memories = [
        {"id": "mem_1", "content": "微服务架构的主要缺点是复杂性高存在通信瓶颈"},
    ]
    results = _run_rule(rule_opposite_completion, memories)
    assert len(results) >= 1
    assert results[0]["rule"] == "对立补全"
    assert "优势" in results[0]["statement"] or "更优" in results[0]["statement"] or "选择" in results[0]["statement"]


def test_opposite_completion_no_evaluation():
    memories = [
        {"id": "mem_1", "content": "数据库分为关系型和非关系型两种"},
    ]
    results = _run_rule(rule_opposite_completion, memories)
    assert len(results) == 0


def test_gap_backward_detects_sparse_areas():
    memories = [
        {"id": "mem_1", "content": "微服务架构 数据库拆分 服务发现"},
        {"id": "mem_2", "content": "微服务通信 gRPC 消息队列"},
        {"id": "mem_3", "content": "Kubernetes 容器编排 自动扩缩容"},
        {"id": "mem_4", "content": "K8s 部署 配置管理 灰度发布"},
        {"id": "mem_5", "content": "分布式事务 Saga 最终一致性"},
        {"id": "mem_6", "content": "WebAssembly 浏览器 边缘计算"},
    ]
    results = _run_rule(rule_gap_backward, memories)
    assert len(results) >= 1
    for r in results:
        assert r["rule"] == "空白反推"
        assert "statement" in r


def test_gap_backward_few_memories():
    memories = [
        {"id": "mem_1", "content": "微服务架构"},
        {"id": "mem_2", "content": "Kubernetes"},
    ]
    results = _run_rule(rule_gap_backward, memories)
    assert len(results) == 0


def test_combinatorial_innovation_combines_unrelated():
    memories = [
        {"id": "mem_1", "content": "知识图谱 三元组 实体关系 语义网络"},
        {"id": "mem_2", "content": "向量检索 嵌入 相似度搜索 ANN"},
        {"id": "mem_3", "content": "Kubernetes 容器编排 自动扩缩容"},
        {"id": "mem_4", "content": "分布式事务 Saga 最终一致性"},
        {"id": "mem_5", "content": "CI/CD 流水线 自动化部署"},
        {"id": "mem_6", "content": "监控告警 Prometheus Grafana"},
    ]
    results = _run_rule(rule_combinatorial_innovation, memories)
    assert len(results) >= 1
    for r in results:
        assert r["rule"] == "组合创新"
        assert "statement" in r


def test_combinatorial_innovation_not_enough():
    memories = [
        {"id": "mem_1", "content": "微服务"},
        {"id": "mem_2", "content": "Kubernetes"},
        {"id": "mem_3", "content": "容器"},
    ]
    results = _run_rule(rule_combinatorial_innovation, memories)
    assert len(results) == 0


def test_each_hypothesis_has_required_fields():
    memories = [
        {"id": "mem_1", "content": "微服务架构具有高度灵活性等优点"},
        {"id": "mem_2", "content": "分布式事务 Saga 模式适合最终一致性场景"},
        {"id": "mem_3", "content": "容器化比例逐年升高趋势明显"},
        {"id": "mem_4", "content": "Kubernetes 容器编排 自动扩缩容"},
        {"id": "mem_5", "content": "数据库拆分导致事务复杂"},
        {"id": "mem_6", "content": "WebAssembly 边缘计算"},
    ]
    texts = [m.get("content", "") for m in memories]

    all_results = []
    for rule_fn in [
        rule_analogy_transfer,
        rule_causal_inversion,
        rule_trend_extrapolation,
        rule_opposite_completion,
        rule_gap_backward,
        rule_combinatorial_innovation,
    ]:
        results = _run_rule(rule_fn, memories, texts)
        all_results.extend(results)

    for r in all_results:
        assert "id" in r
        assert "statement" in r
        assert "rule" in r
        assert "basis" in r
        assert "reasoning" in r
        assert "verifiability" in r
        assert isinstance(r["basis"], list)

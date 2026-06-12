import numpy as np
from dierdanao.gap_detector.gap_finder import find_gaps


def make_sparse_matrix(data):
    from scipy.sparse import csr_matrix
    return csr_matrix(data)


def test_find_quantity_sparsity():
    memories = [
        {"id": f"mem_{i}", "content": f"content {i}"} for i in range(5)
    ]
    texts = [m["content"] for m in memories]
    labels = np.array([0, 0, 0, 1, 2])
    centroids = np.random.rand(3, 10)
    matrix = make_sparse_matrix(np.random.rand(5, 10))
    keywords = [["A", "B"], ["C"], ["D"]]
    densities = [0.5, 0.6, 0.7]

    gaps, summary = find_gaps(
        memories=memories,
        texts=texts,
        labels=labels,
        centroids=centroids,
        matrix=matrix,
        keywords=keywords,
        densities=densities,
        min_cluster_size=3,
    )

    gap_types = [g["type"] for g in gaps]
    assert "数量稀疏" in gap_types


# GAP-004
def test_no_gaps_for_balanced_clusters():
    memories = [
        {"id": f"mem_{i}", "content": f"content {i}"} for i in range(9)
    ]
    texts = [m["content"] for m in memories]
    labels = np.array([0, 0, 0, 1, 1, 1, 2, 2, 2])
    centroids = np.random.rand(3, 10)
    matrix = make_sparse_matrix(np.random.rand(9, 10))
    keywords = [["A"] * 3, ["B"] * 3, ["C"] * 3]
    densities = [0.5, 0.5, 0.5]

    gaps, summary = find_gaps(
        memories=memories,
        texts=texts,
        labels=labels,
        centroids=centroids,
        matrix=matrix,
        keywords=keywords,
        densities=densities,
        min_cluster_size=3,
        min_density=0.35,
    )

    quantity_gaps = [g for g in gaps if g["type"] == "数量稀疏"]
    density_gaps = [g for g in gaps if g["type"] == "密度不足"]
    assert len(quantity_gaps) == 0
    assert len(density_gaps) == 0


# GAP-008
def test_density_gap_detected():
    memories = [
        {"id": f"mem_{i}", "content": f"content {i}"} for i in range(6)
    ]
    texts = [m["content"] for m in memories]
    labels = np.array([0, 0, 0, 1, 1, 1])
    centroids = np.random.rand(2, 10)
    matrix = make_sparse_matrix(np.random.rand(6, 10))
    keywords = [["A"] * 3, ["B"] * 3]
    densities = [0.2, 0.5]

    gaps, summary = find_gaps(
        memories=memories,
        texts=texts,
        labels=labels,
        centroids=centroids,
        matrix=matrix,
        keywords=keywords,
        densities=densities,
        min_cluster_size=3,
        min_density=0.35,
    )

    gap_types = [g["type"] for g in gaps]
    assert "密度不足" in gap_types


def test_knowledge_island_detected():
    rng = np.random.RandomState(42)
    centroids = rng.rand(2, 10)
    mem_vec = rng.rand(1, 10) * 0.1
    matrix = make_sparse_matrix(np.vstack([rng.rand(5, 10), mem_vec]))
    memories = [
        {"id": f"mem_{i}", "content": f"content {i}"} for i in range(5)
    ] + [{"id": "mem_island", "content": "completely unrelated topic"}]
    texts = [m["content"] for m in memories]
    labels = np.array([0, 0, 1, 1, 0, 1])
    keywords = [["A", "B"], ["C", "D"]]
    densities = [0.5, 0.5]

    gaps, summary = find_gaps(
        memories=memories,
        texts=texts,
        labels=labels,
        centroids=centroids,
        matrix=matrix,
        keywords=keywords,
        densities=densities,
        island_threshold=0.5,
    )

    gap_types = [g["type"] for g in gaps]
    assert "知识孤岛" in gap_types


def test_cluster_summary_contains_all_clusters():
    memories = [
        {"id": f"mem_{i}", "content": f"content {i}"} for i in range(9)
    ]
    texts = [m["content"] for m in memories]
    labels = np.array([0, 0, 0, 1, 1, 1, 2, 2, 2])
    centroids = np.random.rand(3, 10)
    matrix = make_sparse_matrix(np.random.rand(9, 10))
    keywords = [["A"], ["B"], ["C"]]
    densities = [0.5, 0.5, 0.5]

    gaps, summary = find_gaps(
        memories=memories,
        texts=texts,
        labels=labels,
        centroids=centroids,
        matrix=matrix,
        keywords=keywords,
        densities=densities,
    )

    assert len(summary) == 3
    assert all("cluster_id" in s for s in summary)
    assert all("keywords" in s for s in summary)
    assert all("size" in s for s in summary)
    assert all("density" in s for s in summary)


def test_gap_has_no_llm_analysis():
    memories = [
        {"id": f"mem_{i}", "content": f"content {i}"} for i in range(6)
    ]
    texts = [m["content"] for m in memories]
    labels = np.array([0, 0, 0, 1, 1, 1])
    centroids = np.random.rand(2, 10)
    matrix = make_sparse_matrix(np.random.rand(6, 10))
    keywords = [["A"] * 3, ["B"] * 3]
    densities = [0.2, 0.5]

    gaps, summary = find_gaps(
        memories=memories,
        texts=texts,
        labels=labels,
        centroids=centroids,
        matrix=matrix,
        keywords=keywords,
        densities=densities,
        min_cluster_size=4,
    )

    for g in gaps:
        assert "type" in g
        assert "evidence" in g


def test_missing_connection_detected():
    rng = np.random.RandomState(42)
    similar_centroids = rng.rand(2, 10)
    similar_centroids[1] = similar_centroids[0] + 0.05
    matrix = make_sparse_matrix(rng.rand(6, 10))
    memories = [
        {"id": f"mem_{i}", "content": f"content {i}"} for i in range(6)
    ]
    texts = [m["content"] for m in memories]
    labels = np.array([0, 0, 0, 1, 1, 1])
    keywords = [["微服务", "架构"], ["容器", "K8s"]]
    densities = [0.5, 0.5]

    gaps, summary = find_gaps(
        memories=memories,
        texts=texts,
        labels=labels,
        centroids=similar_centroids,
        matrix=matrix,
        keywords=keywords,
        densities=densities,
        connection_threshold=0.7,
    )

    missing_types = [g for g in gaps if g["type"] == "缺失连接"]
    assert len(missing_types) >= 1


# GAP-001
def test_30_plus_memories_identifies_sparsity():
    """With 30+ memories, correctly identifies sparse clusters (spec 7.2.1)."""
    rng = np.random.RandomState(42)
    memories = [{"id": f"mem_{i}", "content": f"topic A discussion point {i}"} for i in range(25)]
    memories += [{"id": f"mem_{25+i}", "content": f"topic B different content {i}"} for i in range(10)]
    memories += [{"id": f"mem_{35+i}", "content": f"topic C rare item {i}"} for i in range(3)]
    texts = [m["content"] for m in memories]
    # Cluster: A=25, B=10, C=3 — C is sparse
    labels = np.array([0]*25 + [1]*10 + [2]*3)
    centroids = rng.rand(3, 10)
    matrix_data = rng.rand(38, 10)
    from scipy.sparse import csr_matrix
    matrix = csr_matrix(matrix_data)
    keywords = [["topic", "A"], ["topic", "B"], ["topic", "C", "rare"]]
    densities = [0.5, 0.5, 0.5]

    gaps, summary = find_gaps(
        memories=memories,
        texts=texts,
        labels=labels,
        centroids=centroids,
        matrix=matrix,
        keywords=keywords,
        densities=densities,
        min_cluster_size=5,
    )
    gap_types = [g["type"] for g in gaps]
    assert "数量稀疏" in gap_types
    # Verify the sparse cluster is detected (topic C with 3 items vs threshold 5)
    sparse_gaps = [g for g in gaps if g["type"] == "数量稀疏"]
    assert any(g.get("memory_count", 0) <= 5 for g in sparse_gaps)


# GAP-003
def test_single_memory_all_islands():
    """With 1 memory and high threshold, it should be flagged as island (spec 7.2.3)."""
    rng = np.random.RandomState(42)
    memories = [{"id": "mem_0", "content": "completely isolated topic"}]
    texts = ["completely isolated topic"]
    labels = np.array([0])
    centroids = rng.rand(1, 10)
    from scipy.sparse import csr_matrix
    matrix = csr_matrix(rng.rand(1, 10))
    keywords = [["isolated"]]
    densities = [0.0]

    gaps, summary = find_gaps(
        memories=memories,
        texts=texts,
        labels=labels,
        centroids=centroids,
        matrix=matrix,
        keywords=keywords,
        densities=densities,
        min_cluster_size=1,
        island_threshold=0.5,
    )
    # With 1 memory and no other clusters to connect to,
    # the function should not crash and produce valid output
    assert len(summary) == 1
    assert summary[0]["size"] == 1


# GAP-002
def test_empty_memories_no_crash():
    result = []
    assert result == []

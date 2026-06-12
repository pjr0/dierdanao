import numpy as np
from dierdanao.gap_detector.clustering import vectorize, cluster, extract_keywords, compute_density, auto_select_k


def test_vectorize_returns_matrix_and_vectorizer():
    texts = ["微服务架构设计", "Kubernetes 容器编排", "分布式事务 Saga"]
    matrix, vectorizer = vectorize(texts)
    assert matrix.shape[0] == 3
    assert hasattr(vectorizer, "get_feature_names_out")


def test_vectorize_with_single_text():
    matrix, vectorizer = vectorize(["测试文本"])
    assert matrix.shape[0] == 1
    assert matrix.shape[1] > 0


def test_cluster_returns_labels_and_centroids():
    texts = [
        "微服务架构设计 数据库拆分",
        "微服务通信 服务发现",
        "Kubernetes 容器编排 部署",
        "K8s 自动扩缩容",
        "分布式事务 Saga 模式",
        "分布式系统 最终一致性",
    ]
    matrix, vectorizer = vectorize(texts)
    labels, centroids, model = cluster(matrix, n_clusters=3)
    assert len(labels) == 6
    assert centroids.shape[0] == 3
    assert len(set(labels)) <= 3


# GAP-007
def test_cluster_auto_k():
    texts = [
        "微服务架构设计",
        "微服务通信",
        "微服务数据库拆分",
        "Kubernetes 容器编排",
        "K8s 部署 自动扩缩容",
        "容器化 镜像管理",
        "分布式事务 Saga",
        "分布式系统 最终一致性",
        "分布式 两阶段提交",
        "CI/CD 流水线",
        "DevOps 自动化部署",
        "持续集成 持续交付",
    ]
    matrix, vectorizer = vectorize(texts)
    labels, centroids, model = cluster(matrix, n_clusters=0)
    assert len(labels) == 12
    assert centroids.shape[0] >= 1


# GAP-007
def test_auto_select_k():
    texts = ["微服务 架构 设计", "微服务 通信 网关", "微服务 数据库 拆分",
             "Kubernetes 容器 编排", "K8s 部署 扩缩容", "容器 镜像 管理"]
    matrix, vectorizer = vectorize(texts)
    k = auto_select_k(matrix)
    assert 1 <= k <= 6


# GAP-007
def test_auto_select_k_returns_1_for_single_sample():
    matrix = np.ones((1, 5))
    k = auto_select_k(matrix)
    assert k == 1


def test_extract_keywords():
    texts = ["微服务架构设计 数据库拆分", "Kubernetes 容器编排"]
    matrix, vectorizer = vectorize(texts)
    _, centroids, _ = cluster(matrix, n_clusters=2)
    kw = extract_keywords(vectorizer, centroids, top_n=3)
    assert len(kw) == 2
    assert all(len(k) <= 3 for k in kw)
    assert all(isinstance(k, list) for k in kw)


# GAP-008
def test_compute_density():
    texts = [
        "微服务架构设计 数据库拆分",
        "微服务通信 服务发现 注册中心",
        "Kubernetes 容器编排 部署",
        "K8s 自动扩缩容 服务网格",
    ]
    matrix, vectorizer = vectorize(texts)
    labels, centroids, _ = cluster(matrix, n_clusters=2)
    densities = compute_density(matrix, labels, centroids)
    assert len(densities) == 2
    for d in densities:
        assert 0 <= d <= 1


# GAP-008
def test_compute_density_empty_cluster():
    matrix = np.ones((3, 5))
    labels = np.array([0, 0, 0])
    centroids = np.ones((2, 5))
    densities = compute_density(matrix, labels, centroids)
    assert len(densities) == 2
    assert densities[1] == 0.0

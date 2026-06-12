from sklearn.metrics import pairwise_distances
import numpy as np


def find_gaps(
    memories: list[dict],
    texts: list[str],
    labels: np.ndarray,
    centroids: np.ndarray,
    matrix,
    keywords: list[list[str]],
    densities: list[float],
    min_cluster_size: int = 3,
    min_density: float = 0.35,
    island_threshold: float = 0.3,
    connection_threshold: float = 0.5,
    top_keywords: int = 5,
) -> tuple[list[dict], list[dict]]:
    n_clusters = centroids.shape[0]
    cluster_sizes = [int((labels == i).sum()) for i in range(n_clusters)]
    avg_size = np.mean(cluster_sizes) if cluster_sizes else 0

    gaps = []
    cluster_summary = []

    for i in range(n_clusters):
        summary = {
            "cluster_id": i,
            "keywords": keywords[i] if i < len(keywords) else [],
            "size": cluster_sizes[i],
            "density": round(densities[i], 4) if i < len(densities) else 0.0,
        }
        cluster_summary.append(summary)

        size = cluster_sizes[i]
        if size < min_cluster_size and n_clusters > 1:
            gaps.append({
                "type": "数量稀疏",
                "cluster_id": i,
                "cluster_keywords": keywords[i] if i < len(keywords) else [],
                "memory_count": size,
                "avg_cluster_size": round(float(avg_size), 1),
                "evidence": f"该主题仅有 {size} 条记忆，远低于平均值 {avg_size:.1f}，知识覆盖严重不足",
            })

        if i < len(densities) and densities[i] < min_density and size >= min_cluster_size:
            gaps.append({
                "type": "密度不足",
                "cluster_id": i,
                "cluster_keywords": keywords[i] if i < len(keywords) else [],
                "density": round(densities[i], 4),
                "min_density": min_density,
                "evidence": f"该主题内聚度 {densities[i]:.2f}，低于阈值 {min_density}，记忆之间连接弱，缺乏深度",
            })

    if n_clusters > 1:
        centroid_sims = 1 - pairwise_distances(centroids, metric="cosine")

    for i, mem in enumerate(memories):
        label = labels[i]
        mem_vec = matrix[i]
        sims_to_centroids = []
        for j in range(n_clusters):
            centroid_vec = centroids[j].reshape(1, -1)
            dist = pairwise_distances(mem_vec, centroid_vec, metric="cosine")[0][0]
            sims_to_centroids.append(1 - dist)
        max_sim = max(sims_to_centroids)
        if max_sim < island_threshold and n_clusters > 1:
            content_preview = mem.get("content", "")[:80]
            gaps.append({
                "type": "知识孤岛",
                "cluster_id": label,
                "memory_id": mem.get("id", mem.get("memory_id", "")),
                "content_preview": content_preview,
                "max_similarity": round(float(max_sim), 4),
                "evidence": f"该记忆与所有主题簇的最大相似度仅 {max_sim:.2f}（阈值 {island_threshold}），缺乏上下文连接",
            })

    if n_clusters > 1:
        for i in range(n_clusters):
            for j in range(i + 1, n_clusters):
                sim = centroid_sims[i][j]
                if sim >= connection_threshold:
                    gaps.append({
                        "type": "缺失连接",
                        "cluster_a": i,
                        "cluster_b": j,
                        "keywords_a": keywords[i] if i < len(keywords) else [],
                        "keywords_b": keywords[j] if j < len(keywords) else [],
                        "centroid_similarity": round(float(sim), 4),
                        "evidence": f"主题「{'、'.join(keywords[i][:3])}」与「{'、'.join(keywords[j][:3])}」的质心相似度 {sim:.2f}，但缺少直接关联记忆连接二者",
                    })

    return gaps, cluster_summary

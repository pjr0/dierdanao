import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, pairwise_distances


def vectorize(texts: list[str], max_features: int = 1000) -> tuple:
    vectorizer = TfidfVectorizer(max_features=max_features)
    matrix = vectorizer.fit_transform(texts)
    return matrix, vectorizer


def auto_select_k(matrix, max_k: int = 10) -> int:
    n_samples = matrix.shape[0]
    if n_samples < 2:
        return 1
    best_k = 1
    best_score = -1
    upper = min(max_k + 1, n_samples)
    for k in range(2, upper):
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(matrix)
        unique = len(set(labels))
        if unique < 2:
            continue
        score = silhouette_score(matrix, labels)
        if score > best_score:
            best_score = score
            best_k = k
    return best_k


def cluster(matrix, n_clusters: int = 0):
    if n_clusters == 0:
        n_clusters = auto_select_k(matrix)
    n_clusters = max(1, min(n_clusters, matrix.shape[0]))
    km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = km.fit_predict(matrix)
    return labels, km.cluster_centers_, km


def extract_keywords(vectorizer, centroids, top_n: int = 5) -> list[list[str]]:
    feature_names = vectorizer.get_feature_names_out()
    keywords = []
    for centroid in centroids:
        top_indices = np.argsort(centroid)[-top_n:][::-1]
        keywords.append([feature_names[i] for i in top_indices])
    return keywords


def compute_density(matrix, labels, centroids) -> list[float]:
    n_clusters = centroids.shape[0]
    densities = []
    for i in range(n_clusters):
        mask = labels == i
        if mask.sum() == 0:
            densities.append(0.0)
            continue
        cluster_matrix = matrix[mask]
        centroid = centroids[i].reshape(1, -1)
        dists = pairwise_distances(cluster_matrix, centroid, metric="cosine")
        sims = 1 - dists
        densities.append(float(np.mean(sims)))
    return densities

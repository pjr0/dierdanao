import json
from datetime import datetime, timezone

import typer
import numpy as np
from dierdanao.open_mem_client import OpenMemClient, OpenMemError

from .clustering import vectorize, cluster, extract_keywords, compute_density
from .gap_finder import find_gaps

app = typer.Typer()


def output_json(
    memories: list[dict],
    gaps: list[dict],
    cluster_summary: list[dict],
    params: dict,
):
    output = {
        "scan_time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_memories": len(memories),
        "num_clusters": len(cluster_summary),
        "gaps": gaps,
        "cluster_summary": cluster_summary,
    }
    typer.echo(json.dumps(output, ensure_ascii=False, indent=2))


def output_markdown(
    memories: list[dict],
    gaps: list[dict],
    cluster_summary: list[dict],
):
    typer.echo("## 🕳️ 知识空白扫描报告\n")
    typer.echo(f"**扫描时间**: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}")
    typer.echo(f"**总记忆数**: {len(memories)} | **主题簇数**: {len(cluster_summary)}\n")

    if gaps:
        typer.echo("### 🔴 发现的空白\n")
        typer.echo("| 类型 | 主题关键词 | 证据 |")
        typer.echo("|:---|:---|:---|")
        for g in gaps:
            gap_type = g.get("type", "")
            if gap_type == "数量稀疏":
                keywords = "、".join(g.get("cluster_keywords", [])[:3])
            elif gap_type == "知识孤岛":
                keywords = g.get("content_preview", "")[:40]
            elif gap_type == "密度不足":
                keywords = "、".join(g.get("cluster_keywords", [])[:3])
            elif gap_type == "缺失连接":
                keywords = f"{'、'.join(g.get('keywords_a', [])[:2])} ↔ {'、'.join(g.get('keywords_b', [])[:2])}"
            else:
                keywords = ""
            evidence = g.get("evidence", "")
            typer.echo(f"| {gap_type} | {keywords} | {evidence} |")
        typer.echo("")

    typer.echo("### 📊 主题分布\n")
    typer.echo("| 簇 | 关键词 | 记忆数 | 内聚度 |")
    typer.echo("|:---|:---|:---|:---|")
    for cs in cluster_summary:
        cid = cs.get("cluster_id", "")
        kw = "、".join(cs.get("keywords", []))
        size = cs.get("size", 0)
        density = cs.get("density", 0.0)
        flag = " 🚩" if size < 3 else ""
        typer.echo(f"| {cid}{flag} | {kw} | {size} | {density:.2f} |")

    typer.echo("")
    typer.echo("> 💡 **提示**：请基于以上空白报告，自行分析每个空白的填补优先级、推荐学习资源方向，并决定是否需要主动搜集相关领域知识。")


@app.command()
def main(
    clusters: int = typer.Option(0, "--clusters", help="聚类簇数（K），设为 0 则自动选择"),
    min_cluster_size: int = typer.Option(3, "--min-cluster-size", help="最少记忆数阈值，低于此值标记为空白"),
    min_density: float = typer.Option(0.35, "--min-density", help="最低内聚度阈值"),
    island_threshold: float = typer.Option(0.3, "--island-threshold", help="孤岛判断的相似度上限"),
    output: str = typer.Option("json", "--output", help="输出格式：json 或 markdown"),
    open_mem_path: str = typer.Option("open-mem", "--open-mem-path", help="open-mem 可执行文件路径"),
    top_keywords: int = typer.Option(5, "--top-keywords", help="每个簇展示的关键词数量"),
):
    try:
        client = OpenMemClient(open_mem_path)
        raw = client.list_all()
        memories = [vars(m) if not isinstance(m, dict) else m for m in raw]
    except OpenMemError as e:
        typer.echo(f"Error: OpenMemClient error: {e}", err=True)
        raise typer.Exit(code=1)

    if not memories:
        typer.echo("Error: open-mem 中没有记忆。", err=True)
        raise typer.Exit(code=1)

    texts = [m.get("content", "") for m in memories]
    texts = [t if t else "(empty)" for t in texts]

    matrix, vectorizer = vectorize(texts)
    labels, centroids, _ = cluster(matrix, clusters)

    kw = extract_keywords(vectorizer, centroids, top_keywords)
    densities = compute_density(matrix, labels, centroids)

    gaps, cluster_summary = find_gaps(
        memories=memories,
        texts=texts,
        labels=labels,
        centroids=centroids,
        matrix=matrix,
        keywords=kw,
        densities=densities,
        min_cluster_size=min_cluster_size,
        min_density=min_density,
        island_threshold=island_threshold,
        top_keywords=top_keywords,
    )

    if output == "markdown":
        output_markdown(memories, gaps, cluster_summary)
    else:
        params = {
            "clusters": clusters,
            "min_cluster_size": min_cluster_size,
            "min_density": min_density,
            "island_threshold": island_threshold,
        }
        output_json(memories, gaps, cluster_summary, params)


if __name__ == "__main__":
    app()

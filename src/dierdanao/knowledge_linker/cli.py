import json
from datetime import datetime, timezone

import typer

app = typer.Typer()


def search_open_mem(content: str, top_k: int, open_mem_path: str) -> list[dict]:
    try:
        from dierdanao.open_mem_client import OpenMemClient

        client = OpenMemClient(open_mem_path)
        results = client.search(content, top_k)
    except Exception as e:
        typer.echo(f"Error: open-mem search failed: {e}", err=True)
        raise typer.Exit(code=1)
    return [normalize_match(m) for m in results]


def normalize_match(m) -> dict:
    if isinstance(m, dict):
        return {
            "memory_id": m.get("memory_id", m.get("id", "")),
            "content": m.get("content", ""),
            "similarity": m.get("similarity", m.get("score", 0)),
            "metadata": m.get("metadata", {}),
        }
    return {
        "memory_id": getattr(m, "id", "") or "",
        "content": getattr(m, "content", "") or "",
        "similarity": getattr(m, "score", 0) or 0,
        "metadata": getattr(m, "metadata", {}) or {},
    }


def filter_by_threshold(matches: list[dict], threshold: float) -> list[dict]:
    return [m for m in matches if m.get("similarity", 0) >= threshold]


def output_json(content: str, matches: list[dict], threshold: float, fuzzy_threshold: float, include_metadata: bool):
    output = {
        "source": content,
        "query_time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "threshold": threshold,
        "fuzzy_threshold": fuzzy_threshold,
        "matches": [],
    }
    for m in matches:
        sim = m["similarity"]
        strength = "strong" if sim >= fuzzy_threshold else "weak"
        entry = {
            "memory_id": m["memory_id"],
            "content": m["content"],
            "similarity": sim,
            "strength": strength,
        }
        if include_metadata:
            entry["metadata"] = m.get("metadata", {})
        output["matches"].append(entry)
    typer.echo(json.dumps(output, ensure_ascii=False, indent=2))


def output_markdown(content: str, matches: list[dict], fuzzy_threshold: float, include_metadata: bool):
    typer.echo("## 🔍 相关记忆查询\n")
    typer.echo(f"**查询内容**: {content}\n")

    cols = ["相关性", "记忆 ID", "内容摘要"]
    if include_metadata:
        cols.append("元数据")
    header = "| " + " | ".join(cols) + " |"
    separator = "|" + ":---|" * len(cols)

    typer.echo(header)
    typer.echo(separator)

    for m in matches:
        sim = m.get("similarity", 0)
        strength = "🟢 强" if sim >= fuzzy_threshold else "🟡 弱"
        mid = m.get("memory_id", "")
        content_text = m.get("content", "").replace("|", "\\|")
        cols_vals = [f"{sim:.2f} {strength}", mid, content_text]
        if include_metadata:
            meta = m.get("metadata", {})
            meta_str = json.dumps(meta, ensure_ascii=False).replace("|", "\\|") if meta else ""
            cols_vals.append(meta_str)
        typer.echo("| " + " | ".join(cols_vals) + " |")

    typer.echo("")
    typer.echo("> 💡 **提示**：请优先关注标记为 🟢 强 的记忆，再参考 🟡 弱 相关记忆，分析它们与新知识的关系（相似、补充、矛盾、因果等）。")


@app.command()
def main(
    content: str = typer.Argument(..., help="待查询的新知识文本"),
    top_k: int = typer.Option(5, "--top-k", help="从 open-mem 检索的记忆数量"),
    threshold: float = typer.Option(0.65, "--threshold", help="相似度阈值，只返回分数 >= 此值的记忆"),
    fuzzy_threshold: float = typer.Option(0.80, "--fuzzy-threshold", help="强相关阈值，分数 >= 此值标记为 strong"),
    output: str = typer.Option("json", "--output", help="输出格式：json 或 markdown"),
    open_mem_path: str = typer.Option("open-mem", "--open-mem-path", help="open-mem 可执行文件路径"),
    include_metadata: bool = typer.Option(False, "--include-metadata", help="在输出中包含元数据字段"),
):
    matches = search_open_mem(content, top_k, open_mem_path)
    matches = filter_by_threshold(matches, threshold)

    if output == "markdown":
        output_markdown(content, matches, fuzzy_threshold, include_metadata)
    else:
        output_json(content, matches, threshold, fuzzy_threshold, include_metadata)


if __name__ == "__main__":
    app()

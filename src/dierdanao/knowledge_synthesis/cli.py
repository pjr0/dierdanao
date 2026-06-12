import json
import os
import sys
from datetime import datetime, timezone
from typing import Optional

import typer

from .synthesis import synthesize

app = typer.Typer(
    name="knowledge-synthesis",
    help="Aggregate related memories and trigger knowledge synthesis for OpenCode",
)


def _content_preview(text: str, max_len: int = 60) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len].rstrip() + "..."


def _output_json(result) -> str:
    data = {
        "topic": result.topic,
        "scan_time": result.scan_time,
        "total_candidates": len(result.candidates),
    }

    if result.status == "ready":
        data["time_span"] = result.time_span
        data["status"] = "ready"
        data["candidates"] = [
            {
                "memory_id": m.id,
                "content": m.content,
                "metadata": m.metadata,
            }
            for m in result.candidates
        ]
        data["duplicates"] = [
            {
                "memory_a": d.memory_a.id,
                "memory_b": d.memory_b.id,
                "similarity": d.similarity,
                "suggestion": "这两条记忆高度重复，建议先合并再参与合成",
            }
            for d in result.duplicates
        ]
    elif result.status == "insufficient":
        data["status"] = "insufficient"
        data["message"] = result.message
    else:
        data["status"] = "error"
        data["message"] = result.message

    return json.dumps(data, ensure_ascii=False, indent=2)


def _output_markdown(result) -> str:
    lines = []

    if result.status == "error":
        lines.append(f"## Error\n\n{result.message}")
        return "\n".join(lines)

    if result.status == "insufficient":
        lines.append(f"## 知识合成候选包\n\n**主题**: {result.topic}\n\n")
        lines.append(f"**状态**: ⏳ 记忆不足\n\n{result.message}")
        return "\n".join(lines)

    lines.append("## 知识合成候选包\n")
    time_str = ""
    if result.time_span:
        time_str = (
            f" | **时间跨度**: {result.time_span['earliest'][:10]} ~ "
            f"{result.time_span['latest'][:10]}"
        )
    lines.append(
        f"**主题**: {result.topic}  \n"
        f"**候选记忆数**: {len(result.candidates)}{time_str}  \n"
        f"**状态**: [OK] 满足合成条件\n"
    )

    lines.append("### 候选记忆（按时间排序）\n")
    lines.append("| # | 时间 | 内容摘要 |")
    lines.append("|:---|:---|:---|")
    for idx, m in enumerate(result.candidates, start=1):
        ts = m.created_at[:10] if m.created_at else "—"
        lines.append(f"| {idx} | {ts} | {_content_preview(m.content)} |")

    if result.duplicates:
        lines.append("\n### 高度重复记忆\n")
        lines.append("| 记忆 A | 记忆 B | 相似度 |")
        lines.append("|:---|:---|:---|")
        for d in result.duplicates:
            lines.append(
                f"| {d.memory_a.id}: {_content_preview(d.memory_a.content, 30)} | "
                f"{d.memory_b.id}: {_content_preview(d.memory_b.content, 30)} | "
                f"{d.similarity} |"
            )

    lines.append(
        "\n> **合成建议**：请阅读以上记忆，执行以下步骤：\n"
        "> 1. 先合并高度重复的记忆对\n"
        "> 2. 提炼各条记忆的核心观点\n"
        "> 3. 发现观点间的层次关系（核心原则 → 具体模式 → 实践经验）\n"
        "> 4. 整合为一条结构化的知识总结，可用 Markdown 格式输出\n"
        "> 5. 将合成结果保存为新记忆，并通过 `open-mem add` 存入知识库"
    )

    return "\n".join(lines)


@app.command()
def main(
    topic: Optional[str] = typer.Option(
        None,
        "--topic",
        help="合成目标主题关键词（不指定则自动选择最大簇）",
    ),
    min_count: int = typer.Option(
        5,
        "--min-count",
        help="触发合成的最低记忆数阈值",
    ),
    search_k: int = typer.Option(
        30,
        "--search-k",
        help="搜索时返回的最大记忆数",
    ),
    relevance_threshold: float = typer.Option(
        0.0,
        "--relevance-threshold",
        help="open-mem 相关度阈值，过滤低于此分数的记忆（0.0-1.0，建议 0.3）",
    ),
    output: str = typer.Option(
        "json",
        "--output",
        help="输出格式：json 或 markdown",
    ),
    open_mem_path: str = typer.Option(
        "open-mem",
        "--open-mem-path",
        help="open-mem 可执行文件路径",
    ),
    json_flag: bool = typer.Option(
        False,
        "--json",
        help="强制 JSON 输出",
    ),
):
    result = synthesize(
        open_mem_path=open_mem_path,
        topic=topic,
        min_count=min_count,
        search_k=search_k,
        relevance_threshold=relevance_threshold,
    )

    use_json = json_flag or output == "json"
    if use_json:
        output_str = _output_json(result)
    else:
        output_str = _output_markdown(result)

    typer.echo(output_str)

    if result.status == "error":
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()

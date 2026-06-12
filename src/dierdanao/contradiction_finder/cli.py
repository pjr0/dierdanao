import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import typer

from .contradiction import fetch_memories, scan
from .dictionary import load_dictionary

app = typer.Typer(
    name="contradiction-finder",
    help="Scan open-mem memory bank for potential logical contradictions",
)


def _serialize(obj):
    if hasattr(obj, "__dict__"):
        return obj.__dict__
    return obj


def _content_preview(text: str, max_len: int = 50) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len].rstrip() + "..."


def _output_json(contradictions, total_memories, similarity_threshold, scan_time):
    data = {
        "scan_time": scan_time,
        "total_memories": total_memories,
        "similarity_threshold": similarity_threshold,
        "contradictions": [
            {
                "memory_a": {
                    "id": c.memory_a.id,
                    "content_preview": _content_preview(c.memory_a.content),
                    "keywords": c.memory_a.keywords,
                },
                "memory_b": {
                    "id": c.memory_b.id,
                    "content_preview": _content_preview(c.memory_b.content),
                    "keywords": c.memory_b.keywords,
                },
                "similarity": round(c.similarity, 2),
                "evidence": [
                    {"type": e.type, "detail": e.detail} for e in c.evidence
                ],
            }
            for c in contradictions
        ],
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def _output_markdown(contradictions, total_memories, similarity_threshold, scan_time):
    lines = [
        "## ⚠️ 潜在矛盾报告",
        "",
        f"**扫描时间**: {scan_time}  ",
        f"**总记忆数**: {total_memories} | **相似度阈值**: {similarity_threshold}",
        "",
    ]

    if not contradictions:
        lines.append("未发现潜在矛盾。")
    else:
        lines.append("### 发现的矛盾对")
        lines.append("")
        lines.append(
            "| # | 记忆 A | 记忆 B | 相似度 | 证据 |"
        )
        lines.append(
            "|:---|:---|:---|:---|:---|"
        )
        for idx, c in enumerate(contradictions, start=1):
            evidence_str = "; ".join(f"{e.type}：{e.detail}" for e in c.evidence)
            lines.append(
                f"| {idx} | {_content_preview(c.memory_a.content)} | "
                f"{_content_preview(c.memory_b.content)} | "
                f"{c.similarity:.2f} | {evidence_str} |"
            )
        lines.append("")
        lines.append(
            "> 💡 **提示**：以上为机器识别的潜在矛盾，"
            "请结合上下文判断它们是否构成真正的逻辑冲突，"
            "并考虑如何调和或记录为对立观点。"
        )

    return "\n".join(lines)


@app.command()
def main(
    similarity_threshold: float = typer.Option(
        0.75,
        "--similarity-threshold",
        help="语义相似度下限，只检测高于此值的对",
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
    dictionary: Optional[Path] = typer.Option(
        None,
        "--dictionary",
        help="自定义对立词库文件路径（JSON 格式）",
        exists=False,
    ),
    max_pairs: int = typer.Option(
        20,
        "--max-pairs",
        help="最大返回矛盾对数量",
    ),
    json_flag: bool = typer.Option(
        False,
        "--json",
        help="强制 JSON 输出",
    ),
):
    dict_data = None
    if dictionary is not None:
        try:
            dict_data = load_dictionary(dictionary)
        except FileNotFoundError as e:
            typer.echo(f"Error: {e}", err=True)
            raise typer.Exit(code=1)
    else:
        open_mem_env = os.environ.get("CONTRADICTION_DICTIONARY")
        if open_mem_env:
            dict_data = load_dictionary(Path(open_mem_env))

    try:
        memories = fetch_memories(open_mem_path)
    except RuntimeError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)

    contradictions = scan(
        memories,
        similarity_threshold=similarity_threshold,
        max_pairs=max_pairs,
        dictionary=dict_data,
    )

    scan_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    use_json = json_flag or output == "json"
    if use_json:
        result = _output_json(
            contradictions, len(memories), similarity_threshold, scan_time
        )
    else:
        result = _output_markdown(
            contradictions, len(memories), similarity_threshold, scan_time
        )

    typer.echo(result)


if __name__ == "__main__":
    app()

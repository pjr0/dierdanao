import json
from dataclasses import asdict
from datetime import datetime, timezone

import typer

from dierdanao.open_mem_client import OpenMemClient

from .engine import generate_hypotheses

app = typer.Typer()


def output_json(hypotheses: list[dict], topic: str | None):
    output = {
        "topic": topic or "（全库扫描）",
        "scan_time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_hypotheses": len(hypotheses),
        "hypotheses": [],
    }

    for h in hypotheses:
        entry = {
            "id": h["id"],
            "statement": h["statement"],
            "rule": h["rule"],
            "basis": h["basis"],
            "reasoning": h["reasoning"],
            "verifiability": h["verifiability"],
        }
        output["hypotheses"].append(entry)

    typer.echo(json.dumps(output, ensure_ascii=False, indent=2))


def output_markdown(hypotheses: list[dict], topic: str | None):
    typer.echo("## 💡 假设生成报告\n")
    typer.echo(f"**主题**: {topic or '（全库扫描）'}  ")
    typer.echo(f"**生成假设数**: {len(hypotheses)}\n")

    if not hypotheses:
        typer.echo("> 未生成满足条件的假设。请尝试调整参数（如降低 --novelty-threshold）。")
        return

    typer.echo("### 假设列表\n")
    typer.echo("| # | 假设 | 规则 | 依据 | 如何验证 |")
    typer.echo("|:---|:---|:---|:---|:---|")

    for i, h in enumerate(hypotheses, 1):
        statement = h.get("statement", "")
        rule = h.get("rule", "")
        basis_text = "; ".join(
            b.get("content_preview", "")[:30] for b in h.get("basis", [])
        )
        verifiability = h.get("verifiability", "")
        typer.echo(f"| {i} | {statement} | {rule} | {basis_text} | {verifiability} |")

    typer.echo("")
    typer.echo(
        "> 💡 **提示**：请对每条假设进行主观评估，选择最值得探索的 1-2 条，"
        "规划验证路径（搜索资料、实验、专家访谈等）。"
        "验证后可将结论通过 `open-mem add` 存入知识库。"
    )


@app.command()
def main(
    topic: str | None = typer.Option(None, "--topic", help="目标主题关键词，不指定则自动扫描全库"),
    rules: str | None = typer.Option(None, "--rules", help="启用的规则列表，逗号分隔（如：类比迁移,因果倒置）"),
    max_hypotheses: int = typer.Option(10, "--max-hypotheses", help="最大生成假设数"),
    search_k: int = typer.Option(15, "--search-k", help="搜索时返回的记忆数"),
    novelty_threshold: float = typer.Option(0.7, "--novelty-threshold", help="新颖度阈值，假设与已有记忆相似度低于此值才输出"),
    output: str = typer.Option("json", "--output", help="输出格式：json 或 markdown"),
    open_mem_path: str = typer.Option("open-mem", "--open-mem-path", help="open-mem 可执行文件路径"),
    json_flag: bool = typer.Option(False, "--json", help="强制 JSON 输出"),
):
    enabled_rules = None
    if rules:
        enabled_rules = [r.strip() for r in rules.split(",") if r.strip()]

    client = OpenMemClient(open_mem_path)

    if topic:
        mems = client.search(topic, search_k)
    else:
        mems = client.list_all()

    memories = [asdict(m) for m in mems]

    if not memories:
        typer.echo("Error: open-mem 中没有记忆。", err=True)
        raise typer.Exit(code=1)

    hypotheses = generate_hypotheses(
        memories=memories,
        topic=topic,
        enabled_rules=enabled_rules,
        max_hypotheses=max_hypotheses,
        novelty_threshold=novelty_threshold,
        search_k=search_k,
    )

    if json_flag or output == "json":
        output_json(hypotheses, topic)
    else:
        output_markdown(hypotheses, topic)


if __name__ == "__main__":
    app()

import json
import sys
import typer
from pathlib import Path
from dierdanao.open_mem.config import Settings, DEFAULT_DATA_DIR, DEFAULT_CONFIG_PATH
from dierdanao.open_mem.memory_engine import MemoryEngine, LockError

app = typer.Typer(
    name="open-mem",
    help="Universal local memory engine for persistent semantic memory",
    no_args_is_help=True,
)


def _get_engine(data_dir: str | None, config: str | None, verbose: bool = False) -> MemoryEngine:
    settings = Settings(
        data_dir=data_dir,
        config_path=config,
        verbose=verbose,
    )
    try:
        return MemoryEngine(settings)
    except LockError as e:
        typer.secho(f"✗ {e}", fg=typer.colors.RED, err=True)
        typer.secho("  提示：其他进程正在写入记忆库，请稍后重试", fg=typer.colors.YELLOW, err=True)
        raise typer.Exit(code=1)


def _output(result, use_json: bool):
    if use_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif isinstance(result, dict):
        status = result.get("status", "")
        if status == "success":
            typer.secho("✓", fg=typer.colors.GREEN, nl=False)
            print(f" {result.get('memory_id', '')}")
            if "content" in result:
                print(f"  内容: {result['content']}")
            if "summary" in result:
                print(f"  摘要: {result['summary']}")
            if "score" in result:
                print(f"  相似度: {result['score']}")
        elif status == "skipped":
            typer.secho("⏭", fg=typer.colors.YELLOW, nl=False)
            print(f" {result.get('reason', '')}")
            if result.get("memory_id"):
                print(f"  ID: {result['memory_id']}")
            if result.get("content"):
                print(f"  内容: {result['content']}")
        elif status == "not_found":
            typer.secho("✗", fg=typer.colors.RED, nl=False)
            print(" 记忆未找到")
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))
    elif isinstance(result, list):
        if not result:
            print("(无结果)")
            return
        for i, item in enumerate(result, 1):
            print(f"{i}. [{item['id']}] {item['content'][:60]}")
            if "score" in item:
                print(f"   相似度: {item['score']}")
            print(f"   创建时间: {item.get('created_at', '')}")
    elif isinstance(result, str):
        print(result)


@app.command()
def add(
    content: str = typer.Argument(..., help="记忆文本内容"),
    meta: str = typer.Option("{}", "--meta", help="元数据 JSON 字符串"),
    no_dedup: bool = typer.Option(False, "--no-dedup", help="跳过去重检查"),
    data_dir: str = typer.Option(None, "--data-dir", help="数据存储目录"),
    config: str = typer.Option(None, "--config", help="配置文件路径"),
    json_output: bool = typer.Option(False, "--json", help="JSON 格式输出"),
    verbose: bool = typer.Option(False, "--verbose", help="显示详细日志"),
):
    engine = _get_engine(data_dir, config, verbose=verbose)
    try:
        metadata = json.loads(meta)
    except json.JSONDecodeError:
        metadata = {}
    result = engine.add(content, metadata, skip_dedup=no_dedup)
    engine.close()
    _output(result, json_output)


@app.command()
def search(
    query: str = typer.Argument(..., help="查询文本"),
    top_k: int = typer.Option(5, "--top-k", help="返回数量"),
    data_dir: str = typer.Option(None, "--data-dir", help="数据存储目录"),
    config: str = typer.Option(None, "--config", help="配置文件路径"),
    json_output: bool = typer.Option(False, "--json", help="JSON 格式输出"),
    verbose: bool = typer.Option(False, "--verbose", help="显示详细日志"),
):
    engine = _get_engine(data_dir, config, verbose=verbose)
    results = engine.search(query, top_k)
    engine.close()
    _output(results, json_output)


@app.command()
def delete(
    memory_id: str = typer.Option(..., "--id", help="记忆 ID"),
    data_dir: str = typer.Option(None, "--data-dir", help="数据存储目录"),
    config: str = typer.Option(None, "--config", help="配置文件路径"),
    json_output: bool = typer.Option(False, "--json", help="JSON 格式输出"),
    verbose: bool = typer.Option(False, "--verbose", help="显示详细日志"),
):
    engine = _get_engine(data_dir, config, verbose=verbose)
    result = engine.delete(memory_id)
    engine.close()
    _output(result, json_output)


@app.command()
def update(
    memory_id: str = typer.Option(..., "--id", help="记忆 ID"),
    content: str = typer.Option(..., "--content", help="新内容"),
    data_dir: str = typer.Option(None, "--data-dir", help="数据存储目录"),
    config: str = typer.Option(None, "--config", help="配置文件路径"),
    json_output: bool = typer.Option(False, "--json", help="JSON 格式输出"),
    verbose: bool = typer.Option(False, "--verbose", help="显示详细日志"),
):
    engine = _get_engine(data_dir, config, verbose=verbose)
    result = engine.update(memory_id, content)
    engine.close()
    _output(result, json_output)


@app.command()
def compress(
    topic: str = typer.Option(..., "--topic", help="压缩主题"),
    keep_originals: bool = typer.Option(False, "--keep-originals", help="保留被压缩的原始记忆"),
    data_dir: str = typer.Option(None, "--data-dir", help="数据存储目录"),
    config: str = typer.Option(None, "--config", help="配置文件路径"),
    json_output: bool = typer.Option(False, "--json", help="JSON 格式输出"),
    verbose: bool = typer.Option(False, "--verbose", help="显示详细日志"),
):
    engine = _get_engine(data_dir, config, verbose=verbose)
    result = engine.compress(topic, keep_originals)
    engine.close()
    _output(result, json_output)


@app.command(name="list")
def list_memories(
    recent: int = typer.Option(10, "--recent", help="列出最近 N 条"),
    data_dir: str = typer.Option(None, "--data-dir", help="数据存储目录"),
    config: str = typer.Option(None, "--config", help="配置文件路径"),
    json_output: bool = typer.Option(False, "--json", help="JSON 格式输出"),
    verbose: bool = typer.Option(False, "--verbose", help="显示详细日志"),
):
    engine = _get_engine(data_dir, config, verbose=verbose)
    results = engine.list_memories(recent)
    engine.close()
    _output(results, json_output)


@app.command()
def reindex(
    data_dir: str = typer.Option(None, "--data-dir", help="数据存储目录"),
    config: str = typer.Option(None, "--config", help="配置文件路径"),
    json_output: bool = typer.Option(False, "--json", help="JSON 格式输出"),
    verbose: bool = typer.Option(False, "--verbose", help="显示详细日志"),
):
    """Rebuild the FAISS index from scratch using all SQLite memories.

    Use this when FAISS and SQLite are out of sync (e.g. after an
    embedding service crash during add).
    """
    engine = _get_engine(data_dir, config, verbose=verbose)
    result = engine.reindex()
    engine.close()
    _output(result, json_output)


@app.command()
def stats(
    data_dir: str = typer.Option(None, "--data-dir", help="数据存储目录"),
    config: str = typer.Option(None, "--config", help="配置文件路径"),
    json_output: bool = typer.Option(False, "--json", help="JSON 格式输出"),
    verbose: bool = typer.Option(False, "--verbose", help="显示详细日志"),
):
    engine = _get_engine(data_dir, config, verbose=verbose)
    result = engine.stats()
    engine.close()
    if json_output:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for k, v in result.items():
            print(f"  {k}: {v}")


@app.command()
def inspect(
    memory_id: str = typer.Option(..., "--id", help="记忆 ID"),
    data_dir: str = typer.Option(None, "--data-dir", help="数据存储目录"),
    config: str = typer.Option(None, "--config", help="配置文件路径"),
    json_output: bool = typer.Option(False, "--json", help="JSON 格式输出"),
    verbose: bool = typer.Option(False, "--verbose", help="显示详细日志"),
):
    engine = _get_engine(data_dir, config, verbose=verbose)
    result = engine.inspect(memory_id)
    engine.close()
    if json_output:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        _print_inspect(result)


def _print_inspect(result: dict, indent: int = 0):
    prefix = "  " * indent
    if result.get("status") == "not_found":
        print(f"{prefix}✗ 记忆未找到: {result['memory_id']}")
        return
    tag = "[压缩]" if result.get("is_compressed") else "[原始]"
    print(f"{prefix}{tag} [{result['id']}] {result['content'][:80]}")
    print(f"{prefix}   创建时间: {result['created_at']}")
    if result.get("depth"):
        print(f"{prefix}   压缩深度: {result['depth']}")
    if result.get("topic"):
        print(f"{prefix}   压缩主题: {result['topic']}")
    sources = result.get("sources")
    if sources:
        print(f"{prefix}   └─ 来源记忆 ({len(sources)} 条):")
        for s in sources:
            _print_inspect(s, indent + 2)

    return result


@app.command()
def init(
    data_dir: str = typer.Option(None, "--data-dir", help="数据存储目录"),
    config: str = typer.Option(None, "--config", help="配置文件路径"),
    json_output: bool = typer.Option(False, "--json", help="JSON 格式输出"),
    verbose: bool = typer.Option(False, "--verbose", help="显示详细日志"),
    write_config: bool = typer.Option(False, "--write-config", help="将 Embedding 配置写入配置文件"),
    no_api_key: bool = typer.Option(False, "--no-api-key", help="与 --write-config 配合，跳过写入 api_key"),
):
    engine = _get_engine(data_dir, config, verbose=verbose)
    if write_config:
        engine.settings.write_embedding_config(no_api_key=no_api_key)
    result = {
        "status": "success",
        "data_dir": str(engine.settings.data_dir),
        "dimension": engine.dim,
    }
    engine.close()
    _output(result, json_output)

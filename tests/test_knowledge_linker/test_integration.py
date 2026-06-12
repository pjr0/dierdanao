import json
from unittest.mock import patch

from typer.testing import CliRunner

from dierdanao.knowledge_linker import cli

runner = CliRunner()

MOCK_RESULTS = [
    {"id": "mem_x", "content": "test", "score": 0.9, "metadata": {}},
    {"id": "mem_y", "content": "other", "score": 0.7, "metadata": {"source": "note"}},
]


def test_routes_matches_or_results_field():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", return_value=[{"id": "mem_x", "content": "test", "score": 0.9, "metadata": {}}]):
        result = runner.invoke(cli.app, ["测试"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert len(data["matches"]) == 1
    assert data["matches"][0]["memory_id"] == "mem_x"


def test_no_relation_or_reason_fields():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", return_value=[{"id": "mem_x", "content": "test content", "score": 0.9, "metadata": {}}]):
        result = runner.invoke(cli.app, ["测试", "--include-metadata"])

    data = json.loads(result.stdout)
    match = data["matches"][0]
    assert "memory_id" in match
    assert "content" in match
    assert "similarity" in match
    assert "strength" in match
    assert "relation" not in match
    assert "reason" not in match


def test_open_mem_client_call():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", return_value=[]) as mock_search:
        runner.invoke(cli.app, ["测试文本", "--top-k", "5", "--open-mem-path", "open-mem"])

    mock_search.assert_called_once()
    args, _ = mock_search.call_args
    assert args[0] == "测试文本"  # content
    assert args[1] == 5  # top_k


# LINK-003
def test_output_markdown_no_analysis():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", return_value=[{"id": "mem_x", "content": "test", "score": 0.9, "metadata": {}}]):
        result = runner.invoke(cli.app, ["测试", "--output", "markdown"])

    assert result.exit_code == 0
    assert "关系是" not in result.stdout
    assert "关系为" not in result.stdout
    assert "🟢 强" in result.stdout
    assert "提示" in result.stdout

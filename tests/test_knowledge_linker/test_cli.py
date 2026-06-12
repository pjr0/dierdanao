import json
from unittest.mock import patch

from typer.testing import CliRunner

from dierdanao.knowledge_linker import cli

runner = CliRunner()

# Mock return data in the dict format the tests use to simulate OpenMemClient.search
MOCK_MATCHES = [
    {
        "id": "mem_abc123",
        "content": "微服务架构中，每个服务有自己独立的数据库",
        "score": 0.87,
        "metadata": {"source": "obsidian/微服务.md", "title": "微服务数据库设计"},
    },
    {
        "id": "mem_def456",
        "content": "分布式事务的 Saga 模式适合最终一致性场景",
        "score": 0.73,
        "metadata": {"source": "obsidian/saga.md", "title": "分布式事务 Saga"},
    },
    {
        "id": "mem_low789",
        "content": "一些不相关的内容",
        "score": 0.45,
        "metadata": {},
    },
]


# LINK-001
def test_normal_query_json():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", return_value=MOCK_MATCHES):
        result = runner.invoke(cli.app, ["测试文本"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["source"] == "测试文本"
    assert "query_time" in data
    assert data["threshold"] == 0.65
    assert data["fuzzy_threshold"] == 0.80
    assert len(data["matches"]) == 2
    assert data["matches"][0]["memory_id"] == "mem_abc123"
    assert data["matches"][0]["similarity"] == 0.87
    assert data["matches"][0]["strength"] == "strong"
    assert data["matches"][1]["strength"] == "weak"
    assert "metadata" not in data["matches"][0]


# LINK-002
def test_threshold_filter():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", return_value=MOCK_MATCHES):
        result = runner.invoke(cli.app, ["测试文本", "--threshold", "0.8"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert len(data["matches"]) == 1
    assert data["matches"][0]["memory_id"] == "mem_abc123"
    assert data["matches"][0]["similarity"] == 0.87


# LINK-002
def test_high_threshold_no_results():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", return_value=MOCK_MATCHES):
        result = runner.invoke(cli.app, ["测试文本", "--threshold", "0.95"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["matches"] == []


# LINK-003
def test_output_markdown():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", return_value=MOCK_MATCHES):
        result = runner.invoke(cli.app, ["测试文本", "--output", "markdown"])

    assert result.exit_code == 0
    assert "## 🔍 相关记忆查询" in result.stdout
    assert "**查询内容**: 测试文本" in result.stdout
    assert "| 相关性 | 记忆 ID | 内容摘要 |" in result.stdout
    assert "0.87" in result.stdout
    assert "mem_abc123" in result.stdout
    assert "🟢 强" in result.stdout
    assert "🟡 弱" in result.stdout
    assert "提示" in result.stdout


def test_markdown_with_metadata():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", return_value=MOCK_MATCHES[:1]):
        result = runner.invoke(cli.app, ["测试文本", "--output", "markdown", "--include-metadata"])

    assert result.exit_code == 0
    assert "| 相关性 | 记忆 ID | 内容摘要 | 元数据 |" in result.stdout
    assert "obsidian/微服务.md" in result.stdout


def test_json_with_metadata():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", return_value=MOCK_MATCHES[:1]):
        result = runner.invoke(cli.app, ["测试文本", "--include-metadata"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert "metadata" in data["matches"][0]
    assert data["matches"][0]["metadata"]["title"] == "微服务数据库设计"


def test_strength_field_in_json():
    """Verify strength field is present and correct in JSON output."""
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", return_value=MOCK_MATCHES):
        result = runner.invoke(cli.app, ["测试文本"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert len(data["matches"]) == 2
    assert data["matches"][0]["strength"] == "strong"  # 0.87 >= 0.80
    assert data["matches"][1]["strength"] == "weak"  # 0.73 < 0.80


def test_fuzzy_threshold_custom():
    """Test custom --fuzzy-threshold produces correct strength labels."""
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", return_value=MOCK_MATCHES):
        # fuzzy_threshold=0.70 means both 0.87 and 0.73 are "strong"
        result = runner.invoke(cli.app, ["测试文本", "--fuzzy-threshold", "0.70"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["fuzzy_threshold"] == 0.70
    assert data["matches"][0]["strength"] == "strong"
    assert data["matches"][1]["strength"] == "strong"

    # fuzzy_threshold=0.90 means both are "weak"
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", return_value=MOCK_MATCHES):
        result = runner.invoke(cli.app, ["测试文本", "--fuzzy-threshold", "0.90"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["fuzzy_threshold"] == 0.90
    assert data["matches"][0]["strength"] == "weak"
    assert data["matches"][1]["strength"] == "weak"


# LINK-005
def test_empty_results():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", return_value=[]):
        result = runner.invoke(cli.app, ["测试文本"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["matches"] == []


# LINK-004
def test_search_error():
    """Test that OpenMemClient errors are handled gracefully."""
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", side_effect=RuntimeError("connection refused")):
        result = runner.invoke(cli.app, ["测试文本"])

    assert result.exit_code == 1
    assert "Error" in result.stderr


def test_custom_open_mem_path():
    """Test that --open-mem-path is still accepted (backward compatible)."""
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", return_value=MOCK_MATCHES[:1]):
        result = runner.invoke(cli.app, ["测试文本", "--open-mem-path", "/custom/path"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert len(data["matches"]) == 1


# LINK-004
def test_open_mem_search_error():
    """When open-mem search fails with an error, CLI returns proper error."""
    with patch("dierdanao.open_mem_client.client.OpenMemClient.search", side_effect=RuntimeError("open-mem command failed")):
        result = runner.invoke(cli.app, ["测试文本"])

    assert result.exit_code != 0

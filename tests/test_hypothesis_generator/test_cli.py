import json
from unittest.mock import patch

from typer.testing import CliRunner
from dierdanao.open_mem_client.models import Memory

from dierdanao.hypothesis_generator import cli

runner = CliRunner()

SAMPLE_MEMORY_DICTS = [
    {"id": "mem_1", "content": "微服务架构 数据库拆分 服务发现", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
    {"id": "mem_2", "content": "Kubernetes 容器编排 自动扩缩容", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
    {"id": "mem_3", "content": "分布式事务 Saga 最终一致性", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
    {"id": "mem_4", "content": "单体应用 共享数据库 跨表 JOIN", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
    {"id": "mem_5", "content": "微服务通信 gRPC 消息队列", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
]


def sample_memories():
    return [Memory(**d) for d in SAMPLE_MEMORY_DICTS]


def test_normal_scan_json():
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.list_all.return_value = sample_memories()
        result = runner.invoke(cli.app, [])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert "topic" in data
    assert "scan_time" in data
    assert "total_hypotheses" in data
    assert "hypotheses" in data
    assert isinstance(data["hypotheses"], list)


# HYPO-006
def test_output_markdown():
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.list_all.return_value = sample_memories()
        result = runner.invoke(cli.app, ["--output", "markdown"])

    assert result.exit_code == 0
    assert "假设生成报告" in result.stdout
    assert "假设生成报告" in result.stdout
    assert "假设列表" in result.stdout
    assert "如何验证" in result.stdout


def test_topic_option():
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.search.return_value = sample_memories()
        runner.invoke(cli.app, ["--topic", "微服务"])

    mock_instance.search.assert_called_once_with("微服务", 15)


# HYPO-003
def test_rules_filter():
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.list_all.return_value = sample_memories()
        result = runner.invoke(cli.app, ["--rules", "类比迁移,因果倒置"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    for h in data["hypotheses"]:
        assert h["rule"] in ("类比迁移", "因果倒置")


def test_max_hypotheses():
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.list_all.return_value = sample_memories()
        result = runner.invoke(cli.app, ["--max-hypotheses", "2"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["total_hypotheses"] <= 2


# HYPO-005
def test_empty_memory_list():
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.list_all.return_value = []
        result = runner.invoke(cli.app, [])

    assert result.exit_code == 1
    assert "没有记忆" in result.stderr


def test_each_hypothesis_has_required_fields():
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.list_all.return_value = sample_memories()
        result = runner.invoke(cli.app, [])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    for h in data["hypotheses"]:
        assert "id" in h
        assert "statement" in h
        assert "rule" in h
        assert "basis" in h
        assert "reasoning" in h
        assert "verifiability" in h
        assert isinstance(h["basis"], list)


def test_json_flag():
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.list_all.return_value = sample_memories()
        result = runner.invoke(cli.app, ["--json"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert "hypotheses" in data


# HYPO-007
def test_open_mem_not_found():
    """When open-mem binary is not available, exit with error."""
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient", side_effect=FileNotFoundError("open-mem not found")):
        result = runner.invoke(cli.app, ["--json"])

    assert result.exit_code != 0


def test_search_k_parameter():
    """--search-k limits the number of memories retrieved for analysis."""
    sample = sample_memories()
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.list_all.return_value = sample
        result = runner.invoke(cli.app, ["--search-k", "3", "--json"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert "hypotheses" in data

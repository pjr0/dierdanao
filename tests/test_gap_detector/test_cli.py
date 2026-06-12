import json
from unittest.mock import patch

from typer.testing import CliRunner
from dierdanao.open_mem_client import Memory

from dierdanao.gap_detector import cli

runner = CliRunner()

SAMPLE_MEMORIES = [
    Memory(id="mem_1", content="微服务架构中每个服务有自己独立的数据库"),
    Memory(id="mem_2", content="Kubernetes 是容器编排的事实标准支持自动扩缩容"),
    Memory(id="mem_3", content="分布式事务的 Saga 模式适合最终一致性场景"),
    Memory(id="mem_4", content="单体应用共享同一个数据库跨表 JOIN 很方便"),
    Memory(id="mem_5", content="微服务通信使用 gRPC 或消息队列"),
]


def test_normal_scan_json():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.list_all", return_value=SAMPLE_MEMORIES):
        result = runner.invoke(cli.app, [])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert "scan_time" in data
    assert "total_memories" in data
    assert "num_clusters" in data
    assert "gaps" in data
    assert "cluster_summary" in data
    assert data["total_memories"] == 5


def test_output_markdown():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.list_all", return_value=SAMPLE_MEMORIES):
        result = runner.invoke(cli.app, ["--output", "markdown"])

    assert result.exit_code == 0
    assert "🕳️" in result.stdout
    assert "知识空白扫描报告" in result.stdout
    assert "总记忆数" in result.stdout
    assert "主题分布" in result.stdout
    assert "提示" in result.stdout


def test_empty_memory_list():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.list_all", return_value=[]):
        result = runner.invoke(cli.app, [])

    assert result.exit_code == 1
    assert "没有记忆" in result.stderr


def test_custom_clusters_param():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.list_all", return_value=SAMPLE_MEMORIES):
        result = runner.invoke(cli.app, ["--clusters", "3"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["num_clusters"] == 3


def test_cluster_summary_items():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.list_all", return_value=SAMPLE_MEMORIES):
        result = runner.invoke(cli.app, ["--clusters", "2"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert len(data["cluster_summary"]) == 2
    for cs in data["cluster_summary"]:
        assert "cluster_id" in cs
        assert "keywords" in cs
        assert "size" in cs
        assert "density" in cs


def test_gaps_no_llm_analysis():
    with patch("dierdanao.open_mem_client.client.OpenMemClient.list_all", return_value=SAMPLE_MEMORIES):
        result = runner.invoke(cli.app, ["--clusters", "2", "--min-cluster-size", "5"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    for g in data["gaps"]:
        assert "type" in g
        assert "evidence" in g

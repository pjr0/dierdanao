import json
from unittest.mock import patch, MagicMock

from typer.testing import CliRunner
from dierdanao.open_mem_client import Memory, OpenMemClient

from dierdanao.gap_detector import cli

runner = CliRunner()


def test_end_to_end_with_mocked_open_mem():
    memories = [
        Memory(id="mem_1", content="微服务架构 数据库拆分 服务发现 网关"),
        Memory(id="mem_2", content="微服务通信 gRPC 消息队列 事件驱动"),
        Memory(id="mem_3", content="Kubernetes 容器编排 自动扩缩容 服务网格"),
        Memory(id="mem_4", content="K8s 部署 配置管理 灰度发布"),
        Memory(id="mem_5", content="分布式事务 Saga 最终一致性 补偿"),
        Memory(id="mem_6", content="分布式系统 CAP 定理 共识算法"),
        Memory(id="mem_7", content="容器安全 镜像扫描 漏洞检测"),
        Memory(id="mem_8", content="WebAssembly 浏览器性能 边缘计算"),
    ]
    with patch("dierdanao.open_mem_client.client.OpenMemClient.list_all", return_value=memories):
        result = runner.invoke(cli.app, ["--clusters", "3", "--min-cluster-size", "3"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["total_memories"] == 8
    assert data["num_clusters"] == 3
    assert isinstance(data["gaps"], list)
    assert isinstance(data["cluster_summary"], list)
    assert len(data["cluster_summary"]) == 3


def test_custom_open_mem_path():
    with patch.object(OpenMemClient, "list_all", return_value=[]) as mock_list_all:
        with patch("dierdanao.gap_detector.cli.OpenMemClient", wraps=OpenMemClient) as mock_client:
            runner.invoke(cli.app, ["--open-mem-path", "/custom/path/open-mem"])

    mock_client.assert_called_once_with("/custom/path/open-mem")

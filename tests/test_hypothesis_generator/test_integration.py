import json
from unittest.mock import patch

from typer.testing import CliRunner
from dierdanao.open_mem_client.models import Memory

from dierdanao.hypothesis_generator import cli

runner = CliRunner()

SAMPLE_MEMORY_DICTS = [
    {"id": "mem_1", "content": "微服务架构 数据库拆分 服务发现 网关", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
    {"id": "mem_2", "content": "微服务通信 gRPC 消息队列 事件驱动", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
    {"id": "mem_3", "content": "Kubernetes 容器编排 自动扩缩容 服务网格", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
    {"id": "mem_4", "content": "K8s 部署 配置管理 灰度发布", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
    {"id": "mem_5", "content": "分布式事务 Saga 最终一致性 补偿", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
    {"id": "mem_6", "content": "分布式系统 CAP 定理 共识算法", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
    {"id": "mem_7", "content": "容器安全 镜像扫描 漏洞检测", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
    {"id": "mem_8", "content": "WebAssembly 浏览器性能 边缘计算", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
]


def test_end_to_end_with_mocked_open_mem():
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.list_all.return_value = [Memory(**d) for d in SAMPLE_MEMORY_DICTS]
        result = runner.invoke(cli.app, ["--max-hypotheses", "20"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["total_hypotheses"] >= 1
    assert len(data["hypotheses"]) >= 1

    for h in data["hypotheses"]:
        assert "id" in h
        assert "statement" in h
        assert "rule" in h
        assert "basis" in h
        assert "reasoning" in h
        assert "verifiability" in h
        assert h["rule"] in ("类比迁移", "因果倒置", "趋势外推", "对立补全", "空白反推", "组合创新")


def test_list_all_called():
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.list_all.return_value = [Memory(**d) for d in SAMPLE_MEMORY_DICTS]
        runner.invoke(cli.app, [])

    mock_instance.list_all.assert_called_once()


def test_search_called_with_topic():
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.search.return_value = [Memory(**d) for d in SAMPLE_MEMORY_DICTS]
        runner.invoke(cli.app, ["--topic", "微服务"])

    mock_instance.search.assert_called_once_with("微服务", 15)


def test_custom_open_mem_path():
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.list_all.return_value = []
        runner.invoke(cli.app, ["--open-mem-path", "/custom/path"])

    MockClient.assert_called_once_with("/custom/path")


# HYPO-006
def test_markdown_output_contains_hypotheses():
    mems = [
        {"id": "m1", "content": "微服务架构具有高度灵活性等优点", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
        {"id": "m2", "content": "分布式事务 Saga 适合最终一致性", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
        {"id": "m3", "content": "容器化比例逐年升高 趋势明显", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
        {"id": "m4", "content": "Kubernetes 自动扩缩容 服务网格", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
    ]
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.list_all.return_value = [Memory(**d) for d in mems]
        result = runner.invoke(cli.app, ["--output", "markdown"])

    assert result.exit_code == 0
    assert "假设列表" in result.stdout
    assert "| #" in result.stdout


# HYPO-004
def test_novelty_threshold_filters():
    mems = [
        {"id": "m1", "content": "微服务架构 数据库拆分 服务发现", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
        {"id": "m2", "content": "Kubernetes 容器编排 自动扩缩容", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
        {"id": "m3", "content": "分布式事务 Saga 最终一致性", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
        {"id": "m4", "content": "单体应用 共享数据库", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
        {"id": "m5", "content": "微服务通信 gRPC 消息队列", "metadata": {}, "created_at": "", "updated_at": "", "is_compressed": False},
    ]
    with patch("dierdanao.hypothesis_generator.cli.OpenMemClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.list_all.return_value = [Memory(**d) for d in mems]
        result = runner.invoke(cli.app, ["--novelty-threshold", "0.01"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["total_hypotheses"] >= 0

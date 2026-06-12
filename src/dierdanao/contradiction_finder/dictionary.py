import json
from pathlib import Path
from typing import Optional

DEFAULT_DICTIONARY = {
    "对立概念": [
        ["单体", "微服务"],
        ["共享数据库", "独立数据库"],
        ["最终一致性", "强一致性"],
        ["同步", "异步"],
        ["赞成", "反对"],
        ["优点", "缺点"],
        ["应该", "不应该"],
    ],
    "否定模式词": [
        "不是", "错误", "不应", "避免", "摒弃", "不要", "没有", "并非",
    ],
}


def load_dictionary(path: Optional[Path] = None) -> dict:
    if path is None:
        return DEFAULT_DICTIONARY
    if not path.exists():
        raise FileNotFoundError(f"Dictionary file not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

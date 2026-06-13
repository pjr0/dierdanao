import json
import os
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

import requests
from packaging.version import Version

PYPI_URL = "https://pypi.org/pypi/dierdanao/json"
THROTTLE_SECONDS = 86400  # 24 hours
ENV_DISABLE = "DIERDANAO_NO_UPDATE_CHECK"


def get_cache_file() -> Path:
    return Path.home() / ".cache" / "dierdanao" / "update-state.json"


def get_cache_dir() -> Path:
    return Path.home() / ".cache" / "dierdanao"


@dataclass
class UpdateState:
    last_check: float = 0.0
    current_version: str = ""
    latest_version: str = ""
    notified: bool = False


def read_cache() -> UpdateState:
    try:
        data = json.loads(get_cache_file().read_text())
        return UpdateState(**data)
    except (FileNotFoundError, json.JSONDecodeError, TypeError):
        return UpdateState()


def write_cache(state: UpdateState) -> None:
    get_cache_dir().mkdir(parents=True, exist_ok=True)
    get_cache_file().write_text(json.dumps(asdict(state), indent=2))


def is_update_check_disabled() -> bool:
    return os.environ.get(ENV_DISABLE) == "1"


def should_check(state: UpdateState) -> bool:
    if state.last_check == 0.0:
        return True
    return (time.time() - state.last_check) > THROTTLE_SECONDS


def _fetch_pypi_version() -> Optional[str]:
    try:
        resp = requests.get(PYPI_URL, timeout=5)
        if resp.status_code != 200:
            return None
        data = resp.json()
        return str(data["info"]["version"])
    except (requests.RequestException, KeyError, ValueError):
        return None


def check_for_update(current_version: str) -> Optional[str]:
    state = read_cache()

    if not should_check(state):
        return None

    latest = _fetch_pypi_version()
    if latest is None:
        return None

    try:
        if Version(latest) <= Version(current_version):
            state.last_check = time.time()
            write_cache(state)
            return None
    except ValueError:
        return None

    if latest != state.latest_version:
        state.notified = False
    state.last_check = time.time()
    state.current_version = current_version
    state.latest_version = latest
    write_cache(state)

    return latest

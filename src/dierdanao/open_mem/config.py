import os
import sys
import logging
import logging.handlers
import yaml
from pathlib import Path

DEFAULT_DATA_DIR = Path.home() / ".open-mem" / "data"
DEFAULT_CONFIG_PATH = Path.home() / ".open-mem" / "config.yaml"

_LOG_DIR_NAME = "logs"
_LOG_FILE_NAME = "open-mem.log"
_LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
_LOG_MAX_BYTES = 1048576  # 1 MB
_LOG_BACKUP_COUNT = 3


def setup_logging(verbose: bool = False, log_dir: Path | None = None) -> None:
    """Configure the open_mem module logger once.

    When *log_dir* is provided a RotatingFileHandler is set up there.
    On failure (unwritable dir, etc.) a StreamHandler to stderr is used
    at WARNING level so the user still sees important messages.

    *verbose* controls the root level: True → DEBUG, False → WARNING.
    Has no effect after the first call in the same process (singleton guard).
    """
    logger = logging.getLogger("open_mem")
    if logger.handlers:
        return  # already configured

    level = logging.DEBUG if verbose else logging.INFO
    logger.setLevel(level)

    handler: logging.Handler
    if log_dir is not None:
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            handler = logging.handlers.RotatingFileHandler(
                log_dir / _LOG_FILE_NAME,
                maxBytes=_LOG_MAX_BYTES,
                backupCount=_LOG_BACKUP_COUNT,
            )
        except OSError:
            handler = logging.StreamHandler(sys.stderr)
            handler.setLevel(logging.WARNING)
    else:
        handler = logging.StreamHandler(sys.stderr)
        handler.setLevel(level)

    handler.setFormatter(logging.Formatter(_LOG_FORMAT))
    logger.addHandler(handler)


def project_data_dir() -> Path | None:
    """Detect project-local data directory.

    Resolution order:
    1. OPENMEM_DATA_DIR env var (explicit override)
    2. Project-local `.open-mem/` directory found by walking up from cwd

    Returns None if neither is set/found — caller falls back to DEFAULT_DATA_DIR.
    """
    env_dir = os.getenv("OPENMEM_DATA_DIR")
    if env_dir:
        return Path(env_dir)

    # Walk up from cwd looking for a `.open-mem/` directory
    cwd = Path.cwd()
    for parent in [cwd] + list(cwd.parents):
        candidate = parent / ".open-mem"
        if candidate.is_dir():
            return candidate.resolve()

    return None


class Settings:
    def __init__(self, data_dir: str | None = None, config_path: str | None = None, verbose: bool = False):
        detected = project_data_dir()
        self.data_dir = Path(data_dir or detected or DEFAULT_DATA_DIR)
        self.config_path = Path(config_path or os.getenv("OPENMEM_CONFIG_PATH", DEFAULT_CONFIG_PATH))
        self.verbose = verbose or os.getenv("OPENMEM_VERBOSE", "").lower() == "true"
        self._config: dict = {}

        if self.config_path.exists():
            with open(self.config_path) as f:
                self._config = yaml.safe_load(f) or {}

    def _get(self, *keys: str, default: str = "") -> str:
        val = self._config
        for k in keys:
            if isinstance(val, dict):
                val = val.get(k, {})
            else:
                return default
        return str(val) if not isinstance(val, (dict, list)) else default

    @property
    def embedding_model(self) -> str:
        return os.getenv("OPENMEM_EMBEDDING_MODEL") or self._get("embedding", "model", default="default")

    @property
    def embedding_api_key(self) -> str:
        return os.getenv("OPENMEM_EMBEDDING_API_KEY") or self._get("embedding", "api_key", default="sk-noop")

    @property
    def embedding_base_url(self) -> str:
        return os.getenv("OPENMEM_EMBEDDING_BASE_URL") or self._get("embedding", "base_url", default="http://localhost:8080/v1")

    @property
    def compression_threshold(self) -> int:
        return int(os.getenv("OPENMEM_COMPRESSION_THRESHOLD") or self._get("memory", "compression_threshold", default="50"))

    @property
    def dedup_threshold(self) -> float:
        return float(os.getenv("OPENMEM_DEDUP_THRESHOLD") or self._get("memory", "dedup_threshold", default="0.92"))

    @property
    def dedup_strategy(self) -> str:
        return os.getenv("OPENMEM_DEDUP_STRATEGY") or self._get("memory", "dedup_strategy", default="merge")

    @property
    def enable_time_decay(self) -> bool:
        val = os.getenv("OPENMEM_ENABLE_TIME_DECAY") or self._get("time_decay", "enabled", default="false")
        return val.lower() == "true"

    @property
    def decay_alpha(self) -> float:
        return float(os.getenv("OPENMEM_DECAY_ALPHA") or self._get("time_decay", "alpha", default="0.3"))

    @property
    def decay_beta(self) -> float:
        return float(os.getenv("OPENMEM_DECAY_BETA") or self._get("time_decay", "beta", default="0.02"))

    def ensure_dirs(self):
        self.data_dir.mkdir(parents=True, exist_ok=True)
        (self.data_dir / _LOG_DIR_NAME).mkdir(parents=True, exist_ok=True)

    def write_embedding_config(self, no_api_key: bool = False) -> None:
        """将当前 embedding 配置合并写入 config.yaml。

        Args:
            no_api_key: True 时跳过 api_key 字段（用户拒绝保存敏感字段时使用）。
        """
        config: dict = {}
        if self.config_path.exists():
            with open(self.config_path) as f:
                config = yaml.safe_load(f) or {}

        config.setdefault("embedding", {})
        config["embedding"]["base_url"] = self.embedding_base_url
        config["embedding"]["model"] = self.embedding_model
        if no_api_key:
            config["embedding"].pop("api_key", None)
        else:
            config["embedding"]["api_key"] = self.embedding_api_key

        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, "w") as f:
            yaml.dump(config, f)

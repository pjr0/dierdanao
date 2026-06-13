import json
import os
import time
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import requests
from typer.testing import CliRunner

from dierdanao.cli.main import app
from dierdanao.cli.update_cache import (
    ENV_DISABLE,
    UpdateState,
    check_for_update,
    get_cache_dir,
    get_cache_file,
    is_update_check_disabled,
    read_cache,
    write_cache,
)

runner = CliRunner()


# ---------------------------------------------------------------------------
# Cache helpers
# ---------------------------------------------------------------------------

def test_cache_read_write(monkeypatch):
    """Cache round-trip: write then read yields same data."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        state = UpdateState(
            last_check=1000.0,
            current_version="1.0.0",
            latest_version="1.1.0",
            notified=False,
        )
        write_cache(state)
        loaded = read_cache()
        assert loaded.last_check == 1000.0
        assert loaded.current_version == "1.0.0"
        assert loaded.latest_version == "1.1.0"
        assert loaded.notified is False


def test_cache_read_empty(monkeypatch):
    """Reading non-existent cache returns default state."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        state = read_cache()
        assert state.last_check == 0.0
        assert state.current_version == ""
        assert state.latest_version == ""
        assert state.notified is False


def test_cache_corrupt_handled(monkeypatch):
    """Corrupt cache file returns default state without crash."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        get_cache_dir().mkdir(parents=True, exist_ok=True)
        get_cache_file().write_text("{invalid json")
        state = read_cache()
        assert state.last_check == 0.0


def test_cache_missing_notified_defaults_false(monkeypatch):
    """Fresh cache has notified=False — first check will notify."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        state = read_cache()
        assert state.notified is False


# ---------------------------------------------------------------------------
# is_update_check_disabled / env var
# ---------------------------------------------------------------------------
# CLI-024

def test_disable_via_env_var():
    """CLI-024: DIERDANAO_NO_UPDATE_CHECK=1 disables auto check."""
    with patch.dict(os.environ, {ENV_DISABLE: "1"}, clear=True):
        assert is_update_check_disabled() is True


def test_disable_env_var_not_set():
    """DIERDANAO_NO_UPDATE_CHECK not set → enabled."""
    with patch.dict(os.environ, {}, clear=True):
        assert is_update_check_disabled() is False


def test_disable_env_var_empty():
    """DIERDANAO_NO_UPDATE_CHECK='' → enabled (only '1' disables)."""
    with patch.dict(os.environ, {ENV_DISABLE: ""}, clear=True):
        assert is_update_check_disabled() is False


# ---------------------------------------------------------------------------
# check_for_update
# ---------------------------------------------------------------------------
# CLI-025

def test_pypi_unreachable_skips(monkeypatch):
    """CLI-025: PyPI API unreachable → returns None silently."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        monkeypatch.setattr("time.time", lambda: 9999999999.0)

        def _raise(_url, timeout=5):
            raise requests.ConnectionError("Network error")

        monkeypatch.setattr("requests.get", _raise)
        result = check_for_update("1.0.0")
        assert result is None


def test_pypi_returns_newer_version(monkeypatch):
    """When PyPI has a newer version, returns it."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        monkeypatch.setattr("time.time", lambda: 9999999999.0)

        def _mock_get(_url, timeout=5):
            resp = Mock()
            resp.status_code = 200
            resp.json.return_value = {"info": {"version": "2.0.0"}}
            return resp

        monkeypatch.setattr("requests.get", _mock_get)
        result = check_for_update("1.0.0")
        assert result == "2.0.0"


def test_pypi_already_latest(monkeypatch):
    """When local version equals PyPI latest → returns None."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        monkeypatch.setattr("time.time", lambda: 9999999999.0)

        def _mock_get(_url, timeout=5):
            resp = Mock()
            resp.status_code = 200
            resp.json.return_value = {"info": {"version": "1.0.0"}}
            return resp

        monkeypatch.setattr("requests.get", _mock_get)
        result = check_for_update("1.0.0")
        assert result is None


def test_pypi_non_200_skips(monkeypatch):
    """Non-200 response from PyPI → returns None."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        monkeypatch.setattr("time.time", lambda: 9999999999.0)

        def _mock_get(_url, timeout=5):
            resp = Mock()
            resp.status_code = 500
            return resp

        monkeypatch.setattr("requests.get", _mock_get)
        result = check_for_update("1.0.0")
        assert result is None


def test_throttle_skips_recent_check(monkeypatch):
    """CLI-020: Cache within 24h skips PyPI query."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        now = 1000000.0
        monkeypatch.setattr("time.time", lambda: now)
        state = UpdateState(last_check=now - 3600)  # 1 hour ago
        write_cache(state)

        calls = []

        def _mock_get(_url, timeout=5):
            calls.append(True)
            resp = Mock()
            resp.status_code = 200
            resp.json.return_value = {"info": {"version": "2.0.0"}}
            return resp

        monkeypatch.setattr("requests.get", _mock_get)
        result = check_for_update("1.0.0")
        assert result is None  # Throttled → no check
        assert len(calls) == 0  # PyPI was not called


def test_throttle_expired_checks(monkeypatch):
    """Cache older than 24h triggers PyPI query."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        now = 1000000.0
        monkeypatch.setattr("time.time", lambda: now)
        state = UpdateState(last_check=now - 90000)  # 25 hours ago
        write_cache(state)

        def _mock_get(_url, timeout=5):
            resp = Mock()
            resp.status_code = 200
            resp.json.return_value = {"info": {"version": "2.0.0"}}
            return resp

        monkeypatch.setattr("requests.get", _mock_get)
        result = check_for_update("1.0.0")
        assert result == "2.0.0"


def test_cache_updates_after_check(monkeypatch):
    """After check_for_update, cache is updated with latest version + notified=false."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        now = 1000000.0
        monkeypatch.setattr("time.time", lambda: now)

        # seed stale cache
        write_cache(UpdateState(last_check=now - 90000, current_version="1.0.0"))

        def _mock_get(_url, timeout=5):
            resp = Mock()
            resp.status_code = 200
            resp.json.return_value = {"info": {"version": "2.0.0"}}
            return resp

        monkeypatch.setattr("requests.get", _mock_get)
        result = check_for_update("1.0.0")
        assert result == "2.0.0"

        cached = read_cache()
        assert cached.last_check == now
        assert cached.latest_version == "2.0.0"
        assert cached.current_version == "1.0.0"
        assert cached.notified is False


# ---------------------------------------------------------------------------
# dierdanao update command
# ---------------------------------------------------------------------------
# CLI-013

def test_update_already_latest(monkeypatch):
    """CLI-013: update when already latest outputs message and exits 0."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        monkeypatch.setattr("time.time", lambda: 9999999999.0)

        def _mock_get(_url, timeout=5):
            resp = Mock()
            resp.status_code = 200
            resp.json.return_value = {"info": {"version": "1.0.0"}}
            return resp

        monkeypatch.setattr("requests.get", _mock_get)

        with patch("dierdanao.cli.main.__version__", "1.0.0"):
            result = runner.invoke(app, ["update"])
        assert result.exit_code == 0
        assert "already latest" in result.output.lower() or "✓" in result.output


# CLI-016
def test_update_check_only(monkeypatch):
    """CLI-016: --check-only reports version without upgrading."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        monkeypatch.setattr("time.time", lambda: 9999999999.0)

        def _mock_get(_url, timeout=5):
            resp = Mock()
            resp.status_code = 200
            resp.json.return_value = {"info": {"version": "2.0.0"}}
            return resp

        monkeypatch.setattr("requests.get", _mock_get)

        with patch("dierdanao.cli.main.__version__", "1.0.0"):
            result = runner.invoke(app, ["update", "--check-only"])
        assert result.exit_code == 0
        assert "2.0.0" in result.output


# CLI-018
def test_update_pip_failure(monkeypatch):
    """CLI-018: pip install failure outputs error and exits 1."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        monkeypatch.setattr("time.time", lambda: 9999999999.0)

        def _mock_get(_url, timeout=5):
            resp = Mock()
            resp.status_code = 200
            resp.json.return_value = {"info": {"version": "2.0.0"}}
            return resp

        monkeypatch.setattr("requests.get", _mock_get)

        with patch("dierdanao.cli.main.__version__", "1.0.0"):
            with patch("subprocess.check_call") as mock_sub:
                mock_sub.side_effect = Exception("pip error")
                result = runner.invoke(app, ["update"])
        assert result.exit_code == 1
        assert "pip error" in result.output or "Failed" in result.output


# CLI-026
def test_update_pypi_unreachable(monkeypatch):
    """CLI-026: update when PyPI unreachable outputs message and exits 0."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        monkeypatch.setattr("time.time", lambda: 9999999999.0)

        def _raise(_url, timeout=5):
            raise requests.ConnectionError("offline")

        monkeypatch.setattr("requests.get", _raise)
        result = runner.invoke(app, ["update"])
    assert result.exit_code == 0


# ---------------------------------------------------------------------------
# Auto-check callback
# ---------------------------------------------------------------------------
# CLI-019, CLI-022

def test_auto_check_runs_on_callback(monkeypatch):
    """CLI-019: callback triggers version check in background."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        monkeypatch.setattr("time.time", lambda: 9999999999.0)

        def _mock_get(_url, timeout=5):
            resp = Mock()
            resp.status_code = 200
            resp.json.return_value = {"info": {"version": "2.0.0"}}
            return resp

        monkeypatch.setattr("requests.get", _mock_get)

        with patch("dierdanao.cli.main.__version__", "1.0.0"):
            result = runner.invoke(app, ["uninstall", "--help"])

        cached = read_cache()
        assert cached.latest_version == "2.0.0"


def test_auto_check_updates_cache_time(monkeypatch):
    """Callback check updates last_check timestamp."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        now = 2000000.0
        monkeypatch.setattr("time.time", lambda: now)

        def _mock_get(_url, timeout=5):
            resp = Mock()
            resp.status_code = 200
            resp.json.return_value = {"info": {"version": "2.0.0"}}
            return resp

        monkeypatch.setattr("requests.get", _mock_get)

        with patch("dierdanao.cli.main.__version__", "1.0.0"):
            runner.invoke(app, ["uninstall", "--help"])

        cached = read_cache()
        assert cached.last_check == now


def test_notification_on_stderr(monkeypatch):
    """CLI-022: new version notification output to stderr."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        monkeypatch.setattr("time.time", lambda: 9999999999.0)

        def _mock_get(_url, timeout=5):
            resp = Mock()
            resp.status_code = 200
            resp.json.return_value = {"info": {"version": "2.0.0"}}
            return resp

        monkeypatch.setattr("requests.get", _mock_get)

        with patch("dierdanao.cli.main.__version__", "1.0.0"):
            result = runner.invoke(app, ["init", "--help"])
        assert "2.0.0" in result.output


def test_notification_once_per_version(monkeypatch):
    """CLI-023: same version notified only once."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        now = 2000000.0
        monkeypatch.setattr("time.time", lambda: now)

        def _mock_get(_url, timeout=5):
            resp = Mock()
            resp.status_code = 200
            resp.json.return_value = {"info": {"version": "2.0.0"}}
            return resp

        monkeypatch.setattr("requests.get", _mock_get)

        with patch("dierdanao.cli.main.__version__", "1.0.0"):
            result1 = runner.invoke(app, ["init", "--help"])
        assert "2.0.0" in result1.output

        monkeypatch.setattr("time.time", lambda: now + 90000)
        calls = []

        def _no_call(_url, timeout=5):
            calls.append(True)
            return _mock_get(_url, timeout)

        monkeypatch.setattr("requests.get", _no_call)
        with patch("dierdanao.cli.main.__version__", "1.0.0"):
            result2 = runner.invoke(app, ["init", "--help"])
        assert "2.0.0" not in result2.output
        assert len(calls) == 1  # PyPI called once (throttle expired, but already notified)


def test_disable_via_env_var_on_callback(monkeypatch):
    """CLI-024: DIERDANAO_NO_UPDATE_CHECK=1 skips check in callback."""
    with tempfile() as tmp:
        monkeypatch.setattr(Path, "home", _path_home(tmp))
        monkeypatch.setattr("time.time", lambda: 9999999999.0)

        calls = []

        def _mock_get(_url, timeout=5):
            calls.append(True)
            resp = Mock()
            resp.status_code = 200
            resp.json.return_value = {"info": {"version": "2.0.0"}}
            return resp

        monkeypatch.setattr("requests.get", _mock_get)
        monkeypatch.setattr("os.environ", {ENV_DISABLE: "1"})

        result = runner.invoke(app, ["--help"])
        assert len(calls) == 0


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def tempfile():
    import tempfile as _tf
    return _tf.TemporaryDirectory()


def _path_home(tmp):
    p = Path(tmp)
    return lambda: p

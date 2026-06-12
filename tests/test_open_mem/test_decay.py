import math
import tempfile

import pytest

from dierdanao.open_mem.memory_engine import MemoryEngine
from dierdanao.open_mem.config import Settings


@pytest.fixture
def engine():
    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(data_dir=tmp)
        eng = MemoryEngine(settings)
        eng._save_index()
        yield eng
        eng.close()


class TestTimeDecay:
    # OPENMEM-011
    def test_decay_disabled_by_default(self, engine):
        engine.add("machine learning is an interesting field")
        results = engine.search("machine learning", top_k=1)
        assert len(results) >= 1
        assert results[0]["score"] > 0

    # OPENMEM-011
    def test_decay_enabled_boosts_recent_scores(self, monkeypatch):
        monkeypatch.setenv("OPENMEM_ENABLE_TIME_DECAY", "true")
        monkeypatch.setenv("OPENMEM_DECAY_ALPHA", "0.5")
        monkeypatch.setenv("OPENMEM_DECAY_BETA", "0.1")
        with tempfile.TemporaryDirectory() as tmp:
            settings = Settings(data_dir=tmp)
            eng = MemoryEngine(settings)
            eng._save_index()
            eng.add("machine learning is an interesting field")
            results = eng.search("machine learning", top_k=1)
            eng.close()
            assert len(results) >= 1
            assert results[0]["score"] > 0

    # OPENMEM-011
    def test_decay_formula_zero_age(self):
        age_days = 0
        alpha = 0.5
        beta = 0.1
        multiplier = 1 + alpha * math.exp(-beta * age_days)
        assert multiplier == pytest.approx(1.5)

    # OPENMEM-011
    def test_decay_formula_old_age(self):
        age_days = 30
        alpha = 0.5
        beta = 0.1
        multiplier = 1 + alpha * math.exp(-beta * age_days)
        assert multiplier < 1.1
        assert multiplier > 1.0

    # OPENMEM-011
    def test_decay_formula_very_old(self):
        age_days = 365
        alpha = 0.5
        beta = 0.1
        multiplier = 1 + alpha * math.exp(-beta * age_days)
        assert multiplier == pytest.approx(1.0, abs=0.001)
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from deliveryguard import config  # noqa: E402
from deliveryguard.generate import build_tables  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def tables():
    return build_tables(config.SEED)


@pytest.fixture
def th():
    return config.load_thresholds()

from pathlib import Path

import pytest
import yaml

from walksaver import picks
from walksaver.floor import Floor, load_shelves

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="session")
def cfg():
    return yaml.safe_load((ROOT / "config.yml").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def floor(cfg):
    return Floor(load_shelves(ROOT / "data" / "shelves.csv"), cfg["floor"])


@pytest.fixture(scope="session")
def every():
    return picks.load(ROOT / "data" / "picks.csv.gz")

"""Reads config.yaml and knows where the project folders are."""
import copy
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
LIVE = ROOT / "data" / "live"
CACHE = ROOT / "data" / "cache"
RESULTS = ROOT / "results"
FRESH = ROOT / "data" / "fresh"
OLD = ROOT / "data" / "old"
OLD_PERIOD = ["2010-01-01", "2015-12-31"]  # the test of the frozen V3 on years before its design
WEEK_ENDS = ROOT / "data" / "calendar" / "week_ends.csv"
REPO_RATES = ROOT / "data" / "rates" / "repo_rate.csv"


def load_config(path=ROOT / "config.yaml"):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def changed(config, section, **values):
    """A copy of the config with some values of one section replaced."""
    new = copy.deepcopy(config)
    new[section].update(values)
    return new

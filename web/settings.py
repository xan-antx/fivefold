"""Reads web/site.yaml: which versions, stocks and saved runs the website shows."""
from pathlib import Path

import yaml

from fivefold.config import OLD_PERIOD, ROOT, load_config

SITE = yaml.safe_load((Path(__file__).parent / "site.yaml").read_text(encoding="utf-8"))
DATA = ROOT / "data"


class NotFound(Exception):
    """The visitor asked for a version, stock, run or date that does not exist."""


def pick(section, name):
    if name not in SITE[section]:
        raise NotFound(f"There is no {section.rstrip('s')} called {name!r}.")
    return SITE[section][name]


def config_for(version, group="original"):
    """The frozen settings of one version, with the stocks of one group."""
    config = load_config(ROOT / pick("versions", version)["config"])
    group = pick("groups", group)
    if version not in group.get("versions", [version]):
        raise NotFound(f"{SITE['versions'][version]['name']} was never run on these stocks.")
    config["universe"] = config[group["universe"]]
    config["periods"]["old"] = OLD_PERIOD
    return config


def kind_of(version):
    return pick("versions", version)["kind"]


def group_of(stock, version):
    """Which list a stock belongs to, for this version."""
    for name, group in SITE["groups"].items():
        if version in group.get("versions", [version]) and stock in config_for(version, name)["universe"]:
            return name
    raise NotFound(f"{SITE['versions'][version]['name']} was never run on a stock called {stock!r}.")


def run_id(version, group, period):
    """The saved run for this version, list of stocks and period."""
    return next(name for name, run in SITE["runs"].items()
                if (run["version"], run["group"], run["period"]) == (version, group, period))

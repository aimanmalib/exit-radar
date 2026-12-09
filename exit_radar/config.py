"""Load exit_radar/config.json and apply EXIT_RADAR_* environment overrides. Code reads values; it does not hold them."""

import copy
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(environ=None, path=None):
    environ = os.environ if environ is None else environ
    with open(path or HERE / "config.json", encoding="utf-8") as f:
        cfg = json.load(f)
    cfg = copy.deepcopy(cfg)
    env = cfg["env"]
    for name in ("out", "state", "cache"):
        if environ.get(env[name]):
            cfg["paths"][name] = environ[env[name]]
    if environ.get(env["lang"]):
        cfg["lang"] = environ[env["lang"]]
    if environ.get(env["cmc_base"]):
        cfg["cmc"]["base"] = environ[env["cmc_base"]]
    if environ.get(env["aktuari_base"]):
        cfg["aktuari"]["base"] = environ[env["aktuari_base"]]
    cfg["paths"]["cache"] = os.path.expanduser(cfg["paths"]["cache"])
    return cfg

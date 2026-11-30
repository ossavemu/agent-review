"""Load the repository rules (.github/agent-review/) with documented defaults."""

import copy
import hashlib
import json
import os

DEFAULTS = {
    "triage": {
        "green": {"lines": 3000, "files": 120, "hunks": 80, "dense_hunks": 40, "chunks": 16},
        "red": {"lines": 6000, "files": 200, "hunks": 300, "dense_hunks": 80, "chunks": 24},
    },
    "generated": [],
    "layout": {"lanes": []},
    "ui": {"always": [], "exclude": [], "conditional": []},
    "complexity": {"python": {"enabled": True, "threshold": 15, "exclude": [], "advisory_only": []}},
}


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


class Rules:
    """Criteria, config, ignore list and language guide read from one directory."""

    def __init__(self, config: dict, criteria: str = "", languages: str = "", ignore=None):
        self.config = _merge(DEFAULTS, config)
        self.criteria = criteria
        self.languages = languages
        self.ignore = list(ignore or [])

    @property
    def criteria_hash(self) -> str:
        return hashlib.sha256(self.criteria.encode()).hexdigest()[:12]

    @classmethod
    def load(cls, directory: str) -> "Rules":
        def read(name: str) -> str:
            path = os.path.join(directory, name)
            if not os.path.exists(path):
                return ""
            with open(path, encoding="utf-8") as fh:
                return fh.read()

        raw = read("config.json")
        config = json.loads(raw) if raw.strip() else {}
        validate_config(config)
        ignore = [ln.strip() for ln in read("review-ignore").splitlines()
                  if ln.strip() and not ln.lstrip().startswith("#")]
        return cls(config, read("criteria.md"), read("languages.md"), ignore)


def validate_config(config: dict) -> None:
    """Reject configs the pipeline would silently misread."""
    tri = config.get("triage", {})
    for band in ("green", "red"):
        for key, val in tri.get(band, {}).items():
            if key not in DEFAULTS["triage"]["green"]:
                raise ValueError(f"config.triage.{band}: unknown metric {key!r}")
            if not isinstance(val, int) or val <= 0:
                raise ValueError(f"config.triage.{band}.{key} must be a positive integer")
    green = _merge(DEFAULTS["triage"]["green"], tri.get("green", {}))
    red = _merge(DEFAULTS["triage"]["red"], tri.get("red", {}))
    for key in green:
        if green[key] > red[key]:
            raise ValueError(f"config.triage: green.{key} is above red.{key}")
    for entry in config.get("ui", {}).get("conditional", []):
        if "globs" not in entry or "line_regex" not in entry:
            raise ValueError("config.ui.conditional entries need globs and line_regex")

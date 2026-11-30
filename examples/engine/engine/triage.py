"""Size triage: GREEN reviews, RED refuses with a split proposal, GRAY asks three questions."""

import os
import re
from dataclasses import dataclass, field

from .diff import chunk_diff, matches

METRICS = ("lines", "files", "hunks", "dense_hunks", "chunks")


@dataclass
class TriageResult:
    band: str  # GREEN, GRAY or RED
    metrics: dict
    review: bool  # whether the pipeline goes on
    reasons: list = field(default_factory=list)
    answers: dict = field(default_factory=dict)
    split: list = field(default_factory=list)


def measure(files: list) -> dict:
    chunks = chunk_diff(files)
    return {
        "lines": sum(f.added_count + f.removed_count for f in files),
        "files": len(files),
        "hunks": sum(len(f.hunks) for f in files),
        "dense_hunks": max((len(c) for c in chunks), default=0),
        "chunks": len(chunks),
    }


def band_for(metrics: dict, limits: dict) -> tuple:
    over_red = [m for m in METRICS if metrics[m] > limits["red"][m]]
    if over_red:
        return "RED", [f"{m} {metrics[m]} > red limit {limits['red'][m]}" for m in over_red]
    over_green = [m for m in METRICS if metrics[m] > limits["green"][m]]
    if over_green:
        return "GRAY", [f"{m} {metrics[m]} > green limit {limits['green'][m]}" for m in over_green]
    return "GREEN", []


def gray_allows_review(answers: dict) -> bool:
    """Documented rule: review when mixed and risky are both under 0.50,
    or mechanical >= 0.75 and risky < 0.50. Anything else refuses."""
    mixed, risky, mech = answers["mixed"], answers["risky"], answers["mechanical"]
    if mixed < 0.5 and risky < 0.5:
        return True
    return mech >= 0.75 and risky < 0.5


def _valid_answers(raw) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("triage answers are not an object")
    out = {}
    for key in ("mixed", "risky", "mechanical"):
        val = raw.get(key)
        if isinstance(val, bool) or not isinstance(val, (int, float)) or not 0.0 <= val <= 1.0:
            raise ValueError(f"triage answer {key!r} is not a probability")
        out[key] = float(val)
    return out


def triage(files: list, rules, provider=None) -> TriageResult:
    metrics = measure(files)
    band, reasons = band_for(metrics, rules.config["triage"])
    if band == "GREEN":
        return TriageResult(band, metrics, True, reasons)
    split = propose_split(files, rules)
    if band == "RED":
        return TriageResult(band, metrics, False, reasons, split=split)
    try:
        if provider is None:
            raise RuntimeError("no decision model configured")
        answers = _valid_answers(provider.triage_questions(summarize(files, metrics)))
    except Exception as exc:  # fail safe: any decision-model failure refuses
        reasons.append(f"decision model failed ({type(exc).__name__}); refusing and proposing a split")
        return TriageResult(band, metrics, False, reasons, split=split)
    ok = gray_allows_review(answers)
    reasons.append("GRAY answers allow review" if ok else "GRAY answers refuse review")
    return TriageResult(band, metrics, ok, reasons, answers, [] if ok else split)


def summarize(files: list, metrics: dict, max_files: int = 200) -> str:
    """Compact, data-only description of the diff for the three GRAY questions."""
    lines = [f"metrics: {metrics}", "files (path +added -removed):"]
    for f in files[:max_files]:
        lines.append(f"  {f.path} +{f.added_count} -{f.removed_count}")
    if len(files) > max_files:
        lines.append(f"  ... {len(files) - max_files} more files")
    lines.append("hunk headers (sample):")
    for f in files[:40]:
        for h in f.hunks[:2]:
            lines.append(f"  {f.path}: {h.header}")
    return "\n".join(lines)


# ---------------------------------------------------------------- split proposal

_CONTAINERS = {"src", "lib", "packages", "apps", "internal", "cmd", "pkg", "services"}
_TEST_RE = re.compile(r"(^test_.+|.+_test|.+\.test|.+\.spec)$")


def is_test(path: str) -> bool:
    parts = path.split("/")
    return bool(_TEST_RE.match(os.path.splitext(os.path.basename(path))[0])) or \
        any(p in ("tests", "test", "__tests__") for p in parts[:-1])


def _code_stem(path: str) -> str:
    stem = os.path.splitext(os.path.basename(path))[0]
    for pre in ("test_",):
        if stem.startswith(pre):
            stem = stem[len(pre):]
    for suf in ("_test", ".test", ".spec"):
        if stem.endswith(suf):
            stem = stem[: -len(suf)]
    return stem


def package_of(path: str) -> str:
    parts = path.split("/")
    if len(parts) == 1:
        return "(root)"
    if parts[0] in _CONTAINERS and len(parts) > 2:
        return parts[0] + "/" + parts[1]
    return parts[0]


def propose_split(files: list, rules) -> list:
    """Group files into reviewable PRs: one per top-level package, tests with
    their code, configured lanes (infra, migrations, docs) and generated files apart."""
    cfg = rules.config
    lanes = cfg.get("layout", {}).get("lanes", [])
    groups = {}

    def add(name: str, kind: str, f):
        g = groups.setdefault(name, {"name": name, "kind": kind, "files": [], "lines": 0})
        g["files"].append(f.path)
        g["lines"] += f.added_count + f.removed_count

    code_home = {}
    pending_tests = []
    for f in files:
        if matches(f.path, cfg.get("generated")):
            add("generated", "generated", f)
            continue
        lane = next((g for g in lanes if matches(f.path, [g])), None)
        if lane:
            add(lane, "lane", f)
            continue
        if is_test(f.path):
            pending_tests.append(f)
            continue
        pkg = package_of(f.path)
        code_home.setdefault(_code_stem(f.path), pkg)
        add(pkg, "code", f)
    for f in pending_tests:
        home = code_home.get(_code_stem(f.path))
        if home:
            add(home, "code", f)
        else:
            pkg = package_of(f.path)
            add(pkg, "code" if pkg in groups else "tests", f)
    order = {"code": 0, "tests": 1, "lane": 2, "generated": 3}
    green = cfg["triage"]["green"]["lines"]
    out = sorted(groups.values(), key=lambda g: (order[g["kind"]], g["name"]))
    for g in out:
        g["still_large"] = g["lines"] > green
    return out

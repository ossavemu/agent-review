"""The review pipeline: triage -> deterministic checks -> investigate -> decide -> adjudicate -> gate.

Models propose, code decides. Every model answer is validated here; anything
malformed ends the run as "incomplete", never as a pass.
"""

import os
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from . import prechecks
from .diff import chunk_diff, matches, parse_diff, render_chunk
from .models import PROBE_FIELDS, ModelError, probe_key
from .triage import triage

THRESHOLD = 0.85          # p at or above this must be adjudicated
MAX_PROBES_PER_CHUNK = 30
PARALLEL_INVESTIGATORS = 4
DECIDE_BATCH = 25
WALL_CLOCK_SECONDS = 15 * 60
HARNESS_OWNED = {"B-CPLX-01", "N-CPLX-01", "B-UI-01"}
CLOSED = {"resolved", "false_positive", "superseded"}
EXIT = {"pass": 0, "fail": 1, "refused": 1, "incomplete": 2}


@dataclass
class Review:
    verdict: str
    mode: str
    head: str
    criteria_hash: str
    triage: object
    findings: list = field(default_factory=list)
    unadjudicated: list = field(default_factory=list)
    probes: list = field(default_factory=list)
    dismissals: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    excluded: list = field(default_factory=list)
    errors: list = field(default_factory=list)

    @property
    def exit_code(self) -> int:
        return EXIT[self.verdict]


def finding_key(f: dict) -> str:
    return f"{f['id']}:{f['file']}:{f['line']}"


def is_blocking(fid: str) -> bool:
    """Severity comes from the id alone: anything not starting with N- blocks."""
    return not str(fid).startswith("N-")


def effective_status(f: dict) -> str:
    """Unknown or missing statuses count as open."""
    return f.get("status") if f.get("status") in CLOSED else "open"


@dataclass
class GateResult:
    verdict: str
    blocking: list
    unadjudicated: list


def gate(findings: list, probes=(), dismissals=(), incomplete: bool = False) -> GateResult:
    """Plain-code verdict.

    - a probe with p >= 0.85 that no finding cites and no reasoned dismissal covers
      becomes a blocking GEN-UNADJUDICATED finding;
    - an open finding whose id does not start with N- blocks;
    - an incomplete run never passes.
    """
    cited = {pid for f in findings for pid in f.get("probes", [])}
    dismissed = {d.get("probe") for d in dismissals if str(d.get("reason", "")).strip()}
    unadjudicated = []
    for p in probes:
        if p.get("kind") == "resolution" or p.get("p", 0) < THRESHOLD:
            continue
        if p["id"] in cited or p["id"] in dismissed:
            continue
        unadjudicated.append({
            "id": "GEN-UNADJUDICATED", "file": p["file"], "line": p["line"], "owner": "gate", "status": "open",
            "title": f"Probe {p['id']} ({p['criterion']}) scored p={p['p']:.2f} and was neither reported nor dismissed",
            "evidence": p["excerpt"], "probes": [p["id"]]})
    blocking = [f for f in list(findings) + unadjudicated
                if effective_status(f) == "open" and is_blocking(f["id"])]
    if incomplete:
        verdict = "incomplete"
    else:
        verdict = "fail" if blocking else "pass"
    return GateResult(verdict, blocking, unadjudicated)


# ------------------------------------------------------------------ stages

def validate_probe(raw, chunk_text: str, chunk_files: set):
    """Return (probe, None) or (None, reason). The excerpt must be verbatim from the chunk."""
    if not isinstance(raw, dict):
        return None, "not an object"
    missing = [k for k in PROBE_FIELDS if raw.get(k) in (None, "")]
    if missing:
        return None, "missing " + ", ".join(missing)
    if raw["criterion"] in HARNESS_OWNED:
        return None, "harness-owned criterion"
    if raw["file"] not in chunk_files:
        return None, "file not in chunk"
    if isinstance(raw["line"], bool) or not isinstance(raw["line"], int):
        return None, "line is not an integer"
    excerpt = str(raw["excerpt"])
    if len(excerpt.strip()) < 3 or excerpt not in chunk_text:
        return None, "excerpt not verbatim in diff"
    probe = {k: raw[k] for k in PROBE_FIELDS}
    probe["kind"] = "investigation"
    return probe, None


def investigate(files: list, rules, provider, notes: list) -> list:
    chunks = chunk_diff(files)
    texts = [render_chunk(c) for c in chunks]

    def run(i):
        return i, provider.investigate(i, texts[i], rules)

    probes = []
    with ThreadPoolExecutor(max_workers=PARALLEL_INVESTIGATORS) as pool:
        results = sorted(pool.map(run, range(len(chunks))), key=lambda r: r[0])
    for i, raw in results:
        if not isinstance(raw, list):
            raise ModelError(f"investigate: chunk {i + 1} did not return a list")
        chunk_files = {f.path for f, _ in chunks[i]}
        kept, dropped = [], {}
        for item in raw:
            probe, why = validate_probe(item, texts[i], chunk_files)
            if probe is None:
                dropped[why] = dropped.get(why, 0) + 1
            elif len(kept) < MAX_PROBES_PER_CHUNK:
                kept.append(probe)
            else:
                dropped["over 30 per chunk"] = dropped.get("over 30 per chunk", 0) + 1
        for n, probe in enumerate(kept, 1):
            probe["id"] = f"P{i + 1}.{n}"
            probe["key"] = probe_key(probe)
            probes.append(probe)
        for why, count in sorted(dropped.items()):
            notes.append(f"investigate: chunk {i + 1} dropped {count} probe(s): {why}")
    return probes


def _head_line(head_dir: str, path: str, line: int) -> str:
    full = os.path.join(head_dir or "", path)
    if not os.path.isfile(full):
        return "(file no longer exists in head)"
    with open(full, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    return lines[line - 1] if 0 < line <= len(lines) else "(line no longer exists in head)"


def resolution_probes(prior_open: list, head_dir: str) -> list:
    """One probe per open model finding: is the violation still there?"""
    out = []
    for n, f in enumerate(prior_open, 1):
        out.append({
            "id": f"R{n}", "key": "resolve:" + f["key"], "kind": "resolution", "prior": f["key"],
            "criterion": f["id"], "file": f["file"], "line": f["line"],
            "excerpt": _head_line(head_dir, f["file"], f["line"]),
            "context": f"Reported earlier: {f['title']}. Evidence then: {f.get('evidence', '')}",
            "question": f"Is the {f['id']} violation reported earlier still present at this line?",
            "true_if": "the line still does what the finding describes",
            "false_if": "the line was changed so the finding no longer applies"})
    return out


def decide(probes: list, rules, provider) -> None:
    for start in range(0, len(probes), DECIDE_BATCH):
        batch = probes[start:start + DECIDE_BATCH]
        scores = provider.decide(batch, rules)
        if not isinstance(scores, dict):
            raise ModelError("decide: answer is not an object")
        for p in batch:
            val = scores.get(p["id"])
            if isinstance(val, bool) or not isinstance(val, (int, float)) or not 0.0 <= val <= 1.0:
                raise ModelError(f"decide: no valid probability for probe {p['id']}")
            p["p"] = float(val)


def _clean_findings(raw: list, probe_ids: set) -> list:
    out = []
    for f in raw if isinstance(raw, list) else []:
        if not isinstance(f, dict) or not f.get("id") or not f.get("file") or not isinstance(f.get("line"), int):
            continue
        if f["id"] in HARNESS_OWNED:
            continue
        out.append({"id": str(f["id"]), "file": f["file"], "line": f["line"],
                    "title": str(f.get("title", "")).strip() or f["id"],
                    "evidence": str(f.get("evidence", "")).strip(),
                    "probes": [p for p in f.get("probes", []) if p in probe_ids],
                    "owner": "model", "status": "open"})
    return out


def close_prior(prior: dict, verdict: dict, res_p, disputes, accepted: bool) -> dict:
    """Apply the closing rules to one prior model finding. Anything unproven stays open."""
    out = dict(prior, status="open", reason="")
    status = str(verdict.get("status", "")).strip()
    reason = str(verdict.get("reason", "")).strip()
    if not reason:
        return out
    if status == "resolved" and res_p is not None and res_p < THRESHOLD:
        return dict(out, status="resolved", reason=reason)
    if status == "false_positive" and prior["key"] in disputes:
        return dict(out, status="false_positive", reason=reason)
    if status == "superseded" and accepted:
        return dict(out, status="superseded", reason=reason)
    return out


# ------------------------------------------------------------------ entry point

def review(diff_text: str, rules, provider, base_dir: str = "", head_dir: str = "", pr_body: str = "",
           head_sha: str = "unknown", prior_state=None, delta_text=None, disputes=(), accept_criteria: str = "",
           force_large: str = "", clock=time.monotonic) -> Review:
    started = clock()
    follow_up = prior_state is not None
    all_files = parse_diff(diff_text)
    excluded = [f.path for f in all_files if matches(f.path, rules.ignore)]
    files = [f for f in all_files if f.path not in excluded]
    if follow_up:
        delta = [f for f in parse_diff(delta_text or "") if not matches(f.path, rules.ignore)]
    else:
        delta = files

    rv = Review(verdict="incomplete", mode="follow-up" if follow_up else "full", head=head_sha,
                criteria_hash=rules.criteria_hash, triage=None, excluded=excluded)

    rv.triage = triage(delta, rules, provider)
    forced = bool(force_large) and force_large == head_sha and head_sha != "unknown"
    if not rv.triage.review and not forced:
        rv.verdict = "refused"
        return rv


    harness, rv.notes = prechecks.run(files, base_dir, head_dir, pr_body, rules.config)
    if forced and not rv.triage.review:
        rv.notes.insert(0, f"triage: {rv.triage.band} overridden by force-large for {head_sha}")
    for f in harness:
        f["key"] = finding_key(f)

    prior_findings = list((prior_state or {}).get("findings", []))
    prior_keys = {f["key"] for f in prior_findings}
    prior_open_model = [f for f in prior_findings if f.get("owner") == "model" and effective_status(f) == "open"]

    try:
        probes = investigate(delta, rules, provider, rv.notes) if delta else []
        probes += resolution_probes(prior_open_model, head_dir)
        if clock() - started > WALL_CLOCK_SECONDS:
            raise ModelError("wall clock budget exceeded")
        decide(probes, rules, provider)
        rv.probes = probes
        ids = {p["id"] for p in probes}
        verdict = {"findings": [], "dismissals": [], "prior": []}
        if probes:
            payload = {"probes": probes, "disputes": sorted(disputes),
                       "prior": [{k: f.get(k) for k in ("key", "id", "file", "line", "title", "evidence")}
                                 for f in prior_open_model]}
            verdict = provider.adjudicate(payload, rules)
            if not isinstance(verdict, dict):
                raise ModelError("adjudicate: answer is not an object")
        if clock() - started > WALL_CLOCK_SECONDS:
            raise ModelError("wall clock budget exceeded")
    except ModelError as exc:
        rv.errors.append(str(exc))
        rv.findings = harness
        rv.verdict = gate(harness, incomplete=True).verdict
        return rv

    rv.dismissals = [d for d in verdict.get("dismissals", []) if isinstance(d, dict) and d.get("probe") in ids]
    model = _clean_findings(verdict.get("findings", []), ids)
    resolution_ids = {p["id"] for p in probes if p["kind"] == "resolution"}
    new_model = []
    for f in model:
        f["key"] = finding_key(f)
        if follow_up and (not delta or f["key"] in prior_keys
                          or (f["probes"] and set(f["probes"]) <= resolution_ids)):
            # Never re-report a prior finding as new; its probes count as adjudicated.
            rv.dismissals += [{"probe": pid, "reason": f"same as prior finding {f['key']}"}
                              for pid in f["probes"] if pid not in resolution_ids]
            continue
        f["new"] = follow_up
        new_model.append(f)

    carried = []
    if follow_up:
        res_p = {p["prior"]: p["p"] for p in probes if p["kind"] == "resolution"}
        verdicts = {e.get("key"): e for e in verdict.get("prior", []) if isinstance(e, dict)}
        accepted = bool(accept_criteria) and accept_criteria == head_sha and \
            rules.criteria_hash != prior_state.get("criteria_hash")
        live_harness = {f["key"] for f in harness}
        for f in prior_findings:
            if effective_status(f) != "open":
                carried.append(f)
            elif f.get("owner") == "harness":
                if f["key"] not in live_harness:
                    carried.append(dict(f, status="resolved", reason="no longer detected by the harness"))
            elif f.get("owner") == "model":
                carried.append(close_prior(f, verdicts.get(f["key"], {}), res_p.get(f["key"]), set(disputes), accepted))
        for f in harness:
            f["new"] = f["key"] not in prior_keys

    rv.findings = harness + new_model + carried
    result = gate(rv.findings, probes, rv.dismissals)
    rv.unadjudicated = result.unadjudicated
    rv.verdict = result.verdict
    return rv

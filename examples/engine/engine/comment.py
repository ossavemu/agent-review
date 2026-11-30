"""Render the review comment and carry hidden state for follow-ups."""

import json
import re

from .pipeline import THRESHOLD, effective_status, is_blocking

STATE_RE = re.compile(r"<!-- agent-review-state (\{.*?\}) -->", re.DOTALL)

TITLES = {"pass": "PASS", "fail": "FAIL", "refused": "NOT REVIEWED (too large)", "incomplete": "INCOMPLETE"}


def _cell(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _state(rv) -> str:
    keep = ("key", "id", "file", "line", "title", "evidence", "owner", "status", "reason")
    data = {"head": rv.head, "criteria_hash": rv.criteria_hash, "verdict": rv.verdict,
            "findings": [{k: f[k] for k in keep if k in f} for f in rv.findings + rv.unadjudicated
                         if f.get("owner") != "gate"]}
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"))
    # Keep the payload from closing the HTML comment early.
    return raw.replace("<", "\\u003c").replace(">", "\\u003e").replace("--", "-\\u002d")


def parse_state(comment: str):
    """Return the hidden state of a previous review comment, or None."""
    m = STATE_RE.search(comment or "")
    return json.loads(m.group(1)) if m else None


def _table(rows: list) -> list:
    out = ["| Id | Where | Finding |", "|---|---|---|"]
    for f in rows:
        tag = " (new)" if f.get("new") else ""
        out.append(f"| `{f['id']}`{tag} | `{f['file']}:{f['line']}` | {_cell(f['title'])} |")
    return out


def render(rv) -> str:
    t = rv.triage
    m = t.metrics
    lines = [f"## agent-review: {TITLES[rv.verdict]}", ""]
    lines.append(f"Head `{rv.head}` · {rv.mode} review · criteria `{rv.criteria_hash}` · triage **{t.band}** "
                 f"({m['lines']} lines, {m['files']} files, {m['hunks']} hunks, {m['chunks']} chunk(s), "
                 f"{m['dense_hunks']} hunks in the densest chunk)")
    lines.append("")

    if rv.verdict == "refused":
        lines += ["This pull request is too large to review as one unit:", ""]
        lines += [f"- {r}" for r in t.reasons]
        if t.answers:
            lines.append("- answers: " + ", ".join(f"{k} {v:.2f}" for k, v in sorted(t.answers.items())))
        lines += ["", "### Proposed split", "", "| # | PR | Files | Lines |", "|---|---|---|---|"]
        for n, g in enumerate(t.split, 1):
            flag = " (still over the green limit)" if g["still_large"] else ""
            lines.append(f"| {n} | `{g['name']}` ({g['kind']}){flag} | {len(g['files'])} | {g['lines']} |")
        lines += ["", "An admin can force one exact commit with `/agent-review force-large <sha>`."]
        return "\n".join(lines) + "\n"

    if rv.errors:
        lines += ["The review did not finish, so the gate stays red:", ""]
        lines += [f"- {e}" for e in rv.errors]
        lines.append("")

    current = [f for f in rv.findings + rv.unadjudicated if effective_status(f) == "open"]
    blocking = [f for f in current if is_blocking(f["id"])]
    comments = [f for f in current if not is_blocking(f["id"])]
    closed = [f for f in rv.findings if effective_status(f) != "open"]

    lines.append(f"### Blocking ({len(blocking)})")
    lines.append("")
    if blocking:
        lines += _table(blocking)
        lines.append("")
        for f in blocking:
            lines.append(f"<details><summary><code>{f['id']}</code> {f['file']}:{f['line']}</summary>")
            lines.append("")
            lines.append("```")
            lines.append(f["evidence"] or "(no evidence recorded)")
            lines.append("```")
            lines.append("")
            lines.append("</details>")
        lines.append("")
    else:
        lines += ["None.", ""]

    if comments:
        lines += [f"### Comments, non-blocking ({len(comments)})", ""] + _table(comments) + [""]

    if closed:
        lines += [f"### Closed ({len(closed)})", "", "| Id | Where | Status | Reason |", "|---|---|---|---|"]
        for f in closed:
            lines.append(f"| `{f['id']}` | `{f['file']}:{f['line']}` | {f['status']} | {_cell(f.get('reason', ''))} |")
        lines.append("")

    inv = [p for p in rv.probes if p.get("kind") == "investigation"]
    res = [p for p in rv.probes if p.get("kind") == "resolution"]
    high = [p for p in inv if p.get("p", 0) >= THRESHOLD]
    lines += ["### Probes", "",
              f"{len(inv)} written, {len(high)} at p >= {THRESHOLD}, {len(rv.dismissals)} dismissed"
              + (f", {len(res)} re-verification probe(s) for prior findings" if res else "") + "."]
    if rv.dismissals:
        by_id = {p["id"]: p for p in rv.probes}
        lines += ["", "| Probe | Criterion | p | Dismissed because |", "|---|---|---|---|"]
        for d in rv.dismissals:
            p = by_id.get(d["probe"], {})
            lines.append(f"| {d['probe']} | `{p.get('criterion', '?')}` | {p.get('p', 0):.2f} | {_cell(d.get('reason', ''))} |")
    lines.append("")

    if rv.notes:
        lines += ["### Notes", ""] + [f"- {n}" for n in rv.notes] + [""]
    if rv.excluded:
        lines += ["### Not reviewed (review-ignore)", ""] + [f"- `{p}`" for p in rv.excluded] + [""]

    lines.append(f"<!-- agent-review-state {_state(rv)} -->")
    return "\n".join(lines) + "\n"

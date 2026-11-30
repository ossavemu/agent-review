"""Deterministic checks that need no model: complexity ratchet and screenshot rule.

Findings from here are harness-owned: recomputed every run, resolved when no
longer detected, and never asked of a model.
"""

import ast
import os
import re

from .diff import matches

# Nodes that add one decision point each.
_BRANCHES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.IfExp, ast.ExceptHandler,
             ast.With, ast.AsyncWith, ast.Assert)


def complexity(func) -> int:
    """Cyclomatic-style count for one function: 1 + decision points.

    Nested functions and classes are measured on their own, not added to the parent.
    """
    total = 1
    stack = list(ast.iter_child_nodes(func))
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(node, _BRANCHES):
            total += 1
        elif isinstance(node, ast.BoolOp):
            total += len(node.values) - 1
        elif isinstance(node, ast.comprehension):
            total += 1 + len(node.ifs)
        elif isinstance(node, ast.match_case):
            total += 1
        stack.extend(ast.iter_child_nodes(node))
    return total


def functions(source: str) -> dict:
    """Map qualified name -> (start line, end line, complexity)."""
    tree = ast.parse(source)
    out = {}

    def walk(node, prefix: str):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = prefix + child.name
                out[name] = (child.lineno, child.end_lineno, complexity(child))
                walk(child, name + ".")
            elif isinstance(child, ast.ClassDef):
                walk(child, prefix + child.name + ".")

    walk(tree, "")
    return out


def _read(root: str, rel: str):
    if not root:
        return None
    path = os.path.join(root, rel)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def finding(fid: str, path: str, line: int, title: str, evidence: str) -> dict:
    return {"id": fid, "file": path, "line": line, "title": title, "evidence": evidence,
            "owner": "harness", "status": "open"}


def complexity_ratchet(files: list, base_dir: str, head_dir: str, cfg: dict) -> tuple:
    """Return (findings, notes). Only functions whose body the diff touches count.

    new function over threshold, or a function over threshold made worse -> B-CPLX-01
    already over threshold and not worse                                -> N-CPLX-01
    complexity went down                                                -> note
    """
    py = cfg.get("complexity", {}).get("python", {})
    if not py.get("enabled", True):
        return [], ["complexity: Python ratchet disabled in config"]
    limit = int(py.get("threshold", 15))
    found, notes = [], []
    for f in files:
        if not f.path.endswith(".py") or f.is_deleted or matches(f.path, py.get("exclude")):
            continue
        head_src = _read(head_dir, f.path)
        if head_src is None:
            notes.append(f"complexity: {f.path} not found in head tree, skipped")
            continue
        try:
            head_fns = functions(head_src)
        except SyntaxError as exc:
            notes.append(f"complexity: {f.path} does not parse at line {exc.lineno}, skipped")
            continue
        base_src = None if f.is_new else _read(base_dir, f.old_path or f.path)
        try:
            base_fns = functions(base_src) if base_src else {}
        except SyntaxError:
            base_fns = {}
        touched = f.touched_lines()
        advisory = matches(f.path, py.get("advisory_only"))
        for name, (start, end, score) in sorted(head_fns.items(), key=lambda kv: kv[1][0]):
            if not any(start <= n <= end for n in touched):
                continue
            before = base_fns.get(name, (0, 0, None))[2]
            where = f"`{name}` at {f.path}:{start}"
            if before is None and score > limit:
                fid = "N-CPLX-01" if advisory else "B-CPLX-01"
                found.append(finding(fid, f.path, start, f"New function `{name}` has complexity {score} (threshold {limit})",
                                     f"{where}: new, complexity {score} > {limit}"))
            elif before is not None and score > limit and score > before:
                fid = "N-CPLX-01" if advisory else "B-CPLX-01"
                found.append(finding(fid, f.path, start, f"`{name}` got more complex: {before} -> {score} (threshold {limit})",
                                     f"{where}: complexity {before} -> {score}, over {limit}"))
            elif before is not None and score > limit:
                found.append(finding("N-CPLX-01", f.path, start, f"`{name}` is already over the threshold ({score}) and was not made worse",
                                     f"{where}: complexity {before} -> {score}"))
            elif before is not None and score < before:
                notes.append(f"complexity: {where} improved {before} -> {score}")
    return found, notes


_IMAGE_RE = re.compile(
    r"!\[[^\]]*\]\([^)]+\)"                                   # markdown image
    r"|<img\s[^>]*src="                                         # html image
    r"|https?://\S+\.(?:png|jpe?g|gif|webp)\b"                # bare image url
    r"|https://github\.com/user-attachments/assets/\S+",       # GitHub upload
    re.IGNORECASE)


def ui_files(files: list, cfg: dict) -> list:
    ui = cfg.get("ui", {})
    hits = []
    for f in files:
        if f.is_deleted or matches(f.path, ui.get("exclude")):
            continue
        if matches(f.path, ui.get("always")):
            hits.append(f.path)
            continue
        for rule in ui.get("conditional", []):
            if matches(f.path, rule["globs"]) and any(re.search(rule["line_regex"], t) for t in f.added_text()):
                hits.append(f.path)
                break
    return hits


def screenshot_rule(files: list, pr_body: str, cfg: dict) -> tuple:
    """B-UI-01 when the look changed and the PR body links no image."""
    hits = ui_files(files, cfg)
    if not hits:
        return [], []
    if _IMAGE_RE.search(pr_body or ""):
        return [], [f"ui: look changed in {len(hits)} file(s); PR body has screenshots"]
    first = next(f for f in files if f.path == hits[0])
    line = min(first.added_lines() or {1})
    return [finding("B-UI-01", hits[0], line,
                    "The look changed but the PR description has no before/after screenshots",
                    "UI files changed: " + ", ".join(hits))], []


def run(files: list, base_dir: str, head_dir: str, pr_body: str, cfg: dict) -> tuple:
    cx, cx_notes = complexity_ratchet(files, base_dir, head_dir, cfg)
    ui, ui_notes = screenshot_rule(files, pr_body, cfg)
    return cx + ui, cx_notes + ui_notes

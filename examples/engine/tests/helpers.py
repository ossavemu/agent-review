"""Shared builders for synthetic diffs and repositories."""

import os
import tempfile

from engine.config import Rules

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.normpath(os.path.join(HERE, "..", ".."))
SAMPLE = os.path.join(EXAMPLES, "pdf-insights")


def file_diff(path: str, added: int, hunks: int = 1, line_text: str = "x = {n}") -> str:
    """A new-file style diff for `path` with `added` lines spread over `hunks` hunks."""
    out = [f"diff --git a/{path} b/{path}", f"--- a/{path}", f"+++ b/{path}"]
    per = max(1, added // hunks)
    n, start = 0, 1
    for h in range(hunks):
        count = per if h < hunks - 1 else added - per * (hunks - 1)
        if count <= 0:
            break
        out.append(f"@@ -{start},0 +{start},{count} @@")
        for _ in range(count):
            n += 1
            out.append("+" + line_text.format(n=n))
        start += count + 10
    return "\n".join(out) + "\n"


def write_tree(files: dict) -> str:
    root = tempfile.mkdtemp(prefix="ar-test-")
    for rel, text in files.items():
        full = os.path.join(root, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(text)
    return root


def rules(**config) -> Rules:
    return Rules(config, criteria="# test criteria\n")

"""Unified diff parsing, glob matching and chunking.

The pipeline measures and reviews the diff exactly as it will cut it, so the
same chunker feeds triage (chunk count, densest chunk) and investigation.
"""

import re
from dataclasses import dataclass, field

CHUNK_CHARS = 60_000

_HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


@dataclass
class Hunk:
    header: str
    old_start: int
    new_start: int
    old_len: int = 1
    new_len: int = 1
    lines: list = field(default_factory=list)  # raw lines, each starting with ' ', '+' or '-'
    added: list = field(default_factory=list)  # (new_line_number, text) for '+' lines
    removed: list = field(default_factory=list)  # (old_line_number, text) for '-' lines
    anchors: list = field(default_factory=list)  # head line just before each removal

    def text(self) -> str:
        return self.header + "\n" + "\n".join(self.lines) + "\n"


@dataclass
class FileDiff:
    path: str
    old_path: str
    header: list = field(default_factory=list)
    hunks: list = field(default_factory=list)
    is_new: bool = False
    is_deleted: bool = False
    is_binary: bool = False

    @property
    def added_count(self) -> int:
        return sum(len(h.added) for h in self.hunks)

    @property
    def removed_count(self) -> int:
        return sum(len(h.removed) for h in self.hunks)

    def added_lines(self) -> set:
        return {n for h in self.hunks for n, _ in h.added}

    def touched_lines(self) -> set:
        """Head lines that were added, or that sit right where lines were removed."""
        return self.added_lines() | {n for h in self.hunks for n in h.anchors}

    def added_text(self) -> list:
        return [t for h in self.hunks for _, t in h.added]


def _strip_prefix(p: str) -> str:
    p = p.strip().split("\t")[0]
    if p == "/dev/null":
        return p
    return p[2:] if p[:2] in ("a/", "b/") else p


def parse_diff(text: str) -> list:
    """Parse a unified diff (git or diff -u style) into FileDiff objects."""
    files = []
    cur = None
    hunk = None
    old_n = new_n = 0
    for line in text.splitlines():
        if line.startswith("diff --git "):
            cur = FileDiff(path="", old_path="", header=[line])
            files.append(cur)
            hunk = None
            m = re.match(r"diff --git a/(.+) b/(.+)$", line)
            if m:
                cur.old_path, cur.path = m.group(1), m.group(2)
            continue
        if line.startswith("--- ") and (hunk is None or not hunk_open(hunk, old_n, new_n)):
            if cur is None or cur.hunks:
                cur = FileDiff(path="", old_path="")
                files.append(cur)
            cur.header.append(line)
            cur.old_path = _strip_prefix(line[4:])
            cur.is_new = cur.old_path == "/dev/null"
            hunk = None
            continue
        if line.startswith("+++ ") and cur is not None and hunk is None:
            cur.header.append(line)
            new_path = _strip_prefix(line[4:])
            cur.is_deleted = new_path == "/dev/null"
            cur.path = cur.old_path if cur.is_deleted else new_path
            continue
        if cur is None:
            continue
        m = _HUNK_RE.match(line)
        if m:
            hunk = Hunk(header=line, old_start=int(m.group(1)), new_start=int(m.group(3)),
                        old_len=int(m.group(2) or 1), new_len=int(m.group(4) or 1))
            old_n, new_n = hunk.old_start, hunk.new_start
            cur.hunks.append(hunk)
            continue
        if hunk is None:
            cur.header.append(line)
            if line.startswith("Binary files"):
                cur.is_binary = True
            if line.startswith("new file mode"):
                cur.is_new = True
            if line.startswith("deleted file mode"):
                cur.is_deleted = True
            continue
        if line.startswith("+"):
            hunk.lines.append(line)
            hunk.added.append((new_n, line[1:]))
            new_n += 1
        elif line.startswith("-"):
            hunk.lines.append(line)
            hunk.removed.append((old_n, line[1:]))
            hunk.anchors.append(max(new_n - 1, 1))
            old_n += 1
        elif line.startswith(" ") or line == "":
            hunk.lines.append(line if line else " ")
            old_n += 1
            new_n += 1
        elif line.startswith("\\"):
            hunk.lines.append(line)
    for f in files:
        if f.is_deleted and f.old_path and f.old_path != "/dev/null":
            f.path = f.old_path
    return [f for f in files if f.path]


def hunk_open(hunk, old_n: int, new_n: int) -> bool:
    """True while a hunk still expects lines (so '--- x' is content, not a header)."""
    return (old_n - hunk.old_start) < hunk.old_len or (new_n - hunk.new_start) < hunk.new_len


def glob_to_regex(glob: str) -> re.Pattern:
    """Translate a path glob with ** support into a compiled regex."""
    i, out = 0, []
    while i < len(glob):
        c = glob[i]
        if glob.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif glob.startswith("**", i):
            out.append(".*")
            i += 2
        elif c == "*":
            out.append("[^/]*")
            i += 1
        elif c == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(c))
            i += 1
    return re.compile("^" + "".join(out) + "$")


def matches(path: str, globs) -> bool:
    return any(glob_to_regex(g).match(path) for g in globs or [])


def chunk_diff(files: list, limit: int = CHUNK_CHARS) -> list:
    """Cut the diff into chunks of at most `limit` characters at hunk boundaries.

    Each chunk is a list of (FileDiff, Hunk). A single hunk larger than the
    limit gets its own chunk (it is never split mid-hunk).
    """
    chunks, cur, size = [], [], 0
    for f in files:
        for h in f.hunks:
            piece = len(f.path) + 8 + len(h.text())
            if cur and size + piece > limit:
                chunks.append(cur)
                cur, size = [], 0
            cur.append((f, h))
            size += piece
    if cur:
        chunks.append(cur)
    return chunks


def render_chunk(chunk: list) -> str:
    """Render a chunk back to diff text, one file header per file."""
    out, last = [], None
    for f, h in chunk:
        if f.path != last:
            out.append(f"--- a/{f.old_path if not f.is_new else f.path}\n+++ b/{f.path}\n")
            last = f.path
        out.append(h.text())
    return "".join(out)

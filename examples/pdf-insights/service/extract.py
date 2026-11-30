"""Text extraction.

PLACEHOLDER: this reads only literal strings shown with the Tj operator in
uncompressed content streams, which is enough for the example and its tests.
TODO: replace with a real PDF parser (pinned by exact version) before any real use.
"""

import re

_TJ = re.compile(rb"\(((?:\\.|[^\\)])*)\)\s*Tj")


def extract_text(path: str) -> str:
    with open(path, "rb") as fh:
        data = fh.read()
    parts = [m.group(1).decode("latin-1") for m in _TJ.finditer(data)]
    return "\n".join(p.replace("\\(", "(").replace("\\)", ")") for p in parts)

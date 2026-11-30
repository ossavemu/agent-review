"""Fallback field extraction when the model leaves a field empty."""

import re

DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})\b")
TOTAL = re.compile(r"(?i)\btotal\b[^0-9]{0,20}([0-9][0-9.,]*)")
PARTY = re.compile(r"(?i)\b(?:between|from|bill to|seller|buyer)\s*:?\s*([A-Z][\w&.' -]{2,60})")


def extract_fields(text: str, fields=None) -> dict:
    fields = dict(fields or {})
    parties = list(fields.get("parties") or [])
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if not fields.get("title") and len(line) > 3 and line.isupper():
            fields["title"] = line.title()
        elif not fields.get("date"):
            m = DATE.search(line)
            if m:
                fields["date"] = m.group(1)
        if "total" in line.lower() and not fields.get("total"):
            m = TOTAL.search(line)
            if m and "subtotal" not in line.lower():
                fields["total"] = m.group(1).replace(",", "")
            elif m and line.lower().startswith("grand"):
                fields["total"] = m.group(1).replace(",", "")
        for m in PARTY.finditer(line):
            name = m.group(1).strip(" .,")
            if name and name not in parties and len(parties) < 4:
                parties.append(name)
            elif name in parties and len(name) > 40:
                parties[parties.index(name)] = name[:40]
    if parties:
        fields["parties"] = parties
    return fields

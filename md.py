"""Small HTML -> Markdown converter for the LLM-facing files.

It only handles the tags this site uses. Visual components (<figure
class="viz">) become their caption plus a list, and the interactive
simulator becomes its limits table and rules, so a model reading the
markdown gets what the picture shows.
"""
import html
import re

import simulator


def slug(text):
    """GitHub-style heading anchor, so llms.txt can link index.md#slug."""
    s = re.sub(r"[^\w\- ]", "", html.unescape(text).strip().lower())
    return s.replace(" ", "-")


def _inline(s):
    s = re.sub(r'<span class="res[^"]*">(.*?)</span>', r"**\1**", s, flags=re.S)
    s = re.sub(r"<code>(.*?)</code>", lambda m: "`" + m.group(1) + "`", s, flags=re.S)
    s = re.sub(r"<(strong|b)( [^>]*)?>(.*?)</\1>", r"**\3**", s, flags=re.S)
    s = re.sub(r"<(em|i)>(.*?)</\1>", r"*\2*", s, flags=re.S)
    s = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', r"[\2](\1)", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    # Entities stay escaped here: convert() strips tags again later and unescapes once at the end.
    return re.sub(r"\s+", " ", s).strip()


def _spans(li):
    """Text of each top-level span/strong in a component item."""
    parts = re.findall(r"<(span|strong)[^>]*>(.*?)</\1>", li, re.S)
    return [_inline(t) if tag == "span" else "**" + _inline(t) + "**" for tag, t in parts]


def _viz(m):
    fig = m.group(0)
    cap = re.search(r"<figcaption>(.*?)</figcaption>", fig, re.S)
    out = [f"**{_inline(cap.group(1)) if cap else ''}**", ""]
    pill = re.search(r'<div class="pill">(.*?)</div>', fig, re.S)
    if pill:
        out.append(f"Start: {_inline(pill.group(1))}")
    for li in re.findall(r"<li[^>]*>(.*?)</li>", fig, re.S):
        if 'class="reqs"' in li:
            reqs = [_inline(r) for r in re.findall(r'<span class="req">(.*?)</span>', li, re.S)]
            name = re.search(r'<strong class="name">(.*?)</strong>', li, re.S)
            out.append(f"- {' + '.join(reqs)} -> **{_inline(name.group(1))}**")
        else:
            out.append("- " + " · ".join(p for p in _spans(li) if p))
    return "\n\n" + "\n".join(out) + "\n\n"


def _table(m):
    rows = re.findall(r"<tr>(.*?)</tr>", m.group(0), re.S)
    out = []
    for i, r in enumerate(rows):
        cells = [_inline(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)]
        out.append("| " + " | ".join(cells) + " |")
        if i == 0:
            out.append("|" + "---|" * len(cells))
    return "\n\n" + "\n".join(out) + "\n\n"


def _pre(m):
    lang = re.search(r'data-lang="(\w+)"', m.group(1))
    body = re.sub(r"<[^>]+>", "", m.group(2))
    return f"\n\n```{lang.group(1) if lang else 'text'}\n" + html.unescape(body).strip("\n") + "\n```\n\n"


def _stages(m):
    out = []
    for n, t, p in re.findall(r'<div class="n">(.*?)</div><div class="t">(.*?)</div><p>(.*?)</p>', m.group(0), re.S):
        out.append(f"- **{_inline(n)} {_inline(t)}**: {_inline(p)}")
    return "\n\n" + "\n".join(out) + "\n\n"


def convert(fragment):
    s = fragment
    s = re.sub(r"<!--sim:(\w+)-->.*?<!--/sim-->", lambda m: "\n\n" + simulator.markdown(m.group(1)) + "\n\n", s, flags=re.S)
    s = re.sub(r'<figure class="viz.*?</figure>', _viz, s, flags=re.S)
    s = re.sub(r'<div class="stages">.*?</div>\s*</div>', _stages, s, flags=re.S)
    s = re.sub(r"<pre([^>]*)>(.*?)</pre>", _pre, s, flags=re.S)
    s = re.sub(r'<div class="table-wrap">.*?</div>', _table, s, flags=re.S)
    s = re.sub(r'<nav class="(steps|pn)".*?</nav>', "", s, flags=re.S)
    s = re.sub(r"<h3[^>]*>(.*?)</h3>", lambda m: "\n\n### " + _inline(m.group(1)) + "\n\n", s, flags=re.S)
    s = re.sub(r"<h4[^>]*>(.*?)</h4>", lambda m: "\n\n#### " + _inline(m.group(1)) + "\n\n", s, flags=re.S)
    s = re.sub(r"<li><strong>(.*?)</strong><span>(.*?)</span></li>",
               lambda m: "\n1. **" + _inline(m.group(1)) + "** " + _inline(m.group(2)), s, flags=re.S)
    s = re.sub(r"<li>(.*?)</li>", lambda m: "\n- " + _inline(m.group(1)), s, flags=re.S)
    s = re.sub(r"<p[^>]*>(.*?)</p>", lambda m: "\n\n" + _inline(m.group(1)) + "\n\n", s, flags=re.S)
    s = re.sub(r"</?(ul|ol|div|section|span)[^>]*>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t]+\n", "\n", s)
    return re.sub(r"\n{3,}", "\n\n", s).strip() + "\n"

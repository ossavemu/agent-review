"""Small HTML -> Markdown converter for the LLM-facing files.

It only handles the tags this site uses. Inline SVG diagrams become their
<title> and <desc> in text, so a model reading the markdown gets what the
diagram shows.
"""
import html
import re


def _inline(s):
    s = re.sub(r"<code>(.*?)</code>", lambda m: "`" + m.group(1) + "`", s, flags=re.S)
    s = re.sub(r"<(strong|b)>(.*?)</\1>", r"**\2**", s, flags=re.S)
    s = re.sub(r"<(em|i)>(.*?)</\1>", r"*\2*", s, flags=re.S)
    s = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', r"[\2](\1)", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(re.sub(r"\s+", " ", s)).strip()


def _svg(m):
    t = re.search(r"<title[^>]*>(.*?)</title>", m.group(0), re.S)
    d = re.search(r"<desc[^>]*>(.*?)</desc>", m.group(0), re.S)
    title = html.unescape(t.group(1)) if t else "Diagram"
    desc = html.unescape(d.group(1)) if d else ""
    return f"\n\n> **Diagram: {title}.** {desc}\n\n"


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
    body = re.sub(r"<[^>]+>", "", m.group(1))
    return "\n\n```\n" + html.unescape(body).strip("\n") + "\n```\n\n"


def _stages(m):
    out = []
    for n, t, p in re.findall(r'<div class="n">(.*?)</div><div class="t">(.*?)</div><p>(.*?)</p>', m.group(0), re.S):
        out.append(f"- **{_inline(n)} {_inline(t)}**: {_inline(p)}")
    return "\n\n" + "\n".join(out) + "\n\n"


def convert(fragment):
    s = fragment
    s = re.sub(r"<figure class=\"dg\".*?</figure>", _svg, s, flags=re.S)
    s = re.sub(r'<div class="stages">.*?</div>\s*</div>', _stages, s, flags=re.S)
    s = re.sub(r"<pre[^>]*>(.*?)</pre>", _pre, s, flags=re.S)
    s = re.sub(r"<div class=\"table-wrap\">.*?</div>", _table, s, flags=re.S)
    s = re.sub(r'<div class="tabs".*?</div>', "", s, flags=re.S)
    s = re.sub(r"<h3[^>]*>(.*?)</h3>", lambda m: "\n\n### " + _inline(m.group(1)) + "\n\n", s, flags=re.S)
    s = re.sub(r"<li><strong>(.*?)</strong><span>(.*?)</span></li>",
               lambda m: "\n1. **" + _inline(m.group(1)) + "** " + _inline(m.group(2)), s, flags=re.S)
    s = re.sub(r"<li>(.*?)</li>", lambda m: "\n- " + _inline(m.group(1)), s, flags=re.S)
    s = re.sub(r"<p[^>]*>(.*?)</p>", lambda m: "\n\n" + _inline(m.group(1)) + "\n\n", s, flags=re.S)
    s = re.sub(r"</?(ul|ol|div|section|span)[^>]*>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t]+\n", "\n", s)
    return re.sub(r"\n{3,}", "\n\n", s).strip() + "\n"

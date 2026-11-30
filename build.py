#!/usr/bin/env python3
"""Builds the static site (English and Spanish) from content.py.

Output goes next to this file so GitHub Pages can serve the repo root:
  index.html            English (x-default)
  es/index.html         Spanish
  en/flows/*.html       htmz fragments (English)
  es/flujos/*.html      htmz fragments (Spanish)
  sitemap.xml, robots.txt, 404.html

Run: python3 build.py   (stdlib only)
"""
import html
import json
import pathlib
import re

import content as C
import hashlib
import md

ROOT = pathlib.Path(__file__).resolve().parent
BASE = C.BASE_URL.rstrip("/")


def _ver(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:10]


CSS_V = _ver("assets/site.css")
JS_V = _ver("assets/site.js")

HTMZ = """<script>
  function htmz(frame) {
    setTimeout(() => {
      const target = document.querySelector(frame.contentWindow.location.hash || null);
      if (!target) return;
      target.replaceWith(...frame.contentDocument.body.childNodes);
      document.querySelectorAll(".tabs a").forEach((a) =>
        a.classList.toggle("on", a.href === frame.contentWindow.location.href));
    });
  }
</script>
<iframe hidden name="htmz" onload="window.htmz(this)" title="htmz"></iframe>"""

LOGO = ('<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="6" fill="var(--ink)"/>'
        '<path d="M9 17l4.5 4.5L23 11" fill="none" stroke="var(--accent)" stroke-width="3.2" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>')


def e(s):
    return html.escape(s, quote=True)


def head(lang, title, desc, path, alt_path):
    url = BASE + path
    alt = BASE + alt_path
    en_url, es_url = (url, alt) if lang == "en" else (alt, url)
    ld = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": title,
        "description": desc,
        "inLanguage": lang,
        "author": {"@type": "Person", "name": C.AUTHOR, "url": C.AUTHOR_URL},
        "datePublished": C.PUBLISHED,
        "url": url,
        "image": BASE + "/assets/og.png",
    }
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="author" content="{e(C.AUTHOR)}">
<meta name="theme-color" content="#faf9f5" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#141413" media="(prefers-color-scheme: dark)">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{en_url}">
<link rel="alternate" hreflang="es" href="{es_url}">
<link rel="alternate" hreflang="x-default" href="{en_url}">
<link rel="icon" href="{BASE}/assets/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{BASE}/assets/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{BASE}/assets/apple-touch-icon.png">
<link rel="manifest" href="{BASE}/site.webmanifest">
<link rel="alternate" type="text/markdown" href="{BASE}{'/index.md' if lang == 'en' else '/es/index.md'}" title="Markdown version for LLMs">
<link rel="alternate" type="text/plain" href="{BASE}/llms.txt" title="llms.txt: reading route for language models">
<meta name="llms" content="{BASE}/llms.txt">
<meta property="og:type" content="article">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="{'en_US' if lang == 'en' else 'es_CO'}">
<meta property="og:locale:alternate" content="{'es_CO' if lang == 'en' else 'en_US'}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{BASE}/assets/og.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500&display=swap">
<link rel="stylesheet" href="{BASE}/assets/site.css?v={CSS_V}">
<script defer src="{BASE}/assets/site.js?v={JS_V}"></script>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>"""


def topbar(t, lang, alt_path):
    other = "ES" if lang == "en" else "EN"
    links = "".join(f'<a href="#{sid}"><span class="k">[ {k} ]</span>{e(lbl)}</a>' for k, sid, lbl in t["nav"])
    return f"""<header class="topbar"><div class="wrap">
<a class="brand" href="{BASE}{t['path']}">{LOGO}<span>agent-review</span></a>
<nav class="nav" aria-label="{e(t['nav_label'])}">{links}</nav>
<span class="lang-switch"><a href="{BASE}{alt_path}" hreflang="{other.lower()}" lang="{other.lower()}">{other}</a></span>
</div></header>"""


def flow_tabs(t, lang):
    tabs = []
    for i, (slug, label) in enumerate(t["flows"]):
        href = f"{BASE}/{t['flow_dir']}/{slug}.html#flow-panel"
        tabs.append(f'<a href="{href}" target="htmz"{" class=\"on\"" if i == 0 else ""}>{e(label)}</a>')
    first = C.FLOWS[lang][t["flows"][0][0]]
    return f"""<div class="tabs" role="tablist">{''.join(tabs)}</div>
{panel(first)}"""


def panel(body):
    return f'<div id="flow-panel" class="panel">{body}</div>'


def page(lang):
    t = C.T[lang]
    alt = C.T["es" if lang == "en" else "en"]["path"]
    tree = "".join(f'<li><a href="#{sid}">{e(lbl)}</a></li>' for sid, lbl in t["tree"])
    sections = "\n".join(f'<section id="{sid}" aria-labelledby="{sid}-h"><h2 id="{sid}-h">{h}</h2>{body}</section>'
                         for sid, h, body in t["sections"](flow_tabs(t, lang)))
    meta = "".join(f"<div><dt>{e(k)}</dt><dd>{v}</dd></div>" for k, v in t["meta"])
    return f"""{head(lang, t['title'], t['desc'], t['path'], alt)}
<body>
<a class="skip" href="#main">{e(t['skip'])}</a>
{topbar(t, lang, alt)}
<main id="main" class="page">
<div class="hero">
<div class="eyebrow">{e(t['eyebrow'])}</div>
<h1>{e(t['h1'])}</h1>
<p class="sub">{t['sub']}</p>
<dl class="meta">{meta}</dl>
</div>
<div class="grid">
<aside class="tree" aria-label="{e(t['tree_label'])}"><div class="lbl">TREE</div><ol>{tree}</ol>
<div class="bar" aria-hidden="true">&#9608;&#9608;&#9608;&#9608;&#9617;&#9617;&#9617;&#9617;&#9617;&#9617;&#9617;&#9617;</div></aside>
<article>
{sections}
</article>
</div>
<footer class="foot">{t['footer']}</footer>
</main>
{HTMZ}
</body>
</html>
"""


def fragment(lang, slug, body):
    t = C.T[lang]
    canonical = BASE + t["path"] + "#flows"
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="robots" content="noindex">
<link rel="canonical" href="{canonical}"><title>{e(slug)}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="{BASE}/assets/site.css?v={CSS_V}"></head>
<body>{panel(body)}</body></html>
"""


def markdown(lang):
    """The whole page, flows included, as one markdown document."""
    t = C.T[lang]
    secs = t["sections"]("")
    flow_titles = dict(t["flows"])
    parts = [f"# {html.unescape(t['h1'])}\n", f"> {md.convert(t['sub']).strip()}\n",
             f"Canonical: {BASE}{t['path']} · {'Español' if lang == 'en' else 'English'}: "
             f"{BASE}{C.T['es' if lang == 'en' else 'en']['path']}{'index.md' if lang == 'en' else '../index.md'}\n"]
    for sid, h, body in secs:
        parts.append(f"## {html.unescape(h)}\n\n{md.convert(body)}")
        if sid in ("flows", "flujos"):
            for slug, fbody in C.FLOWS[lang].items():
                parts.append(f"### {flow_titles[slug]}\n\n" + re.sub(r"^### .*\n+", "", md.convert(fbody)))
    return "\n".join(parts)


def llms_txt():
    en, es = C.T["en"], C.T["es"]
    route = "\n".join(f"{i}. [{h}]({BASE}/#{sid}): {why} (markdown: {BASE}/index.md)" for i, (h, sid, why) in enumerate(C.LLM_ROUTE, 1))
    return f"""# agent-review

> {html.unescape(en['desc'])}

A static, bilingual (English/Spanish) explainer of a pre-merge AI code review harness: how pull requests are triaged by size, which checks are deterministic, how investigator agents write yes/no probes that an independent decision model scores, how an adjudicator and a code gate turn them into a verdict, and how follow-ups and disputes work. It complements the post-PR process in [A practical guide to shipping with Claude Code]({C.BLOG}). Independent personal project, not affiliated with Anthropic.

## Reading route (fastest path to understand it)

{route}

## Docs

- [Full page, English (markdown)]({BASE}/index.md): every section and every flow, diagrams described in text
- [Página completa, español (markdown)]({BASE}/es/index.md): todas las secciones y flujos, diagramas descritos en texto
- [llms-full.txt]({BASE}/llms-full.txt): both languages in one file

## Optional

- [Skill (SKILL.md)]({C.SKILL}): the workflow that sets this review up in a repository
- [architecture.md]({C.REFS}architecture.md): pipeline contract and limits
- [models.md]({C.REFS}models.md): recommended models and cheaper levers
- [HTML, English]({BASE}/): the visual page with diagrams
- [HTML, español]({BASE}/es/): la página visual con diagramas
- [Inspiration: the work after you open a PR]({C.BLOG})
"""


def write(rel, text):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    print("wrote", rel)


def main():
    write("index.html", page("en"))
    write("es/index.html", page("es"))
    write("en/index.html", f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>agent-review</title><link rel="canonical" href="{BASE}/">
<meta http-equiv="refresh" content="0; url={BASE}/"></head><body><a href="{BASE}/">agent-review</a></body></html>
""")
    for lang in ("en", "es"):
        for slug, body in C.FLOWS[lang].items():
            write(f"{C.T[lang]['flow_dir']}/{slug}.html", fragment(lang, slug, body))
    md_en, md_es = markdown("en"), markdown("es")
    write("index.md", md_en)
    write("es/index.md", md_es)
    write("llms.txt", llms_txt())
    write("llms-full.txt", md_en + "\n\n---\n\n" + md_es)
    write("sitemap.xml", f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
  <url><loc>{BASE}/</loc><lastmod>{C.PUBLISHED}</lastmod>
    <xhtml:link rel="alternate" hreflang="en" href="{BASE}/"/>
    <xhtml:link rel="alternate" hreflang="es" href="{BASE}/es/"/></url>
  <url><loc>{BASE}/es/</loc><lastmod>{C.PUBLISHED}</lastmod>
    <xhtml:link rel="alternate" hreflang="en" href="{BASE}/"/>
    <xhtml:link rel="alternate" hreflang="es" href="{BASE}/es/"/></url>
</urlset>
""")
    write("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /en/flows/\nDisallow: /es/flujos/\nSitemap: {BASE}/sitemap.xml\n# LLM reading route: {BASE}/llms.txt\n")
    write("site.webmanifest", json.dumps({
        "name": "agent-review", "short_name": "agent-review", "start_url": BASE + "/",
        "display": "browser", "background_color": "#faf9f5", "theme_color": "#141413",
        "icons": [{"src": BASE + "/assets/icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": BASE + "/assets/icon-512.png", "sizes": "512x512", "type": "image/png"}]}, indent=2) + "\n")
    write("404.html", f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>404 / agent-review</title><link rel="icon" href="{BASE}/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{BASE}/assets/site.css?v={CSS_V}"></head>
<body><main class="page"><div class="hero"><div class="eyebrow">404</div>
<h1>Not found / No encontrado</h1>
<p class="sub"><a href="{BASE}/">English</a> &middot; <a href="{BASE}/es/">Espa&ntilde;ol</a></p></div></main></body></html>
""")


if __name__ == "__main__":
    main()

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
      const loc = frame.contentWindow.location;
      const target = document.querySelector(loc.hash || null);
      if (!target) return;
      target.replaceWith(...frame.contentDocument.body.childNodes);
      const slug = loc.pathname.split("/").pop().replace(/\\.html$/, "");
      const nav = document.querySelector(".steps");
      nav.querySelectorAll("a").forEach((a) => {
        if (a.dataset.slug === slug) {
          a.setAttribute("aria-current", "true");
          nav.scrollLeft = a.offsetLeft - 16;
        } else a.removeAttribute("aria-current");
      });
      history.replaceState(null, "", "#flow-" + slug);
      const h = document.querySelector("#flow-panel h3");
      if (h) h.focus({ preventScroll: true });
      if (nav.getBoundingClientRect().top < 0) nav.scrollIntoView({ block: "start" });
    });
  }
</script>
<iframe hidden name="htmz" onload="window.htmz(this)" title="htmz"></iframe>"""

LOGO = ('<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="6" fill="var(--ink)"/>'
        '<path d="M9 17l4.5 4.5L23 11" fill="none" stroke="var(--accent)" stroke-width="3.2" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>')


def e(s):
    return html.escape(s, quote=True)


def head(lang, title, desc, path, alt_path, og_alt):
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
        "publisher": {"@type": "Person", "name": C.AUTHOR, "url": C.AUTHOR_URL},
        "datePublished": C.PUBLISHED,
        "dateModified": C.MODIFIED,
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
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
<meta property="og:image:alt" content="{e(og_alt)}">
<meta property="og:locale" content="{'en_US' if lang == 'en' else 'es_CO'}">
<meta property="og:locale:alternate" content="{'es_CO' if lang == 'en' else 'en_US'}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{BASE}/assets/og.png">
<meta name="twitter:image:alt" content="{e(og_alt)}">
<link rel="preload" href="{BASE}/assets/fonts/ibm-plex-sans-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{BASE}/assets/fonts/ibm-plex-mono-500.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{BASE}/assets/site.css?v={CSS_V}">
<script defer src="{BASE}/assets/site.js?v={JS_V}"></script>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>"""


def topbar(t, lang, alt_path):
    other = "ES" if lang == "en" else "EN"
    links = "".join(f'<a href="#{sid}"><span class="k" aria-hidden="true">[ {k} ]</span>{e(lbl)}</a>' for k, sid, lbl in t["nav"])
    return f"""<header class="topbar"><div class="wrap">
<a class="brand" href="{BASE}{t['path']}">{LOGO}<span>agent-review</span></a>
<nav class="nav" aria-label="{e(t['nav_label'])}">{links}</nav>
<span class="lang-switch"><a href="{BASE}{alt_path}" hreflang="{other.lower()}" lang="{other.lower()}">{other}</a></span>
</div></header>"""


def _flow_href(t, slug):
    return f"{BASE}/{t['flow_dir']}/{slug}.html#flow-panel"


def flow_tabs(t, lang):
    tabs = []
    for i, (slug, label) in enumerate(t["flows"]):
        cur = ' aria-current="true"' if i == 0 else ""
        tabs.append(f'<a href="{_flow_href(t, slug)}" target="htmz" data-slug="{slug}"{cur}>'
                    f'<span class="num">{i + 1:02d}</span> <span class="lbl">{e(label)}</span></a>')
    first = t["flows"][0][0]
    return f"""<nav class="steps" aria-label="{e(t['flows_label'])}">{''.join(tabs)}</nav>
<div class="panel-live" aria-live="polite">{panel(lang, first)}</div>"""


def panel(lang, slug):
    """One flow panel: its body plus Prev/Next links to the neighbouring fragments."""
    t = C.T[lang]
    order = [s for s, _ in t["flows"]]
    labels = dict(t["flows"])
    i = order.index(slug)
    body = C.FLOWS[lang][slug].replace("<h3>", '<h3 tabindex="-1">', 1)
    links = []
    if i > 0:
        p = order[i - 1]
        links.append(f'<a class="prev" href="{_flow_href(t, p)}" target="htmz" rel="prev" data-slug="{p}">'
                     f'<span aria-hidden="true">&larr;</span> {i:02d} {e(labels[p])}</a>')
    if i < len(order) - 1:
        n = order[i + 1]
        links.append(f'<a class="next" href="{_flow_href(t, n)}" target="htmz" rel="next" data-slug="{n}">'
                     f'{i + 2:02d} {e(labels[n])} <span aria-hidden="true">&rarr;</span></a>')
    return (f'<div id="flow-panel" class="panel">{body}'
            f'<nav class="pn" aria-label="{e(t["pn_label"])}">{"".join(links)}</nav></div>')


def page(lang):
    t = C.T[lang]
    alt = C.T["es" if lang == "en" else "en"]["path"]
    tree = "".join(f'<li><a href="#{sid}">{e(lbl)}</a></li>' for sid, lbl in t["tree"])
    sections = "\n".join(f'<section id="{sid}" aria-labelledby="{sid}-h"><h2 id="{sid}-h">{h}</h2>{body}</section>'
                         for sid, h, body in t["sections"](flow_tabs(t, lang)))
    meta = "".join(f"<div><dt>{e(k)}</dt><dd>{v}</dd></div>" for k, v in t["meta"])
    return f"""{head(lang, t['title'], t['desc'], t['path'], alt, t['og_alt'])}
<body>
<a class="skip" href="#main">{e(t['skip'])}</a>
{topbar(t, lang, alt)}
<main id="main" class="page">
<div class="hero">
<div class="eyebrow">{e(t['eyebrow'])}</div>
<h1>{e(t['h1'])}</h1>
<p class="sub">{t['sub']}</p>
<dl class="meta">{meta}</dl>
<figure class="hero-art">{C.img("hero", lang, eager=True)}</figure>
</div>
<div class="grid">
<aside class="tree" aria-label="{e(t['tree_label'])}"><div class="lbl" aria-hidden="true">TREE</div><ol>{tree}</ol>
<div class="progress" aria-hidden="true"><span class="track"><span class="fill"></span></span><span class="pct">0%</span></div></aside>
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


def fragment(lang, slug):
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="robots" content="noindex">
<title>{e(dict(C.T[lang]['flows'])[slug])} / agent-review</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="{BASE}/assets/site.css?v={CSS_V}"></head>
<body>{panel(lang, slug)}</body></html>
"""


def flow_title(i, label):
    return f"{i:02d} {html.unescape(label)}"


def markdown(lang):
    """The whole page, flows included, as one markdown document."""
    t = C.T[lang]
    other = "es" if lang == "en" else "en"
    secs = t["sections"]("")
    parts = [f"# {html.unescape(t['h1'])}\n", f"> {md.convert(t['sub']).strip()}\n",
             f"Canonical: {BASE}{t['path']} · {'Español' if lang == 'en' else 'English'}: "
             f"{BASE}{'/es/index.md' if other == 'es' else '/index.md'}\n"]
    for sid, h, body in secs:
        parts.append(f"## {html.unescape(h)}\n\n{md.convert(body)}")
        if sid in ("flows", "flujos"):
            for i, (slug, label) in enumerate(t["flows"], 1):
                fbody = C.FLOWS[lang][slug]
                parts.append(f"### {flow_title(i, label)}\n\n" + re.sub(r"^### .*\n+", "", md.convert(fbody)))
    return "\n".join(parts)


def llms_txt():
    en = C.T["en"]
    heads = {sid: html.unescape(h) for sid, h, _ in en["sections"]("")}
    route = "\n".join(f"- [{heads[sid]}]({BASE}/index.md#{md.slug(heads[sid])}): {why}" for sid, why in C.LLM_ROUTE)
    flows = "\n".join(f"- [{flow_title(i, lbl)}]({BASE}/index.md#{md.slug(flow_title(i, lbl))})"
                       for i, (_, lbl) in enumerate(en["flows"], 1))
    return f"""# agent-review

> {html.unescape(en['desc'])}

A static, bilingual (English/Spanish) explainer of a pre-merge AI code review harness: how pull requests are triaged by size, which checks are deterministic, how investigator agents write yes/no probes that an independent decision model scores, how an adjudicator and a code gate turn them into a verdict, and how follow-ups and disputes work. It complements the post-PR process in [{C.BLOG_TITLE}]({C.BLOG}). The skill writes a repository's rules, config and workflows against a documented contract; the repository also ships a small reference engine (examples/engine) and a worked example setup (examples/pdf-insights). Independent personal project, not affiliated with Anthropic.

## Reading route

{route}

## Flows

{flows}

## Docs

- [Full page, English (markdown)]({BASE}/index.md): every section and every flow, visuals described in text
- [Página completa, español (markdown)]({BASE}/es/index.md): todas las secciones y flujos, visuales descritos en texto
- [llms-full.txt]({BASE}/llms-full.txt): both languages in one file

## Skill

- [SKILL.md]({C.RAW}SKILL.md): the workflow that sets this review up in a repository
- [architecture.md]({C.RAW}references/architecture.md): pipeline contract, config schema, workflow hardening, limits
- [models.md]({C.RAW}references/models.md): recommended models and cheaper levers
- [criteria-template.md]({C.RAW}references/criteria-template.md): the format every rule follows

## Optional

- [HTML, English]({BASE}/): the visual page with the interactive simulator
- [HTML, español]({BASE}/es/): la página visual con el simulador interactivo
- [{C.BLOG_TITLE}]({C.BLOG}): the post this complements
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
        for slug in C.FLOWS[lang]:
            write(f"{C.T[lang]['flow_dir']}/{slug}.html", fragment(lang, slug))
    md_en, md_es = markdown("en"), markdown("es")
    write("index.md", md_en)
    write("es/index.md", md_es)
    write("llms.txt", llms_txt())
    write("llms-full.txt", md_en + "\n\n---\n\n" + md_es)
    write("sitemap.xml", f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
  <url><loc>{BASE}/</loc><lastmod>{C.MODIFIED}</lastmod>
    <xhtml:link rel="alternate" hreflang="en" href="{BASE}/"/>
    <xhtml:link rel="alternate" hreflang="es" href="{BASE}/es/"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="{BASE}/"/></url>
  <url><loc>{BASE}/es/</loc><lastmod>{C.MODIFIED}</lastmod>
    <xhtml:link rel="alternate" hreflang="en" href="{BASE}/"/>
    <xhtml:link rel="alternate" hreflang="es" href="{BASE}/es/"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="{BASE}/"/></url>
</urlset>
""")
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n# LLM reading route: {BASE}/llms.txt\n")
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
<h1>Not found <span lang="es">/ No encontrado</span></h1>
<p class="sub"><a href="{BASE}/">English</a> &middot; <a href="{BASE}/es/" lang="es" hreflang="es">Espa&ntilde;ol</a></p></div></main></body></html>
""")


if __name__ == "__main__":
    main()

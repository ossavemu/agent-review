# agent-review

Static site (English and Spanish) about a pre-merge AI code review harness: its flows and its philosophy. It is a complement to the post-PR process described in [A practical guide to shipping with Claude Code](https://claude.dev/blog/the-work-after-you-open-a-pr/).

Live at https://ossavemu.github.io/agent-review/, served by GitHub Pages from the repository root.

## Build

```sh
python3 build.py                                   # production URLs
SITE_BASE=http://localhost:8765 python3 build.py   # local preview
python3 -m http.server 8765
```

- `content.py`: all the text, in both languages.
- `build.py`: generates `index.html`, `es/index.html`, the htmz fragments, the sitemap, the robots file and the manifest.

Flow details load as fragments with [htmz](https://leanrada.com/htmz/). The main content is static HTML, so search engines index it.

Independent personal project, not affiliated with Anthropic.

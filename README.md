# agent-review

**A skill that sets up a decision-based pre-merge AI code review for your repository**, plus the bilingual site that explains how it works.

- Site (EN): https://ossavemu.github.io/agent-review/
- Sitio (ES): https://ossavemu.github.io/agent-review/es/
- For LLMs: [`llms.txt`](https://ossavemu.github.io/agent-review/llms.txt)

It complements the post-PR process in [A practical guide to shipping with Claude Code](https://claude.dev/blog/the-work-after-you-open-a-pr/). That post splits the work after you open a PR into *find*, *address* and *decide*. This skill builds the *find* step, with a strict hand-off to *decide*.

> Models propose, code decides. Deterministic checks run first. Investigator agents write yes/no probes, an independent decision model scores each probe, an adjudicator turns them into findings with evidence, and a code gate sets the commit status your CI reads.

## Install the skill

```sh
git clone https://github.com/ossavemu/agent-review
mkdir -p ~/.claude/skills
cp -r agent-review/skill/agent-review ~/.claude/skills/
```

Then, in Claude Code, inside the repository you want reviewed:

```
set up an agent review for this repo, with compliance and complexity checks
```

The skill triggers on requests like that and follows its own workflow.

## What the skill does

| Step | Output |
|---|---|
| 1. Inventory | languages, CI jobs, what CI already enforces, written rules, domain rules, generated files, all read from the tree |
| 2. Criteria | `.github/agent-review/criteria.md`: any id not starting with `N-` blocks (including `GEN-*`), `N-*` rules comment, each with a precise `Detect:` and a real `Source:` |
| 3. Config | `config.json`: triage limits, generated globs, split lanes, UI globs calibrated on real PRs, complexity thresholds |
| 4. Ignore and guides | `review-ignore` (plain-data fixtures only), `languages.md` (canonical paths per language) |
| 5. Workflows | label/`@review` review workflow, CI gate job (appended, never reordered), manual eval workflow |
| 6. Evals | 8 to 15 labelled cases from your real code; every confirmed false positive becomes a case |
| 7. Verify | config validation, workflow lint, triage dry runs on real PRs, one live trial on a draft PR, closed unmerged |

> **Status:** the review engine is not published. The skill writes the rules, config, workflows, gate job and evals against the contract in `architecture.md`. To run them you need an engine that implements that contract, or start with the single-vendor variant in `models.md`.

Files: [`SKILL.md`](skill/agent-review/SKILL.md) and its references: [`architecture.md`](skill/agent-review/references/architecture.md) (the pipeline contract), [`models.md`](skill/agent-review/references/models.md) and [`criteria-template.md`](skill/agent-review/references/criteria-template.md).

## Criteria families

| Family | Blocks (`B-*`) | Comments (`N-*`) |
|---|---|---|
| Compliance | personal or sensitive data in logs, telemetry or URLs; records overwritten instead of revised; no audit on access or export; no consent check; undocumented processors | purpose and retention of new fields |
| Languages | Go: `any`, goroutines that never stop, lost `ctx`. TS/React: unsafe casts, effects without cleanup, truthiness on numbers. Dates in UTC | floating promises, stale closures |
| Infrastructure | unpinned actions, `${{ }}` in `run:`, excess permissions, public resources | shell hygiene |
| Business | non-idempotent charges, money as floats, limits defined in several places, text outside i18n | |
| Refactor | complexity ratchet (new or worse function over 15) | deep nesting, flag parameters, god components |
| UI evidence | look changed without before/after screenshots; personal data visible in a screenshot | regressions, raw values where a token exists |

## Models

| Role | Recommended | Cheaper for the same job |
|---|---|---|
| Investigators, adjudicator | Claude Haiku 5.5, effort `medium` ($0.10 / $0.50 per M tokens) | the same model with prompt caching (cached input ~0.1x) and effort `low` for investigators |
| Decision model | Microsoft Decision-1.1 (Azure AI Foundry): a probability per yes/no probe from a different model than the writer; it can misread negations, so the adjudicator verifies borderline cases | Haiku 5.5 answering probes with structured output (one vendor, but self-reported probabilities) |

On a small seeded PR a full review took 41 s and about USD 0.013 of Haiku tokens and web search, excluding the decision model and runner minutes. Larger reviews take minutes and are capped at 15. Details and trade-offs are in [`models.md`](skill/agent-review/references/models.md).

## The site

```sh
python3 build.py                                   # production URLs
SITE_BASE=http://localhost:8765 python3 build.py   # local preview
python3 -m http.server 8765
```

- `content.py`: all the text, in English and Spanish.
- `diagrams.py`: the visual components (HTML and CSS, reflow on phones, light and dark mode).
- `simulator.py`: the interactive size-triage simulator.
- `md.py`: the markdown versions.
- `build.py`: writes the HTML, the [htmz](https://leanrada.com/htmz/) fragments for each flow, `index.md`, `llms.txt`, `llms-full.txt`, the sitemap and robots.

Independent personal project, not affiliated with Anthropic.

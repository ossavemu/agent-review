# agent-review-lite

A small reference implementation of the review engine described in
[`architecture.md`](../../skill/agent-review/references/architecture.md). It exists to
make the contract concrete and runnable: Python 3 standard library only, about
1,400 lines, every rule covered by a test.

It is a teaching reference, not a production engine. Read it, run it, then adapt it
or replace it.

## Run it offline (no key, no cost)

```sh
cd examples/engine
python3 -m unittest discover -s tests -t .

# The worked example: a seeded PR against examples/pdf-insights.
python3 -m engine review --fake \
  --diff ../pdf-insights/sample-pr/pr.diff \
  --base-dir ../pdf-insights --head-dir ../pdf-insights/sample-pr/head \
  --config-dir ../pdf-insights/.github/agent-review \
  --pr-body ../pdf-insights/sample-pr/pr-body.md \
  --head-sha 9c1e4b7 --fixtures ../pdf-insights/sample-pr/fixtures
echo $?   # 1: blocking findings

# Size triage only: band, metrics and split proposal as JSON.
python3 -m engine triage --diff some.diff --config-dir ../pdf-insights/.github/agent-review
```

`--fake` swaps the model provider for `FakeProvider`, which replays the JSON
fixtures in `--fixtures`. Everything else (triage, ratchet, screenshot rule, probe
validation, gate, comment, hidden state) is the same code that runs with a key. The
output is byte-for-byte [`expected-comment.md`](../pdf-insights/sample-pr/expected-comment.md),
and CI checks that.

Exit codes: `0` pass, `1` fail (open blocking findings, or refused by size triage),
`2` incomplete (a model call failed, a budget ran out, or an answer was malformed).

## Run it with a key

```sh
export OPENROUTER_API_KEY=...   # never commit it, never echo it
python3 -m engine review --diff pr.diff --base-dir base --head-dir head \
  --config-dir base/.github/agent-review --pr-body body.md --head-sha "$SHA"
```

Models go through OpenRouter's chat-completions API (`urllib`, no SDK):

| Role | Default | Flag |
|---|---|---|
| Investigators | `anthropic/claude-haiku-5.5` | `--investigator-model` |
| Adjudicator | same as investigators | `--adjudicator-model` |
| Decision model (probes, GRAY triage) | `google/gemini-3-flash-preview`, asked for strict JSON probabilities (JSON schema) | `--decision-model` |

This is a single-gateway variant of the pairing in
[`models.md`](../../skill/agent-review/references/models.md): it keeps the decision
model from a different vendor than the writer, so probabilities are not
self-reported, but the decision model returns a stated probability rather than
calibrated classifier scores. Swap in any model OpenRouter serves.

Follow-up mode: pass the previous comment and the diff since the head it reviewed.

```sh
python3 -m engine review ... --prior-comment previous.md --delta since-last.diff
```

## How it maps to the contract

| Contract step | File | What it does |
|---|---|---|
| Triage | `engine/triage.py` | Measures changed lines, files, hunks, 60k-character chunks and hunks in the densest chunk with the same chunker investigation uses. GREEN reviews; RED refuses; GRAY asks the decision model `mixed`, `risky`, `mechanical` and reviews only when mixed and risky are under 0.50, or mechanical >= 0.75 and risky < 0.50. Any failure refuses. Split proposal: one group per top-level package (two levels under `src/`, `packages/`, ...), tests with the code they test, configured lanes and generated files apart. |
| Deterministic checks | `engine/prechecks.py` | Complexity ratchet for Python with `ast`: 1 + branches, boolean operators, comprehensions, `except`, `with`, `assert`, `match` cases, per function the diff touches. New over threshold or worse over threshold: `B-CPLX-01`; already over and not worse: `N-CPLX-01`; improved: note. Screenshot rule: UI globs from `config.json` (`always`, `exclude`, `conditional` with `line_regex`); no image link in the PR body: `B-UI-01`. |
| Investigate | `engine/pipeline.py`, `engine/models.py` | One call per chunk, 4 in parallel, up to 30 probes each. A probe is dropped unless every field is present, the file is in the chunk and the excerpt is verbatim in the diff. Harness-owned ids are dropped. |
| Decide | same | Batches of 25 probes; one probability per probe; a missing or out-of-range value ends the run as incomplete. |
| Adjudicate | same | Findings cite probe ids; every probe with p >= 0.85 must be cited or dismissed with a reason. |
| Gate | `engine/pipeline.py` `gate()` | Plain code. Any open finding whose id does not start with `N-` blocks. An uncited, undismissed probe at p >= 0.85 becomes a blocking `GEN-UNADJUDICATED`. A dismissal without a reason does not count. Unknown statuses are open. |
| Follow-up | `engine/pipeline.py` | Investigates only the delta and re-verifies each open finding with a resolution probe. `resolved` needs a reason and p < 0.85; `false_positive` needs a collaborator dispute (`--dispute KEY`); `superseded` needs `--accept-criteria` for this exact head and a changed criteria hash. Harness findings are recomputed and resolve when no longer detected. Never re-reports a prior finding as new (same criterion+file+line, only resolution probes, or empty delta). |
| Comment and state | `engine/comment.py` | Markdown verdict, findings with evidence, dismissals, notes and excluded files, plus an HTML comment with JSON: reviewed head, criteria hash, findings. |
| Budgets | `engine/models.py`, `engine/pipeline.py` | 14 requests per stage, 16k output tokens per request, 15 minutes wall clock. Running out ends as incomplete. |

`/agent-review force-large <sha>` maps to `--force-large SHA`; it only applies when
it equals `--head-sha`.

## Limits

- The complexity ratchet covers Python only (the contract's Go and TypeScript
  ratchets need their own parsers). Renames count as new functions.
- No inline review comments: one summary comment per run.
- No GitHub API calls. The example workflow in
  [`../pdf-insights/.github/workflows/agent-review.yml`](../pdf-insights/.github/workflows/agent-review.yml)
  does the plumbing (diff, previous comment, status) with `gh`.
- Investigators get the diff chunk, the criteria and the language guide, but no
  repository tools and no web search. Context the diff does not show is invisible
  to them, so expect fewer and shallower probes than a tool-using investigator.
- No vision pass: the screenshot rule checks that images exist, not what they show.
- `--fake` fixtures are hand-written. They show the mechanics, not model quality;
  measure that with the eval cases on your own code.

## Cost

With `--fake`: nothing. With a key, a review costs one investigator call per
chunk, one decision call per 25 probes and one adjudicator call. A small PR like
the sample is one chunk, so about three calls; check your provider's current prices
before quoting a number. A RED refusal costs nothing; a GRAY triage costs one small
decision call before anything else runs.

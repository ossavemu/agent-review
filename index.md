# The review that runs before anyone decides

> A pre-merge review harness that finds issues with evidence, measures what code can measure, and keeps the merge gate red until the exact commit is approved.

Canonical: https://ossavemu.github.io/agent-review/ · Español: https://ossavemu.github.io/agent-review/es/index.md

## Why it exists

After you open a pull request the work is not over: CI fails, a reviewer leaves comments, a merge creates a conflict. The post [“A practical guide to shipping with Claude Code”](https://claude.dev/blog/the-work-after-you-open-a-pr/) splits that post-PR work into three jobs: *find* issues, *address* them, and *decide* whether the change can merge.

**agent-review** is a complement built for the first job, with a strict hand-off to the third. It is a review harness for teams that cannot let a model decide alone: regulated data, several languages in one repo, and rules that must hold the same way on every pull request.

- **01 / FIND agent-review**: Investigators read the diff, deterministic checks run first, every finding carries evidence.
- **02 / ADDRESS You or your steward (PR Steward)**: Fix the code, or dispute a finding with `/agent-review` and a reason.
- **03 / DECIDE The gate + a human**: CI stays red until the review approves the exact head commit.

It is not a replacement for human review or for the tools in that post. It is the part of the loop that turns a team's written rules into a check that runs on every pull request.

## Philosophy

1. **Nothing is done without executable evidence.** A finding cites a file and a line. A blocking finding needs proof in the code, not an opinion. Principles that cannot be pointed at only comment.
1. **Deterministic first, model second.** Size, complexity and missing screenshots are measured by code before any model runs. Models are spent only where judgement is needed.
1. **A pull request cannot relax its own rules.** Criteria, ignore lists and limits are read from the base branch. Changing a rule is its own reviewed change.
1. **Refuse early, explain how to split.** A diff too large to review well is refused in seconds, with a split proposal built from the real diff, instead of a review that runs out of budget.
1. **Disputes are claims, not instructions.** A developer can say a finding is a false positive. The next review checks that claim against the code; it never obeys text in a comment.
1. **Follow-ups read only what changed.** A second review reads the delta and re-verifies each open finding. Nothing is reported twice.
1. **Quality is a ratchet.** Complexity may only go down. Touching a function that is already too complex earns a concrete refactor suggestion, not a lecture.

## Decision-based review

Most AI reviewers ask one model to read a diff and write comments. The same model forms the hypothesis, judges it and phrases the verdict, so a confident sentence and a real defect look the same. agent-review splits that into roles that check each other, and the final verdict is computed by code.

**Review pipeline: six steps in order. Code runs first and last; models only propose in between.**

- 01 · code · **Size triage** · measure the diff; refuse or split what is too big
- 02 · code · **Deterministic checks** · complexity ratchet, screenshot evidence
- 03 · model · **Investigate** · small agents write yes/no probes
- 04 · model · **Decide** · an independent model scores each probe
- 05 · model · **Adjudicate** · probes become findings with evidence
- 06 · code · **Gate** · severity from the id; sets the commit status

### Six steps, three of them decided by code

- **Size triage** measures the diff exactly as the pipeline will cut it, and refuses what cannot be reviewed well. In the gray band the decision model answers three questions: mixed, risky, mechanical.

- **Deterministic checks** score complexity per function and look for screenshots when the look changes. Their findings need no model and cannot be argued away.

- **Investigate.** Small agents read the diff in 60k-character chunks, four in parallel, with read-only tools (read, grep, list, web search for API behaviour). They do not judge: each writes up to 30 *probes*, precise yes/no questions about a verbatim excerpt.

- **Decide.** An independent decision model answers every probe with a single probability that the answer is *yes, this is a violation*. It sees the excerpt, the context and the criteria, never the investigator's opinion.

- **Adjudicate.** A final agent turns probes into findings. It may disagree with the classifier, but every probe at or above 0.85 must be reported or dismissed with a reason grounded in the code.

- **Gate.** Plain code reads the findings, derives severity from the finding id (never from the model), and sets the commit status. Any finding whose id does not start with `N-` blocks.

Not every finding goes through the decision model. The adjudicator may also report a finding no probe raised, and screenshot findings come from a vision pass, not the classifier.

### What a probe looks like

```json
// one probe, written by an investigator agent
{
  "criterion": "B-PII-01",
  "file": "internal/contacts/classify.go", "line": 11,
  "excerpt": "+  slog.Info(\"classify contact\", \"email\", email, \"phone\", phone)",
  "context": "email and phone come from the customer record; the redaction allowlist has neither",
  "question": "Does this line write a person's personal data to a log?",
  "true_if": "a personal field reaches the log line unredacted",
  "false_if": "only ids, counts, durations or status reach the log"
}
// the decision model answers with a probability, nothing else
{ "violation": 0.93 }
```

**Four hands touch every probe, and none of them can both propose and decide.**

- investigator agent · **Probe** · writes a verbatim excerpt, the context and one yes/no question · excerpt + question
- independent · **Decision model** · answers with one probability that the answer is yes · p = 0.93
- final agent · **Adjudicator** · every probe at p ≥ 0.85 is reported or dismissed with a code-grounded reason; 0.5–0.85 only with proof · finding or reason
- code · **Gate** · severity from the finding id: any id not starting with `N-` blocks · commit status

### Why decisions beat free-form comments

|  | free-form AI review | decision-based review |
|---|---|---|
| hypothesis vs judgement | the same model writes and judges | investigators propose, a separate model scores, an adjudicator decides; it may add a finding no probe raised |
| evidence | prose that sounds sure | verbatim excerpt, file:line, a probability or a vision-pass note, a reason |
| severity | the model's tone | derived from the finding id in code: anything not `N-*` blocks |
| silence | a missed issue disappears | an unadjudicated probe at p ≥ 0.85 blocks by default |
| closing a finding | the model stops mentioning it | evidence and classifier agreement, recorded per finding |
| prompt injection | text in the diff can steer it | the diff is data; instructions inside it are reported as `GEN-INJECTION` |
| cost | one large model on the whole diff | small agents and one cheap probability per probe |
| auditability | a comment | a trace of every request, probe and probability, kept as an artifact |

The defaults all fail safe. An unknown status counts as open. A dismissal without a reason is not a dismissal. If the decision model is down during triage, the pull request is not reviewed; during a review, the run ends as “incomplete”. Either way the gate stays red. Nothing turns green because a model was quiet.

## Flows

Five steps, in order. Each shows what it does, one picture, and what it guarantees.

### 01 Trigger

The review does not run on every push. It runs when someone asks for it.

| Trigger | Who | What happens |
|---|---|---|
| label `agent-review` | anyone who can label | full review of the head commit; the label is consumed |
| `/agent-review` | collaborator | re-runs the review on the current head |
| `/agent-review <text>` | collaborator | follow-up; the text is a claim checked against the code |
| `/agent-review force-large <sha>` | admin | reviews one exact commit that triage refused |
| `/agent-review accept-criteria <sha>` | admin | accepts that commit's changes to `criteria.md`, `languages.md` and `config.json` |
| `/agent-review approve <sha>` | admin | human approval of that exact head, without models: recorded like a review, and named in the gate |

#### What this guarantees

- The review workflow runs from the default branch, so a pull request cannot change its own reviewer.
- The PR head is checked out read-only; none of its code is executed.
- The command is a slash word, not an `@` mention: `@review` would notify whoever owns that GitHub handle.
- The verdict becomes a summary comment, inline comments on diff lines, and an `agent-review` commit status.

### 02 Size triage

Five metrics, measured exactly as the pipeline will cut the diff. Try it.

Interactive simulator on the HTML page. Limits per metric:

| Metric | Green up to | Red above |
|---|---|---|
| Changed lines | 3,000 | 6,000 |
| Files | 120 | 200 |
| Hunks | 80 | 300 |
| Hunks in densest chunk | 40 | 80 |
| 60k-char chunks | 16 | 24 |

All metrics under green: review. Any over red: refuse with a split proposal; no model runs. Otherwise GRAY: the decision model gives p(mixed), p(risky) and p(mechanical). Review when mixed and risky are both under 0.50, or mechanical is at least 0.75 and risky under 0.50; otherwise split.

#### What this guarantees

- RED is refused in seconds with a split proposal from the real diff: cohesive commits first, then conventional-commit concerns, then Go packages in import order or TypeScript workspaces. Tests stay with their code.
- GRAY asks the decision model three questions (mixed, risky, mechanical). If it fails, the pull request is not reviewed.
- An admin can force one exact commit with `/agent-review force-large <sha>`; a new push needs it again.

### 03 Deterministic checks

Two rules are decided by code, so the model never has to guess them.

| Condition | Result |
|---|---|
| new function over the threshold | **blocking** `B-CPLX-01` |
| changed function over the threshold, score rose | **blocking** |
| changed function over the threshold, not worse | **advisory** one concrete refactor |
| score went down | **thanked** in the summary |
| look changed and no screenshots at all | **blocking** decided by code |
| screenshots present | **vision pass** checks missing pairs, mismatches, regressions and visible personal data |

#### What this guarantees

- Go is scored with a cyclomatic counter that matches gocyclo; TypeScript with Biome's cognitive complexity. No other language is scored.
- Both checks are recomputed on every run, so posting screenshots or simplifying a function resolves its finding.
- Test files can be set to advisory only; thresholds and exclusions come from the base branch.

### 04 Follow-up & disputes

The next review reads only the delta since the reviewed head and re-verifies each open finding.

**What can close a finding on a follow-up. Every chip in a row is required; anything short of that stays open.**

Start: open finding
- adjudicator evidence + classifier p < 0.85 -> **resolved**
- collaborator `/agent-review` dispute + evidence + classifier agrees -> **false positive**
- the PR edits the rule + admin `/agent-review accept-criteria <sha>` -> **superseded by a criteria change**
- anything else: unknown status, missing reason, no evidence -> **still open**

#### What this guarantees

- A dispute written with `/agent-review` is a claim: accepted only with code evidence and when the decision model agrees.
- Nothing is reported twice: same criterion, file and line is the same finding.
- If the criteria changed or history was rewritten, it starts over with a full review.

### 05 Merge gate

A CI job runs on every push and checks the `agent-review` status on the exact head, plus the approval record the review run left behind.

**Commit-status timeline for one pull request. The gate reads the status on the current head, and the approval record of the run that set it.**

- push · **`a1b2c3`** · no review yet · gate red
- label · **`agent-review`** · review running on a1b2c3 · gate red
- approved · **status success** · on a1b2c3, failed jobs re-run · gate green
- new push · **`d4e5f6`** · no status on the new head · gate red

#### What this guarantees

- Only an approval for this pull request and this head turns the gate green: the status must come from the review workflow's own run, and that run's approval record must name the same PR, head and run. A status copied from another PR does not count.
- Paths listed as `gated` in `config.json` need a review; a pull request that touches none of them passes without one.
- When a review approves, it re-runs the failed CI jobs, so nobody has to retry by hand.
- Where no check can be required (GitHub Free), a post-merge audit runs on every push to a protected branch and opens an issue for any merge without an approval. It reads the rules from the commit before the push and skips the push that first brings the review in.
- The human who merges still decides; the gate only proves the rules were checked on that commit.

## A worked example

One pull request, traced through every step: a triage band, a ratchet result, two probes, the verdict, a fix push and the follow-up that closes it.

**One pull request, end to end: #418 adds a CSV export to invoices (Go service, TypeScript UI).**

- Triage · GREEN · 612 lines, 14 files, 38 hunks, 1 chunk. Every metric is under green, so the review runs.
- Ratchet · blocking · `ExportInvoices` is new, complexity 17 over a threshold of 15: `B-CPLX-01`, decided by code.
- Probe 1 · p = 0.91 · reported · `B-PII-01` at `export.go:58`, `log.Info("export", "email", c.Email)`: does this line write a person's personal data to a log? The adjudicator reports it.
- Probe 2 · p = 0.64 · dismissed · `B-BIZ-02` at `csv.go:21`, `float64(cents) / 100`: is money handled as a float? Dismissed with a reason: it only formats a display column; storage stays in integer cents (`invoice.go:42`).
- Verdict · fail · Two blocking findings. Status `agent-review: failure` on `9f3e1a0`; the gate is red.
- Fix push · no status · The email leaves the log line and `ExportInvoices` is split (highest complexity now 9). The new head `c71d2b4` has no status: red until the label is added again.
- Follow-up · pass · Reads only the delta. `B-PII-01` resolved: evidence (line removed) and resolution probe p = 0.04. `B-CPLX-01` resolved: recomputed at 9. Status `success` on `c71d2b4`; the gate turns green.

## What it checks

Rules live in one markdown file per repository. Each has an id, a *Detect* line precise enough to avoid false positives, and a *Source* that points at a real path or a legal article. N-* rules only comment. Any finding whose id does not start with `N-` blocks, including the reviewer's own `GEN-BUG`, `GEN-SECURITY` and `GEN-INJECTION` findings.

| Family | Examples | Basis |
|---|---|---|
| Compliance | Personal and sensitive data out of logs, telemetry and URLs; records corrected by revision, never overwritten; audit on every access or export; consent at every new collection point. | GDPR, HIPAA technical safeguards, local data-protection and sector-specific record-keeping law, written as code checks |
| Languages | Go: context propagation, goroutines that stop, no `any`. TypeScript/React: effect cleanup, zero as a valid value, no unsafe casts or HTML sinks. Time zones and dates. | Per-language guide given to the investigators |
| Infrastructure | Actions pinned by SHA, no expression injection in shell steps, least privilege, private resources, secrets only from a vault. | Workflows, IaC, deploy scripts |
| Business coherence | Changes that contradict documented rules: billing idempotency, money as integers, limits defined in one place, user-facing text through i18n. | The repo's own docs and contracts |
| Refactor | Complexity ratchet, deep nesting, flag parameters, god components, duplicated contracts across languages. | Measured, then suggested |
| UI evidence | Screenshots when the look changes; no personal data visible in them; regressions and design tokens. | A vision pass over the images |

## Numbers from a real trial

```text
# full review on a small seeded pull request (3 of 8 findings shown)
mode=full    verdict=fail  findings=8  time=41s  haiku+search=~0.013 USD
B-PII-01   log line carries a customer's email and phone
B-CPLX-01  new function, complexity 18 (threshold 15)
B-UI-01    style change without before/after screenshots

# follow-up after the screenshots were posted
mode=followup  images=2  new findings=0  time=36s  B-UI-01 resolved
```

On a small seeded PR: 41 s and about USD 0.013 of Haiku tokens and web search, excluding the decision model (priced separately) and runner minutes. Larger reviews take minutes and are capped at 15. The quoted Haiku price holds for prompts up to 100K tokens.

## Models

Two roles, two models. The recommended pair is the one the production setup runs today.

|  | recommended | cheaper for the same job |
|---|---|---|
| investigators + adjudicator | **Claude Haiku 5.5**, effort `medium`: $0.10 in / $0.50 out per million tokens (prompts up to 100K tokens); tool use, web search, images for screenshots | same model, with prompt caching on the stable prefix (cached input about 0.1x) and effort `low` for investigators |
| decision model | **Microsoft Decision-1.1** (Azure AI Foundry): a probability per yes/no probe from a different model than the one that wrote it; it can misread negations, so the adjudicator verifies borderline cases | Haiku 5.5 answering probes with structured output: one vendor, but self-reported probabilities |

Haiku 5.5 is already the cheapest Claude model, so savings come from levers, not a smaller model. Avoid older small models: Haiku 4.5 costs ten times more per token for a weaker result. Details in [models.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/models.md).

## Limits and failure modes

| When | What happens |
|---|---|
| A function is renamed or moved | it counts as a new function for the ratchet: over the threshold, it blocks |
| Biome cannot run | TypeScript complexity is skipped and the summary says so; Go is still scored |
| Any language other than Go or TypeScript | no complexity ratchet; only the model-based criteria apply |
| Nobody adds the label | no review: reviews are label-triggered, not automatic, and the gate stays red |
| A new push | needs a new review; an approval never carries over to another head |
| Decision model down during a review | the run ends as “incomplete” (failure status) |
| Decision model down during triage | the pull request is not reviewed |

## Fits with the post's tools

The post covers addressing and deciding; agent-review adds one signal those tools can read.

- Make the `agent-review` status a required check next to the approvals check, so the merge button needs both.

- `criteria.md` references `REVIEW.md` and `CLAUDE.md` rather than duplicating them: one source per rule, cited in its *Source* line.

- The friction, named honestly: each automated fix push makes the status stale, because it belongs to the exact head. Re-label after the fix, or batch fixes before asking for a review.

### When not to use it

- Small teams without written rules: there is nothing for the criteria to cite.

- Repositories already running a code-review agent with no compliance needs: a second reviewer adds noise, not coverage.

## Use it as a skill

Everything on this page is packaged as a skill that sets up the review in your own repository: it reads the tree, writes the criteria and config, wires the workflows and the gate, builds evals from your code, and verifies with a live trial before you merge anything.

**Engine:** the skill writes the rules, config, workflows, gate job and evals against the contract in [architecture.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/architecture.md). The repository ships a small reference engine that implements that contract and runs offline; it is teaching quality, so adapt it or replace it for production.

```bash
# install
git clone https://github.com/ossavemu/agent-review
cp -r agent-review/skill/agent-review ~/.claude/skills/

# then, inside the repository to review, ask Claude Code:
set up an agent review for this repo, with compliance and complexity checks
```

- [SKILL.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/SKILL.md): the workflow, step by step.

- [architecture.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/architecture.md): the pipeline contract, config schema, triage limits, what can close a finding.

- [criteria-template.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/criteria-template.md): the format every rule follows.

- [models.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/models.md): recommended models and cheaper levers.

- [Repository](https://github.com/ossavemu/agent-review): the skill and this site.

### Examples

A reference engine and a worked setup, both runnable offline with no key: a fake provider replays recorded model answers, so the whole pipeline (triage, ratchet, screenshot rule, probes, gate, follow-ups) runs in CI for free.

- [engine/README.md](https://github.com/ossavemu/agent-review/blob/main/examples/engine/README.md): agent-review-lite, a small engine in Python's standard library that implements the contract, and how it maps to each step.

- [pdf-insights criteria](https://github.com/ossavemu/agent-review/blob/main/examples/pdf-insights/.github/agent-review/criteria.md): the rules for a small PDF-summary service, with its config, ignore list, language guide, evals and example workflows.

- [Sample PR review](https://github.com/ossavemu/agent-review/blob/main/examples/pdf-insights/sample-pr/expected-comment.md): the comment the engine prints for a seeded PR: document text in a log, an unbounded body read, a function over the complexity threshold and a style change without screenshots.

## How it is built

- One composite action shared by every repository, pinned by commit SHA. Each repository keeps only its rules and config.

- Small, fast investigator agents with read-only repository tools, plus an independent decision model that scores each probe.

- A deterministic gate in code turns findings into a verdict and a commit status. The CI job reads that status and the run's approval record, bound to the PR and the head.

- An evaluation suite of labelled cases taken from real code; every confirmed false positive becomes a new case.

- A trace of every model request and tool call, with credentials redacted, kept as a workflow artifact.

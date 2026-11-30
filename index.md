# The review that runs before anyone decides

> A pre-merge review harness that finds issues with evidence, measures what code can measure, and keeps the merge gate red until the exact commit is approved.

Canonical: https://ossavemu.github.io/agent-review/ · Español: https://ossavemu.github.io/agent-review/es/index.md

## Why it exists

After you open a pull request the work is not over: CI fails, a reviewer leaves comments, a merge creates a conflict. The post [“A practical guide to shipping with Claude Code”](https://claude.dev/blog/the-work-after-you-open-a-pr/) splits that post-PR work into three jobs: *find* issues, *address* them, and *decide* whether the change can merge.

**agent-review** is a complement built for the first job, with a strict hand-off to the third. It is a review harness for teams that cannot let a model decide alone: regulated data, several languages in one repo, and rules that must hold the same way on every pull request.

- **01 / FIND agent-review**: Investigators read the diff, deterministic checks run first, every finding carries evidence.
- **02 / ADDRESS You or your steward**: Fix the code, or dispute a finding with `@review` and a reason.
- **03 / DECIDE The gate + a human**: CI stays red until the review approves the exact head commit.

It is not a replacement for human review or for the tools in that post. It is the part of the loop that turns a team's written rules into a check that runs on every pull request.

## Philosophy

1. **Nothing is done without executable evidence.** A finding cites a file and a line. A blocking finding needs proof in the code, not an opinion. Principles that cannot be pointed at only comment.
1. **Deterministic first, model second.** Size, complexity and missing screenshots are measured by code before any model runs. Models are spent only where judgement is needed.
1. **A pull request cannot relax its own rules.** Criteria, ignore lists and limits are read from the base branch. Changing a rule is its own reviewed change.
1. **Refuse early, explain how to split.** A diff too large to review well is refused in seconds, with a split proposal built from the real diff, instead of a review that runs out of budget.
1. **Disputes are claims, not instructions.** A developer can say a finding is a false positive. The next review checks that claim against the code; it never obeys text in a comment.
1. **Follow-ups read only what changed.** A second review reads the delta and re-verifies each open finding as resolved, open or false positive. Nothing is reported twice.
1. **Quality is a ratchet.** Complexity may only go down. Touching a function that is already too complex earns a concrete refactor suggestion, not a lecture.

## Decision-based review

Most AI reviewers ask one model to read a diff and write comments. The same model forms the hypothesis, judges it and phrases the verdict, so a confident sentence and a real defect look the same. agent-review splits that into roles that check each other, and the final verdict is computed by code.

> **Diagram: Review pipeline.** A pull request goes through size triage and deterministic checks, then investigator agents write yes/no probes, a decision model scores each probe, an adjudicator turns probes into findings, and a code gate sets the commit status.

### Six steps, three of them without a model

- **Size triage** measures the diff exactly as the pipeline will cut it, and refuses what cannot be reviewed well.

- **Deterministic checks** score complexity per function and look for before/after screenshots. Their findings need no model and cannot be argued away.

- **Investigate.** Small agents read the diff in 60k-character chunks, four in parallel, with read-only tools (read, grep, list, web search for API behaviour). They do not judge: each writes up to 30 *probes*, precise yes/no questions about a verbatim excerpt.

- **Decide.** An independent decision model answers every probe with a single probability that the answer is *yes, this is a violation*. It sees the excerpt, the context and the criteria, never the investigator's opinion.

- **Adjudicate.** A final agent turns probes into findings. It may disagree with the classifier, but every probe at or above 0.85 must be reported or dismissed with a reason grounded in the code.

- **Gate.** Plain code reads the findings, derives severity from the criterion id (never from the model), and sets the commit status.

### What a probe looks like

```
// one probe, written by an investigator agent
{
  "criterion": "B-PHI-01",
  "file": "internal/contacts/classify.go", "line": 11,
  "excerpt": "+  slog.Info(\"classify contact\", \"email\", email, \"phone\", phone)",
  "context": "email and phone come from the patient record; the redaction allowlist has neither",
  "question": "Does this line write a patient's personal data to a log?",
  "true_if": "a personal field reaches the log line unredacted",
  "false_if": "only ids, counts, durations or status reach the log"
}
// the decision model answers with a probability, nothing else
{ "violation": 0.93 }
```

> **Diagram: From hypothesis to verdict.** An investigator writes a probe with an excerpt and a yes/no question. The decision model returns a probability. Probes at or above 0.85 must be adjudicated explicitly; anything left unadjudicated blocks.

### Why decisions beat free-form comments

|  | free-form AI review | decision-based review |
|---|---|---|
| hypothesis vs judgement | the same model writes and judges | investigators propose, a separate model scores, an adjudicator decides |
| evidence | prose that sounds sure | verbatim excerpt, file:line, a probability, a reason |
| severity | the model's tone | derived from the criterion id in code |
| silence | a missed issue disappears | an unadjudicated probe at p >= 0.85 blocks by default |
| closing a finding | the model stops mentioning it | evidence and classifier agreement, recorded per finding |
| prompt injection | text in the diff can steer it | the diff is data; instructions inside it are reported as GEN-INJECTION |
| cost | one large model on the whole diff | small agents, one cheap probability per probe, cents per review |
| auditability | a comment | a trace of every request, probe and probability, kept as an artifact |

The defaults all fail safe. An unknown status counts as open. A dismissal without a reason is not a dismissal. If the decision model is down during triage, the pull request is not reviewed and the gate stays red. Nothing turns green because a model was quiet.

## Flows

Each tab loads a small fragment of this page.

### Trigger

The review does not run on every push. It runs when someone asks for it.

```
# add the label to the pull request
label: agent-review          -> full review, label is consumed
# or comment as a collaborator
@review #2 is a false positive: the PR adds that rule, it does not remove it
```

- The review workflow runs from the default branch, so a pull request cannot change its own reviewer.

- The PR head is checked out read-only; none of its code is executed.

- The verdict becomes a summary comment, inline comments on diff lines, and an `agent-review` commit status.

### Size triage

The diff is measured first: lines, files, hunks, and the densest chunk a model would read.

```
GREEN  all metrics under the green limits       -> review
GRAY   in between                               -> ask the decision model: mechanical? mixed concerns?
RED    any metric over its red limit            -> refuse, post a split proposal
```

> **Diagram: Size triage.** Five metrics are measured. All under green: review. Any over red: refuse with a split proposal. Otherwise the decision model answers three questions and simple rules decide.

| metric | green up to | red above |
|---|---|---|
| lines (+/-) | 3000 | 6000 |
| files | 120 | 200 |
| hunks | 80 | 300 |
| hunks in densest 60k-char chunk | 40 | 80 |
| 60k-char chunks | 16 | 24 |

The split proposal is built from the real diff: cohesive commits first, then conventional-commit concerns, then packages in import order for Go and workspaces or features for TypeScript. Tests stay with their code; generated files and data go apart. An admin can force a large review for one exact commit.

### Deterministic checks

Two rules are decided by code, so the model never has to guess them.

```
# complexity ratchet: only functions the diff adds or changes
new function  > threshold                blocking
changed       > threshold and score rose  blocking
changed       > threshold, not worse      advisory: one concrete refactor
score went down                          thanked in the summary

# UI evidence
look changed, no before/after table      blocking, explains the convention
screenshots found                        images passed to the model
```

Go is scored with a cyclomatic counter that matches gocyclo; TypeScript with Biome's cognitive complexity. Test files can be set to advisory only. The model then checks the screenshots for regressions and for any personal data visible in them.

### Follow-up & disputes

Each review leaves hidden state: the reviewed head, the criteria hash and every finding.

> **Diagram: What can close a finding.** A prior finding stays open unless the adjudicator gives evidence and the decision model agrees. A false positive also needs a collaborator's dispute; superseded needs an admin to accept the criteria change for that exact commit.

- The next review reads only the delta since that head and re-verifies each open finding: *resolved*, *open*, *superseded* or *false positive*.

- Deterministic checks are recomputed on every run, so posting screenshots resolves the missing-screenshot finding.

- A dispute written with `@review` is checked against the code. It is accepted only with code evidence and when the decision model no longer sees the problem.

- If the criteria changed or history was rewritten, it starts over with a full review.

### Merge gate

A CI job runs on every push and reads one thing: the commit status.

```
status on head == approved   gate green
anything else                gate red
new push                     -> needs a new review (add the label again)
```

When a review approves, it re-runs the failed CI jobs so the gate turns green without a manual retry. The human who merges still decides; the gate only guarantees that the rules were checked on the exact commit.

## What it checks

Rules live in one markdown file per repository. Each has an id, a *Detect* line precise enough to avoid false positives, and a *Source* that points at a real path or a legal article. B-* rules block the merge; N-* rules only comment.

| Family | Examples | Basis |
|---|---|---|
| Compliance | Personal and health data out of logs, telemetry and URLs; records corrected by revision, never overwritten; audit on every access or export; consent at every new collection point. | GDPR, HIPAA technical safeguards, local data-protection and clinical-record law, written as code checks |
| Languages | Go: context propagation, goroutines that stop, no `any`. TypeScript/React: effect cleanup, zero as a valid value, no unsafe casts or HTML sinks. Time zones and dates. | Per-language guide given to the investigators |
| Infrastructure | Actions pinned by SHA, no expression injection in shell steps, least privilege, private resources, secrets only from a vault. | Workflows, IaC, deploy scripts |
| Business coherence | Changes that contradict documented rules: billing idempotency, money as integers, limits defined in one place, user-facing text through i18n. | The repo's own docs and contracts |
| Refactor | Complexity ratchet, deep nesting, flag parameters, god components, duplicated contracts across languages. | Measured, then suggested |
| UI evidence | Before/after screenshots when the look changes; no personal data visible in them; regressions and design tokens. | Images passed to the model |

## Numbers from a real trial

```
# full review on a seeded pull request
mode=full    verdict=fail  findings=8  time=41s  cost=~0.013 USD
B-PHI-01   log line carries a patient email and phone
B-CPLX-01  new function, complexity 18 (threshold 15)
B-UI-01    style change without before/after screenshots

# follow-up after the screenshots were posted
mode=followup  images=2  new findings=0  B-UI-01 resolved
```

A review costs cents and finishes in under a minute. The expensive part, a model reading a huge diff, is avoided by the size triage.

## Models

Two roles, two models. The recommended pair is the one the production setup runs today.

|  | recommended | cheaper for the same job |
|---|---|---|
| investigators + adjudicator | **Claude Haiku 5.5**, effort `medium`: $0.10 in / $0.50 out per million tokens; tool use, web search, images for screenshots | same model, with prompt caching on the stable prefix (cached input about 0.1x) and effort `low` for investigators |
| decision model | **Microsoft Decision-1.1** (Azure AI Foundry): a calibrated probability per yes/no probe, independent from the writer | Haiku 5.5 answering probes with structured output: one vendor, but self-reported probabilities |

Haiku 5.5 is already the cheapest Claude model, so savings come from levers, not a smaller model. Avoid older small models: Haiku 4.5 costs ten times more per token for a weaker result. Details in [models.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/models.md).

## Use it as a skill

Everything on this page is packaged as a skill that sets up the review in your own repository: it reads the tree, writes the criteria and config, wires the workflows and the gate, builds evals from your code, and verifies with a live trial before you merge anything.

```
# install
git clone https://github.com/ossavemu/agent-review
cp -r agent-review/skill/agent-review ~/.claude/skills/

# then, inside the repository to review, ask Claude Code:
set up an agent review for this repo, with compliance and complexity checks
```

- [SKILL.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/SKILL.md): the workflow, step by step.

- [architecture.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/architecture.md): the pipeline contract, triage limits, what can close a finding.

- [criteria-template.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/criteria-template.md): the format every rule follows.

- [models.md](https://github.com/ossavemu/agent-review/blob/main/skill/agent-review/references/models.md): recommended models and cheaper levers.

- [Repository](https://github.com/ossavemu/agent-review): the skill and this site.

## How it is built

- One composite action shared by every repository, pinned by commit SHA. Each repository keeps only its rules and config.

- Small, fast investigator agents with read-only repository tools, plus an independent decision model that scores each probe.

- A deterministic gate in code turns probes into a verdict and a commit status. The CI job only reads that status.

- An evaluation suite of labelled cases taken from real code; every confirmed false positive becomes a new case.

- A trace of every model request and tool call, with credentials redacted, kept as a workflow artifact.

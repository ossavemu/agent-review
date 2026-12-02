# Architecture contract

> **Reference implementation:** [`examples/engine/`](https://github.com/ossavemu/agent-review/tree/main/examples/engine) implements this contract in Python's standard library (Python-only complexity ratchet, one summary comment, OpenRouter or an offline fake provider). It is teaching quality: adapt it or replace it for production. [`examples/pdf-insights/`](https://github.com/ossavemu/agent-review/tree/main/examples/pdf-insights) is a full worked setup with a seeded PR and its committed review comment.

The files the skill generates must fit this pipeline. The harness itself is a composite GitHub Action shared by every repository and pinned by commit SHA. Each repository keeps only its rules (`.github/agent-review/`).

## Pipeline

```
full review:  triage -> deterministic checks -> investigate(diff) -> decide -> adjudicate -> gate
follow-up:    triage(delta) -> deterministic checks -> investigate(delta) + verify(open findings)
              -> decide(all probes) -> adjudicate(new findings + status of each prior one) -> gate
```

| Step | Who | Contract |
|---|---|---|
| Triage | code (+ decision model in GRAY) | measures the diff as the pipeline will cut it; GREEN reviews, RED refuses with a split proposal, GRAY asks three questions |
| Deterministic checks | code | complexity ratchet per changed function; before/after screenshots when the look changes; findings need no model |
| Investigate | small agents, read-only tools | diff cut in 60k-character chunks, 4 in parallel, up to 30 probes per chunk; they write probes, never verdicts |
| Decide | independent decision model | one probability per probe that the answer is "yes, violation"; sees excerpt, context and criteria only |
| Adjudicate | one agent | every probe with p >= 0.85 is reported or dismissed with a code-grounded reason; 0.5-0.85 only with proof; may merge duplicates |
| Gate | code | severity from the finding id: any id that does not start with `N-` blocks, including the reviewer's own `GEN-BUG`, `GEN-SECURITY` and `GEN-INJECTION`; open blocking finding -> fail; sets the `agent-review` commit status |

## Probe

```json
{
  "criterion": "B-PII-01",
  "file": "internal/contacts/classify.go", "line": 11,
  "excerpt": "+  slog.Info(\"classify contact\", \"email\", email)",
  "context": "facts established with the tools that the classifier cannot see",
  "question": "Does this line write a person's personal data to a log?",
  "true_if": "a personal field reaches the log unredacted",
  "false_if": "only ids, counts, durations or status reach the log"
}
```

## Size triage defaults

| Metric | Green up to | Red above |
|---|---|---|
| Changed lines (+/-) | 3000 | 6000 |
| Files | 120 | 200 |
| Hunks | 80 | 300 |
| Hunks in the densest 60k-char chunk | 40 | 80 |
| 60k-char chunks | 16 | 24 |

GRAY: the decision model answers `mixed` (independent concerns?), `risky` (security- or behaviour-critical logic in many places?) and `mechanical` (repetitive, generated, moved?). Review when mixed and risky are both under 0.50, or mechanical >= 0.75 and risky < 0.50. Otherwise, or if the model fails, refuse and propose a split. An admin can force one exact commit: `/agent-review force-large <sha>`.

## Closing a finding (follow-ups)

- **resolved**: adjudicator evidence and the decision model's p for the resolution probe under 0.85.
- **false_positive**: additionally requires a collaborator's `/agent-review <text>` dispute.
- **superseded**: the PR edits the criterion and an admin comments `/agent-review accept-criteria <sha>`. accept-criteria covers `criteria.md`, `languages.md` and `config.json` for that exact commit.
- Anything else, including an unknown status or a missing reason, stays open.
- Harness-owned findings (complexity, screenshots) are recomputed every run and resolve when no longer detected.
- A follow-up never re-reports a prior finding as new (same criterion+file+line, only resolution probes, or empty code delta).

Not every finding goes through the decision model: the adjudicator may also report a finding no probe raised, and screenshot findings come from a vision pass, not the classifier.

## config.json (example)

```json
{
  "triage": { "green": { "lines": 3000, "files": 120, "hunks": 80, "dense_hunks": 40, "chunks": 16 },
              "red":   { "lines": 6000, "files": 200, "hunks": 300, "dense_hunks": 80, "chunks": 24 } },
  "generated": ["**/*.gen.go", "web/src/api/generated/**", "**/pnpm-lock.yaml"],
  "layout": { "go": "packages-import-order", "typescript": "workspaces",
              "lanes": ["infra/**", "migrations/**", "docs/**"] },
  "ui": {
    "always": ["web/src/styles/**", "web/src/theme/**", "**/*.css"],
    "exclude": ["**/*.test.tsx", "**/*.stories.tsx"],
    "conditional": [{ "globs": ["web/src/components/**/*.tsx"], "line_regex": "className=|style=\\{" }]
  },
  "complexity": {
    "go":         { "enabled": true, "threshold": 15, "exclude": ["**/*_mock.go"], "advisory_only": ["**/*_test.go"] },
    "typescript": { "enabled": true, "threshold": 15, "exclude": ["**/generated/**"], "advisory_only": ["**/*.test.ts"],
                    "biome_version": "2.1.2" }
  }
}
```

## Commands

PR comments. Disputes count only from collaborators and only after the last review's hidden state marker. Use a slash word, never an `@` mention: `@review` notifies whoever owns that GitHub handle.

| Comment | Who | Effect |
|---|---|---|
| `/agent-review` | collaborator | re-run on the current head |
| `/agent-review <text>` | collaborator | dispute: the text is a claim checked against the code (capped length) |
| `/agent-review force-large <sha>` | admin | review one exact commit that triage refused |
| `/agent-review accept-criteria <sha>` | admin | accept that commit's changes to the rules |
| `/agent-review approve <sha>` | admin | human approval of that exact head: no models, no secrets, no criteria needed; recorded like a review with `approved_by` |

Admin means the commenter's repository permission is `admin`, checked through the API at run time; the comment's `author_association` alone is not enough.

## Approval record and gate

- Every run that approves (review or human) sets the `agent-review` commit status naming its run (`run=<id>`) and uploads an artifact `agent-review-approval-<pr>-<run_id>` with `approval.json`: `{pr, head, verdict, run_id}`, plus `approved_by` and `mode: "human"` for a human approval.
- The gate passes only when the newest `agent-review` status on the head is a `success` set by the workflow bot, the run it names is the review workflow's own run (`pull_request_target` or `issue_comment`), and that run's `approval.json` names the same PR, head and run with verdict `pass`. A status replayed from another PR's run fails.
- The gate waits for the artifact only while the named run is still in progress.
- `gated` in `config.json` (read from the base branch) lists the paths that need a review: a plain path covers itself and everything under it, globs match too. Missing means every path. Renames count on both sides. If the list cannot be read, everything is gated (fail-safe).
- Bootstrap: while the base branch has no review workflow, the gate skips with a warning.

## Post-merge audit

Where no check can be made required (GitHub Free), the merge button stays usable with a red gate, so a workflow on `push` to each protected branch audits after the fact:

- Rules come from the commit **before** the push, so a merged PR cannot weaken the check that audits its own merge.
- If that commit had no `criteria.md` or no review workflow, nothing could have approved the push: skip (the push that introduces the review).
- Find the merged PR through the commit's associated pulls. GitHub links them asynchronously, so retry an empty answer for about a minute before calling the push direct.
- Run the same gate logic on the merged PR's head. On failure, comment on the PR and open an issue labelled `agent-review-bypass`. If the audit itself cannot finish, it still opens one issue saying the push was not audited.

## Workflow hardening (`pull_request_target`)

- Never execute PR code: check the head out read-only, as data; no install, build or test step on it.
- `actions/checkout` with `persist-credentials: false`.
- Model secrets only in the one trusted step that runs the harness from the default branch, never in a step that touches PR files as code.
- Pin every action by commit SHA; least-privilege `permissions:`.

## Limits

- Renames and moves count as new functions for the ratchet.
- If Biome cannot run, TypeScript complexity is skipped with a note in the summary; complexity covers Go and TypeScript only.
- Reviews are label- or comment-triggered, not automatic; every push needs a new review or approval.
- Decision-model outage: during a review the run ends as "incomplete" (failure status); during triage the PR is not reviewed.

## Budgets

Per stage: 14 model requests, 4 web searches, 16k output tokens per request; 15 minutes wall clock per review. A review that runs out ends as "incomplete" (failure status), never as a crash.

## Models

See `models.md`.

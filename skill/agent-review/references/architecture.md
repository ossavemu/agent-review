# Architecture contract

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
| Gate | code | severity from the criterion id (`B-*` blocks, `N-*` comments); open blocking finding -> fail; sets the `agent-review` commit status |

## Probe

```json
{
  "criterion": "B-PHI-01",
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
- **false_positive**: additionally requires a collaborator's `@review` dispute.
- **superseded**: the PR edits the criterion and an admin comments `/agent-review accept-criteria <sha>`.
- Anything else, including an unknown status or a missing reason, stays open.
- Harness-owned findings (complexity, screenshots) are recomputed every run and resolve when no longer detected.
- A follow-up never re-reports a prior finding as new (same criterion+file+line, only resolution probes, or empty code delta).

## Budgets

Per stage: 14 model requests, 4 web searches, 16k output tokens per request; 15 minutes wall clock per review. A review that runs out ends as "incomplete" (failure status), never as a crash.

## Models

See `models.md`.

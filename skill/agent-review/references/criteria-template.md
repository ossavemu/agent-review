# <project> agent review criteria

Apply these only to lines the diff adds or changes. Do not repeat what CI
already enforces (see "Already enforced by CI"). Cite the criterion id in
every finding.

- Complexity threshold: 15 per function (harness-measured). B-CPLX-01 and
  B-UI-01 are decided by the harness; never report them yourself.

## BLOCKING

**B-<FAMILY>-<NN>**: <one sentence rule, stated as what must hold>.
Detect: <exact signal on an added or changed line: call, field, config key, pattern>. <What is NOT a finding, when a naive reader would think it is>.
Source: <real path in the repo>; <law and article, for compliance rules>; owner rule.

## NON-BLOCKING

**N-<FAMILY>-<NN>**: <rule>.
Detect: <signal>.
Source: <path>.

## Already enforced by CI (do not report)

- <check>: `<job name>` (<tool and config path>).

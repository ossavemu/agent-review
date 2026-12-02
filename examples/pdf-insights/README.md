# pdf-insights (example target service)

A deliberately small service used to show a complete agent-review setup. Upload a
PDF, get a short summary and a few key fields as JSON. Python 3 standard library
only. Not meant for real documents: text extraction is a placeholder (see
`service/extract.py`).

```sh
cd examples/pdf-insights
LLM_API_KEY=... python3 -m service.app      # serves the UI and POST /api/insights on port 8080
python3 -m unittest discover -s tests -t .   # offline tests
```

| Path | What |
|---|---|
| `service/app.py` | HTTP server: type and size checks before reading, temp file deleted in `finally`, idempotent retries by `Idempotency-Key` |
| `service/insights.py` | one model call per request, input clipped, document passed as delimited data, output allow-listed |
| `service/settings.py` | every limit and cost cap |
| `static/` | the UI (for the screenshot rule) |

## Processors

Document text leaves the service only to the model endpoint in `LLM_ENDPOINT`
(default: OpenRouter chat completions), clipped to `MAX_INPUT_CHARS`. Nothing is
stored: the upload is deleted when the request ends and only the JSON result is
kept, in memory, for idempotent retries. Extracted fields (`title`, `date`,
`parties`, `total`) are returned to the caller and not stored.

## The review setup

| Path | What |
|---|---|
| [`.github/agent-review/criteria.md`](.github/agent-review/criteria.md) | the rules: compliance, security, Python, business, refactor and UI evidence |
| [`.github/agent-review/config.json`](.github/agent-review/config.json) | triage limits, generated globs, lanes, UI globs, complexity threshold |
| [`.github/agent-review/review-ignore`](.github/agent-review/review-ignore) | plain-data fixtures excluded from review |
| [`.github/agent-review/languages.md`](.github/agent-review/languages.md) | canonical paths and idioms for investigators |
| [`.github/agent-review/evals/`](.github/agent-review/evals/) | labelled cases: three violations and one clean change |
| [`.github/workflows/agent-review.yml`](.github/workflows/agent-review.yml) | example review workflow (label or `/agent-review`, hardened `pull_request_target`) |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | example CI with the gate job before the aggregate `ok` job |

These workflows live under `examples/`, so GitHub does not run them in this
repository. In the service's own repository they go in `.github/workflows/`; the
engine checkout is pinned to a commit of this repository (bump it deliberately),
then add the `OPENROUTER_API_KEY` secret and create the `agent-review` label.

## The sample pull request

[`sample-pr/`](sample-pr/) holds a realistic PR against this service with four
seeded problems:

1. the extraction log line now includes the first 200 characters of document text (`B-PRIV-01`);
2. a new drag-and-drop path reads the body before the size check (`B-SEC-02`, merged with `B-PRIV-03`);
3. a new fallback field extractor with complexity 23 (`B-CPLX-01`, harness);
4. a style change with no screenshots in the description (`B-UI-01`, harness), plus a raw color that duplicates a CSS variable (`N-UI-01`, comment only).

`pr.diff` is the PR, `head/` holds the changed files at the PR head, `pr-body.md`
its description, `fixtures/` the model answers the `FakeProvider` replays, and
[`expected-comment.md`](sample-pr/expected-comment.md) the comment the engine
prints. Reproduce it with the command in the [engine README](../engine/README.md).

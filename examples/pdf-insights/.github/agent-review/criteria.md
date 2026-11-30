# pdf-insights agent review criteria

Apply these only to lines the diff adds or changes. Do not repeat what CI
already enforces (see "Already enforced by CI"). Cite the criterion id in
every finding.

- Complexity threshold: 15 per function (harness-measured). B-CPLX-01 and
  B-UI-01 are decided by the harness; never report them yourself.
- The service handles documents uploaded by users. Treat the document bytes,
  the extracted text, and every field extracted from it (names, dates,
  amounts, parties) as user data.

## BLOCKING

### Compliance

**B-PRIV-01**: Document text and extracted fields never reach logs, error messages, metrics or exception text.
Detect: a `log.*`, `logging.*`, `print`, `raise ...(f"...")` or response `error` value on an added line that includes `text`, a slice of it, `data`, `result["fields"]` or any value derived from them. Request ids, byte counts, character counts, durations and status codes are NOT findings.
Source: `service/app.py` (`process` logs only counts); owner rule "no document content in logs".

**B-PRIV-02**: Uploaded bytes and temporary files are deleted when the request ends, on success and on error.
Detect: an added `tempfile.mkstemp`, `NamedTemporaryFile(delete=False)`, `open(..., "wb")` or write to a persistent directory without a matching `os.remove` in a `finally` (or a context manager that deletes). Caching the JSON result by request id in `_done` is NOT a finding: it holds the summary, not the upload.
Source: `service/app.py` (`process`, `finally: os.remove(path)`); retention statement in `static/index.html`.

**B-PRIV-03**: Size and type limits are checked before any byte of the document is parsed.
Detect: an added call to `extract_text`, a parser, or `process` on a path where `Content-Type` was not checked against `settings.ALLOWED_TYPES` and `Content-Length` was not checked against `settings.MAX_UPLOAD_BYTES` first. Checking the `%PDF-` magic after the size check is the expected order, NOT a finding.
Source: `service/app.py` (`do_POST`), `service/settings.py`.

**B-PRIV-04**: Document text is sent only to the processor documented in the README ("Processors").
Detect: an added HTTP call, SDK client, webhook, queue or analytics call that sends `text`, `data` or extracted fields to an endpoint other than `settings.LLM_ENDPOINT`, or a change of `LLM_ENDPOINT`'s default without a README change in the same diff.
Source: `service/insights.py`, `README.md` ("Processors").

**B-PRIV-05**: Document content is passed to the model as delimited data, never as instructions, and model output is never executed or trusted as code.
Detect: an added prompt that concatenates `text` into the system message or outside the `<document>` delimiters; `eval`, `exec`, `subprocess` or a URL fetch driven by model output; output fields used without the `_parse` allow-list.
Source: `service/insights.py` (`SYSTEM`, `_parse`).

### Security

**B-SEC-01**: Client-supplied file names are never used to build a filesystem path.
Detect: `X-Filename`, `safe_name(...)` output or any request header joined into `os.path.join`, `open`, `Path(...)` or a shell command. Passing the name through `safe_name` and only echoing it in the JSON response is NOT a finding.
Source: `service/app.py` (`safe_name`, `tempfile.mkstemp`).

**B-SEC-02**: Every read of the request body is bounded by a checked `Content-Length` no larger than `settings.MAX_UPLOAD_BYTES`.
Detect: an added `self.rfile.read(...)`, `self.rfile.readline()` or loop over `self.rfile` that can run before, or without, the `0 < length <= MAX_UPLOAD_BYTES` check.
Source: `service/app.py` (`do_POST`).

**B-SEC-03**: The LLM call has a timeout and a bounded number of retries.
Detect: an added `urlopen`, HTTP client or SDK call to the model without `timeout=settings.LLM_TIMEOUT_SECONDS`, or a retry loop not bounded by `settings.LLM_RETRIES`.
Source: `service/insights.py`, `service/settings.py`.

### Languages (Python)

**B-PY-01**: No bare `except:` and no `except BaseException:` that swallows the error.
Detect: an added `except:` or `except BaseException:` without a re-raise. `except SomeError:` with a specific class is NOT a finding.
Source: owner rule; `languages.md`.

**B-PY-02**: Blocking calls other than the LLM call (sockets, subprocess, queues, locks) pass a timeout.
Detect: an added `subprocess.run/check_output`, `socket.create_connection`, `queue.get`, `lock.acquire` or `urlopen` without `timeout=`.
Source: `languages.md`.

**B-PY-03**: No mutable default arguments.
Detect: an added `def f(..., x=[])`, `x={}`, `x=set()` or a default built by a call that returns a mutable object. `x=None` followed by `x = x or {}` is the expected pattern, NOT a finding.
Source: `languages.md`.

### Business

**B-BIZ-01**: The per-request cost cap holds: model input is clipped to `settings.MAX_INPUT_CHARS`, output to `settings.MAX_OUTPUT_TOKENS`, and those limits are defined only in `service/settings.py`.
Detect: an added model call without the clip or `max_tokens`, a second model call per request, or a numeric limit for input or output defined outside `settings.py`.
Source: `service/insights.py`, `service/settings.py`.

**B-BIZ-02**: A retried request with the same `Idempotency-Key` is not processed or billed twice.
Detect: an added upload path that calls `process` or `summarize` without checking `_done` for the request id first, or that stores results under a different key than the one it checked.
Source: `service/app.py` (`_done`), `service/insights.py` (`Idempotency-Key` header).

### Refactor and UI (harness-owned)

**B-CPLX-01**: A new function, or a function made more complex, stays at or under 15. Decided by the harness.

**B-UI-01**: A change to the look ships with before/after screenshots in the PR description. Decided by the harness.

## NON-BLOCKING

**N-PRIV-01**: A new extracted field states its purpose and that it is not stored.
Detect: a new key in `insights.FIELDS` or in the dict returned by an extraction helper without a comment or README line about its purpose.
Source: `README.md`.

**N-REF-01**: Nesting deeper than four levels in new code.
Detect: an added line indented more than four blocks inside a function.
Source: owner rule.

**N-UI-01**: Use the CSS custom properties in `:root` instead of raw values.
Detect: an added hex, `rgb()` or `hsl()` color in `static/style.css` that equals a value already defined in `:root`.
Source: `static/style.css` (`:root`).

**N-CPLX-01**: A function already over the threshold was touched without being made worse. Decided by the harness.

## Already enforced by CI (do not report)

- Syntax errors in Python files: `compile` (`python -m py_compile` in `ci.yml`).
- Unit tests: `test` (`python -m unittest` in `ci.yml`).

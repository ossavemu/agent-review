## agent-review: FAIL

Head `9c1e4b7` · full review · criteria `5661331249c6` · triage **GREEN** (70 lines, 3 files, 6 hunks, 1 chunk(s), 6 hunks in the densest chunk)

### Blocking (4)

| Id | Where | Finding |
|---|---|---|
| `B-CPLX-01` | `service/fields.py:10` | New function `extract_fields` has complexity 23 (threshold 15) |
| `B-UI-01` | `static/style.css:37` | The look changed but the PR description has no before/after screenshots |
| `B-PRIV-01` | `service/app.py:35` | The log line now includes the first 200 characters of the extracted document text |
| `B-SEC-02` | `service/app.py:100` | The octet-stream path reads the body with the client's Content-Length before any MAX_UPLOAD_BYTES check, and parses it without the type check |

<details><summary><code>B-CPLX-01</code> service/fields.py:10</summary>

```
`extract_fields` at service/fields.py:10: new, complexity 23 > 15
```

</details>
<details><summary><code>B-UI-01</code> static/style.css:37</summary>

```
UI files changed: static/style.css
```

</details>
<details><summary><code>B-PRIV-01</code> service/app.py:35</summary>

```
log.info("request %s: extracted %d chars: %r", request_id, len(text), text[:200])
`text` comes from extract_text(path); text[:200] is formatted into the log record.
```

</details>
<details><summary><code>B-SEC-02</code> service/app.py:100</summary>

```
data = self.rfile.read(int(self.headers.get("Content-Length", "0")))
do_POST returns self._upload_raw() before `if length <= 0 or length > settings.MAX_UPLOAD_BYTES`; process() then parses the bytes (also B-PRIV-03).
```

</details>

### Comments, non-blocking (1)

| Id | Where | Finding |
|---|---|---|
| `N-UI-01` | `static/style.css:42` | Raw #2456c9 duplicates --accent; use var(--accent) |

### Probes

8 written, 5 at p >= 0.85, 1 dismissed.

| Probe | Criterion | p | Dismissed because |
|---|---|---|---|
| P1.4 | `B-SEC-01` | 0.88 | safe_name() strips directories and characters outside [A-Za-z0-9._-]; `name` is only echoed in the JSON response and the temp path comes from tempfile.mkstemp. |

<!-- agent-review-state {"criteria_hash":"5661331249c6","findings":[{"evidence":"`extract_fields` at service/fields.py:10: new, complexity 23 \u003e 15","file":"service/fields.py","id":"B-CPLX-01","key":"B-CPLX-01:service/fields.py:10","line":10,"owner":"harness","status":"open","title":"New function `extract_fields` has complexity 23 (threshold 15)"},{"evidence":"UI files changed: static/style.css","file":"static/style.css","id":"B-UI-01","key":"B-UI-01:static/style.css:37","line":37,"owner":"harness","status":"open","title":"The look changed but the PR description has no before/after screenshots"},{"evidence":"log.info(\"request %s: extracted %d chars: %r\", request_id, len(text), text[:200])\n`text` comes from extract_text(path); text[:200] is formatted into the log record.","file":"service/app.py","id":"B-PRIV-01","key":"B-PRIV-01:service/app.py:35","line":35,"owner":"model","status":"open","title":"The log line now includes the first 200 characters of the extracted document text"},{"evidence":"data = self.rfile.read(int(self.headers.get(\"Content-Length\", \"0\")))\ndo_POST returns self._upload_raw() before `if length \u003c= 0 or length \u003e settings.MAX_UPLOAD_BYTES`; process() then parses the bytes (also B-PRIV-03).","file":"service/app.py","id":"B-SEC-02","key":"B-SEC-02:service/app.py:100","line":100,"owner":"model","status":"open","title":"The octet-stream path reads the body with the client's Content-Length before any MAX_UPLOAD_BYTES check, and parses it without the type check"},{"evidence":"border: 2px dashed #2456c9;","file":"static/style.css","id":"N-UI-01","key":"N-UI-01:static/style.css:42","line":42,"owner":"model","status":"open","title":"Raw #2456c9 duplicates -\u002daccent; use var(-\u002daccent)"}],"head":"9c1e4b7","verdict":"fail"} -->

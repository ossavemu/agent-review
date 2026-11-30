# pdf-insights language guide

Python 3, standard library only.

| Concern | Canonical place | Notes |
|---|---|---|
| Limits and cost caps | `service/settings.py` | the only place numeric limits are defined |
| Logging | `log = logging.getLogger("pdf_insights")` in each module | log request ids and counts, never document content |
| Request validation | `service/app.py` `do_POST` | type, then size, then read, then `%PDF-` magic |
| File names | `service/app.py` `safe_name` | display only; temp files come from `tempfile.mkstemp` |
| Outbound HTTP | `service/insights.py` `summarize` | `urllib.request.urlopen(..., timeout=settings.LLM_TIMEOUT_SECONDS)` |
| Model output | `service/insights.py` `_parse` | allow-list of fields, truncated strings |
| Static UI | `static/index.html`, `static/style.css` | colors come from `:root` custom properties |

Idioms expected in new code:

- `except SpecificError:`; never a bare `except:`.
- `def f(x=None): x = x or {}`; never a mutable default.
- Every blocking call passes `timeout=`.

import unittest

from engine.comment import parse_state, render
from engine.config import Rules
from engine.models import FakeProvider
from engine.pipeline import review
from tests.helpers import write_tree

HEAD = {"svc/a.py": "import logging\nlog = logging.getLogger()\nlog.info('doc %s', text)\nx = 1\ny = 2\n"}
KEY = "B-PRIV-01:svc/a.py:3"
PRIOR_MODEL = {"key": KEY, "id": "B-PRIV-01", "file": "svc/a.py", "line": 3, "title": "document text in log",
               "evidence": "log.info('doc %s', text)", "owner": "model", "status": "open"}
FULL = ("--- a/svc/a.py\n+++ b/svc/a.py\n@@ -1,4 +1,5 @@\n import logging\n log = logging.getLogger()\n"
        "+log.info('doc %s', text)\n x = 1\n y = 2\n")
DELTA = "--- a/svc/a.py\n+++ b/svc/a.py\n@@ -3,3 +3,3 @@\n log.info('doc %s', text)\n-x = 0\n+x = 1\n y = 2\n"
RULES = Rules({"ui": {"always": ["**/*.css"]}}, criteria="v1")


def state(*findings, criteria_hash=None):
    return {"head": "aaa", "criteria_hash": criteria_hash or RULES.criteria_hash, "findings": list(findings)}


def run(prior, delta=DELTA, data=None, **kw):
    head = write_tree(HEAD)
    fake = FakeProvider(data=data or {})
    return review(FULL, kw.pop("rules", RULES), fake, base_dir=head, head_dir=head, head_sha="bbb",
                  prior_state=prior, delta_text=delta, **kw)


def same_key_probe():
    return {"criterion": "B-PRIV-01", "file": "svc/a.py", "line": 3, "excerpt": "log.info('doc %s', text)",
            "context": "c", "question": "q", "true_if": "t", "false_if": "f"}


class FollowUpTests(unittest.TestCase):
    def test_same_criterion_file_line_is_not_new(self):
        data = {"investigate": {"chunks": [[same_key_probe()]]},
                "decide": {"p": {KEY: 0.95, "resolve:" + KEY: 0.95}},
                "adjudicate": {"findings": [{"id": "B-PRIV-01", "file": "svc/a.py", "line": 3, "title": "again",
                                             "evidence": "e", "probes": [KEY]}]}}
        rv = run(state(PRIOR_MODEL), data=data)
        keys = [f["key"] for f in rv.findings]
        self.assertEqual(keys.count(KEY), 1)
        self.assertFalse(any(f.get("new") for f in rv.findings if f["key"] == KEY))
        self.assertEqual(rv.unadjudicated, [])
        self.assertEqual(rv.verdict, "fail")  # still open: no resolution claimed

    def test_finding_from_resolution_probe_only_is_not_new(self):
        data = {"decide": {"p": {"resolve:" + KEY: 0.9}},
                "adjudicate": {"findings": [{"id": "GEN-BUG", "file": "svc/a.py", "line": 4, "title": "t",
                                             "evidence": "e", "probes": ["resolve:" + KEY]}]}}
        rv = run(state(PRIOR_MODEL), data=data)
        self.assertNotIn("GEN-BUG", [f["id"] for f in rv.findings])

    def test_empty_delta_reports_nothing_new(self):
        data = {"decide": {"p": {"resolve:" + KEY: 0.1}},
                "adjudicate": {"findings": [{"id": "GEN-BUG", "file": "svc/a.py", "line": 5, "title": "t",
                                             "evidence": "e", "probes": []}],
                               "prior": [{"key": KEY, "status": "resolved", "reason": "line now logs a count"}]}}
        rv = run(state(PRIOR_MODEL), delta="", data=data)
        self.assertNotIn("GEN-BUG", [f["id"] for f in rv.findings])
        self.assertEqual([f["status"] for f in rv.findings if f["key"] == KEY], ["resolved"])
        self.assertEqual(rv.verdict, "pass")

    def test_resolved_needs_low_p_and_a_reason(self):
        cases = [(0.1, "resolved", "fixed in head", "resolved"),
                 (0.9, "resolved", "fixed in head", "open"),     # decision model still sees it
                 (0.1, "resolved", "", "open"),                  # no reason
                 (0.1, "fixed", "fixed in head", "open")]        # unknown status
        for p, status, reason, expected in cases:
            with self.subTest(p=p, status=status, reason=reason):
                data = {"decide": {"p": {"resolve:" + KEY: p}},
                        "adjudicate": {"prior": [{"key": KEY, "status": status, "reason": reason}]}}
                rv = run(state(PRIOR_MODEL), delta="", data=data)
                [f] = [f for f in rv.findings if f["key"] == KEY]
                self.assertEqual(f["status"], expected)

    def test_false_positive_needs_a_dispute(self):
        data = {"decide": {"p": {"resolve:" + KEY: 0.9}},
                "adjudicate": {"prior": [{"key": KEY, "status": "false_positive", "reason": "text is a constant"}]}}
        without = run(state(PRIOR_MODEL), delta="", data=data)
        with_dispute = run(state(PRIOR_MODEL), delta="", data=data, disputes={KEY})
        self.assertEqual([f["status"] for f in without.findings], ["open"])
        self.assertEqual([f["status"] for f in with_dispute.findings], ["false_positive"])

    def test_superseded_needs_accept_criteria_for_this_head_and_changed_criteria(self):
        data = {"decide": {"p": {"resolve:" + KEY: 0.9}},
                "adjudicate": {"prior": [{"key": KEY, "status": "superseded", "reason": "rule narrowed"}]}}
        new_rules = Rules(RULES.config, criteria="v2")
        ok = run(state(PRIOR_MODEL), delta="", data=data, rules=new_rules, accept_criteria="bbb")
        wrong_sha = run(state(PRIOR_MODEL), delta="", data=data, rules=new_rules, accept_criteria="ccc")
        same_rules = run(state(PRIOR_MODEL), delta="", data=data, accept_criteria="bbb")
        self.assertEqual(ok.findings[0]["status"], "superseded")
        self.assertEqual(wrong_sha.findings[0]["status"], "open")
        self.assertEqual(same_rules.findings[0]["status"], "open")

    def test_harness_finding_resolves_when_no_longer_detected(self):
        prior_ui = {"key": "B-UI-01:web/a.css:1", "id": "B-UI-01", "file": "web/a.css", "line": 1,
                    "title": "no screenshots", "evidence": "", "owner": "harness", "status": "open"}
        rv = run(state(prior_ui), delta="")
        self.assertEqual(rv.findings[0]["status"], "resolved")
        self.assertEqual(rv.verdict, "pass")

    def test_state_round_trips_through_the_comment(self):
        data = {"decide": {"p": {"resolve:" + KEY: 0.9}}}
        rv = run(state(PRIOR_MODEL), delta="", data=data)
        parsed = parse_state(render(rv))
        self.assertEqual(parsed["head"], "bbb")
        self.assertEqual([f["key"] for f in parsed["findings"]], [KEY])


if __name__ == "__main__":
    unittest.main()

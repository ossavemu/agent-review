"""The example PR against pdf-insights, reviewed offline with the FakeProvider."""

import contextlib
import io
import json
import os
import re
import unittest

from engine import cli
from engine.comment import parse_state
from engine.config import Rules
from engine.diff import parse_diff
from engine.models import FakeProvider
from engine.pipeline import review
from tests.helpers import SAMPLE, file_diff

PR = os.path.join(SAMPLE, "sample-pr")
RULES_DIR = os.path.join(SAMPLE, ".github", "agent-review")
ARGS = ["review", "--diff", os.path.join(PR, "pr.diff"), "--base-dir", SAMPLE,
        "--head-dir", os.path.join(PR, "head"), "--config-dir", RULES_DIR,
        "--pr-body", os.path.join(PR, "pr-body.md"), "--head-sha", "9c1e4b7",
        "--fake", "--fixtures", os.path.join(PR, "fixtures")]


def run_cli(argv) -> tuple:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cli.main(argv)
    return code, out.getvalue()


def read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class SampleReviewTests(unittest.TestCase):
    def test_matches_committed_expected_comment(self):
        code, text = run_cli(ARGS)
        self.assertEqual(code, 1)
        self.assertEqual(text, read(os.path.join(PR, "expected-comment.md")))

    def test_seeded_findings_are_reported(self):
        _, text = run_cli(ARGS)
        ids = sorted(f["id"] for f in parse_state(text)["findings"])
        self.assertEqual(ids, ["B-CPLX-01", "B-PRIV-01", "B-SEC-02", "B-UI-01", "N-UI-01"])
        self.assertIn("triage **GREEN**", text)
        self.assertIn("| P1.4 | `B-SEC-01` | 0.88 |", text)  # dismissed with a reason

    def test_screenshots_in_body_clear_the_ui_finding(self):
        rv = review(read(os.path.join(PR, "pr.diff")), Rules.load(RULES_DIR), FakeProvider(os.path.join(PR, "fixtures")),
                    base_dir=SAMPLE, head_dir=os.path.join(PR, "head"),
                    pr_body="![before](https://example.com/b.png) ![after](https://example.com/a.png)")
        self.assertNotIn("B-UI-01", [f["id"] for f in rv.findings])

    def test_decision_outage_is_incomplete(self):
        rv = review(read(os.path.join(PR, "pr.diff")), Rules.load(RULES_DIR),
                    FakeProvider(os.path.join(PR, "fixtures"), fail={"decide"}),
                    base_dir=SAMPLE, head_dir=os.path.join(PR, "head"))
        self.assertEqual((rv.verdict, rv.exit_code), ("incomplete", 2))
        self.assertTrue(rv.errors)

    def test_missing_probability_is_incomplete(self):
        fake = FakeProvider(os.path.join(PR, "fixtures"))
        fake.decide = lambda probes, rules: {}
        rv = review(read(os.path.join(PR, "pr.diff")), Rules.load(RULES_DIR), fake,
                    base_dir=SAMPLE, head_dir=os.path.join(PR, "head"))
        self.assertEqual(rv.verdict, "incomplete")

    def test_probe_with_invented_excerpt_is_dropped(self):
        data = {"investigate": {"chunks": [[{"criterion": "GEN-BUG", "file": "service/app.py", "line": 1,
                                              "excerpt": "+this line is not in the diff", "context": "c",
                                              "question": "q", "true_if": "t", "false_if": "f"}]]},
                "decide": {"default": 0.99}}
        rv = review(read(os.path.join(PR, "pr.diff")), Rules.load(RULES_DIR), FakeProvider(data=data),
                    base_dir=SAMPLE, head_dir=os.path.join(PR, "head"))
        self.assertEqual(rv.probes, [])
        self.assertTrue(any("not verbatim" in n for n in rv.notes))

    def test_huge_diff_is_refused_with_split(self):
        text = "".join(file_diff(f"pkg{i % 9}/m{i}.py", 30) for i in range(260))
        rv = review(text, Rules.load(RULES_DIR), FakeProvider())
        self.assertEqual((rv.verdict, rv.exit_code, rv.triage.band), ("refused", 1, "RED"))

    def test_force_large_only_for_the_exact_sha(self):
        text = "".join(file_diff(f"pkg{i % 9}/m{i}.py", 30) for i in range(260))
        forced = review(text, Rules.load(RULES_DIR), FakeProvider(), head_sha="abc123", force_large="abc123")
        other = review(text, Rules.load(RULES_DIR), FakeProvider(), head_sha="abc123", force_large="def456")
        self.assertEqual(forced.verdict, "pass")
        self.assertIn("overridden by force-large", forced.notes[0])
        self.assertEqual(other.verdict, "refused")

    def test_triage_command(self):
        code, text = run_cli(["triage", "--diff", os.path.join(PR, "pr.diff"), "--config-dir", RULES_DIR])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(text)["band"], "GREEN")


class SampleSetupTests(unittest.TestCase):
    def test_config_is_valid(self):
        Rules.load(RULES_DIR)  # raises on an invalid config

    def test_eval_cases_parse_and_cite_real_criteria(self):
        criteria = read(os.path.join(RULES_DIR, "criteria.md"))
        defined = set(re.findall(r"\*\*([BN]-[A-Z]+-\d\d)\*\*", criteria))
        cases = json.loads(read(os.path.join(RULES_DIR, "evals", "cases.json")))["cases"]
        self.assertGreaterEqual(len(cases), 3)
        self.assertTrue(any(c["expect"]["verdict"] == "pass" for c in cases))
        for case in cases:
            with self.subTest(case=case["id"]):
                files = parse_diff(read(os.path.join(RULES_DIR, "evals", case["diff"])))
                self.assertTrue(files and all(f.hunks for f in files))
                self.assertLessEqual(set(case["expect"]["findings"]), defined)

    def test_sample_diff_matches_head_tree(self):
        for f in parse_diff(read(os.path.join(PR, "pr.diff"))):
            head = read(os.path.join(PR, "head", f.path)).splitlines()
            for h in f.hunks:
                for n, text in h.added:
                    self.assertEqual(head[n - 1], text, f"{f.path}:{n}")


if __name__ == "__main__":
    unittest.main()

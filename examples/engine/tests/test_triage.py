import unittest

from engine.diff import parse_diff
from engine.models import FakeProvider
from engine.triage import band_for, gray_allows_review, measure, propose_split, triage
from tests.helpers import file_diff, rules

DEFAULT = rules().config["triage"]


def diff_of(n_files: int, lines_each: int, hunks_each: int = 1, prefix: str = "pkg") -> list:
    text = "".join(file_diff(f"{prefix}{i % 7}/mod{i}.py", lines_each, hunks_each) for i in range(n_files))
    return parse_diff(text)


class BandTests(unittest.TestCase):
    def test_small_diff_is_green(self):
        t = triage(diff_of(3, 20), rules())
        self.assertEqual((t.band, t.review), ("GREEN", True))

    def test_red_when_any_metric_exceeds_red(self):
        t = triage(diff_of(250, 5), rules())
        self.assertEqual(t.band, "RED")
        self.assertFalse(t.review)
        self.assertTrue(any("files 250" in r for r in t.reasons))
        self.assertTrue(t.split)

    def test_gray_between_limits(self):
        band, _ = band_for(measure(diff_of(3, 1200)), DEFAULT)
        self.assertEqual(band, "GRAY")

    def test_limits_are_inclusive_for_green(self):
        metrics = {"lines": 3000, "files": 120, "hunks": 80, "dense_hunks": 40, "chunks": 16}
        self.assertEqual(band_for(metrics, DEFAULT)[0], "GREEN")
        metrics["lines"] = 3001
        self.assertEqual(band_for(metrics, DEFAULT)[0], "GRAY")
        metrics["lines"] = 6001
        self.assertEqual(band_for(metrics, DEFAULT)[0], "RED")

    def test_config_overrides_limits(self):
        t = triage(diff_of(3, 20), rules(triage={"green": {"lines": 10}}))
        self.assertEqual(t.band, "GRAY")


class GrayRuleTests(unittest.TestCase):
    def test_documented_rules(self):
        cases = [
            ({"mixed": 0.2, "risky": 0.3, "mechanical": 0.0}, True),    # focused and not risky
            ({"mixed": 0.6, "risky": 0.3, "mechanical": 0.8}, True),    # mixed but mechanical
            ({"mixed": 0.6, "risky": 0.3, "mechanical": 0.7}, False),   # mixed, not mechanical enough
            ({"mixed": 0.2, "risky": 0.5, "mechanical": 0.9}, False),   # risky always refuses
            ({"mixed": 0.49, "risky": 0.49, "mechanical": 0.0}, True),
            ({"mixed": 0.5, "risky": 0.1, "mechanical": 0.75}, True),
        ]
        for answers, expected in cases:
            with self.subTest(answers=answers):
                self.assertEqual(gray_allows_review(answers), expected)

    def test_gray_reviews_when_answers_allow(self):
        fake = FakeProvider(data={"triage": {"mixed": 0.1, "risky": 0.1, "mechanical": 0.2}})
        t = triage(diff_of(3, 1200), rules(), fake)
        self.assertEqual((t.band, t.review, t.split), ("GRAY", True, []))

    def test_gray_refuses_and_splits_when_answers_refuse(self):
        fake = FakeProvider(data={"triage": {"mixed": 0.9, "risky": 0.2, "mechanical": 0.1}})
        t = triage(diff_of(3, 1200), rules(), fake)
        self.assertFalse(t.review)
        self.assertTrue(t.split)

    def test_fail_safe_on_model_outage(self):
        t = triage(diff_of(3, 1200), rules(), FakeProvider(fail={"triage"}))
        self.assertEqual(t.band, "GRAY")
        self.assertFalse(t.review)
        self.assertTrue(t.split)
        self.assertIn("decision model failed", t.reasons[-1])

    def test_fail_safe_on_malformed_answer(self):
        fake = FakeProvider(data={"triage": {"mixed": "low", "risky": 0.1, "mechanical": 0.1}})
        self.assertFalse(triage(diff_of(3, 1200), rules(), fake).review)

    def test_fail_safe_without_provider(self):
        self.assertFalse(triage(diff_of(3, 1200), rules(), None).review)


class SplitTests(unittest.TestCase):
    def test_groups_tests_with_code_and_generated_apart(self):
        text = "".join([
            file_diff("billing/invoice.py", 10),
            file_diff("tests/test_invoice.py", 5),
            file_diff("search/index.py", 10),
            file_diff("search/index_test.py", 5),
            file_diff("api/client.gen.py", 50),
            file_diff("docs/guide.md", 4),
            file_diff("tests/test_orphan.py", 3),
        ])
        r = rules(generated=["**/*.gen.py"], layout={"lanes": ["docs/**"]})
        groups = {g["name"]: g for g in propose_split(parse_diff(text), r)}
        self.assertEqual(set(groups["billing"]["files"]), {"billing/invoice.py", "tests/test_invoice.py"})
        self.assertEqual(set(groups["search"]["files"]), {"search/index.py", "search/index_test.py"})
        self.assertEqual(groups["generated"]["files"], ["api/client.gen.py"])
        self.assertEqual(groups["docs/**"]["kind"], "lane")
        self.assertEqual(groups["tests"]["files"], ["tests/test_orphan.py"])
        order = [g["kind"] for g in propose_split(parse_diff(text), r)]
        self.assertEqual(order, sorted(order, key=["code", "tests", "lane", "generated"].index))

    def test_container_directories_use_two_levels(self):
        text = file_diff("src/alpha/a.py", 3) + file_diff("src/beta/b.py", 3)
        names = [g["name"] for g in propose_split(parse_diff(text), rules())]
        self.assertEqual(names, ["src/alpha", "src/beta"])


if __name__ == "__main__":
    unittest.main()

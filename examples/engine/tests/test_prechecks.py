import difflib
import unittest

from engine.diff import parse_diff
from engine.prechecks import complexity_ratchet, functions, screenshot_rule
from tests.helpers import rules, write_tree

SIMPLE = "def f(x):\n    return x\n"


def branchy(name: str, n: int) -> str:
    """A function with complexity 1 + n."""
    body = "".join(f"    if x == {i}:\n        return {i}\n" for i in range(n))
    return f"def {name}(x):\n{body}    return -1\n"


def make(path: str, base, head) -> tuple:
    base_lines = (base or "").splitlines(keepends=True)
    head_lines = head.splitlines(keepends=True)
    diff = "".join(difflib.unified_diff(base_lines, head_lines,
                                        "/dev/null" if base is None else "a/" + path, "b/" + path))
    base_dir = write_tree({path: base} if base is not None else {})
    head_dir = write_tree({path: head})
    return parse_diff(diff), base_dir, head_dir


def ids(found) -> list:
    return [f["id"] for f in found]


class RatchetTests(unittest.TestCase):
    cfg = rules().config

    def test_counts_decision_points(self):
        self.assertEqual(functions(branchy("g", 5))["g"][2], 6)
        src = "def h(a, b):\n    return [i for i in a if i] if a and b else None\n"
        self.assertEqual(functions(src)["h"][2], 5)  # IfExp, BoolOp, comprehension, its if

    def test_new_function_over_threshold_blocks(self):
        files, b, h = make("m.py", None, branchy("big", 16))
        found, _ = complexity_ratchet(files, b, h, self.cfg)
        self.assertEqual(ids(found), ["B-CPLX-01"])

    def test_new_function_under_threshold_passes(self):
        files, b, h = make("m.py", None, branchy("ok", 14))
        self.assertEqual(complexity_ratchet(files, b, h, self.cfg)[0], [])

    def test_worse_over_threshold_blocks(self):
        files, b, h = make("m.py", branchy("f", 16), branchy("f", 18))
        found, _ = complexity_ratchet(files, b, h, self.cfg)
        self.assertEqual(ids(found), ["B-CPLX-01"])
        self.assertIn("17 -> 19", found[0]["title"])

    def test_already_high_not_worse_comments(self):
        base = branchy("f", 17)
        head = base.replace("return -1", "return -2")
        files, b, h = make("m.py", base, head)
        found, _ = complexity_ratchet(files, b, h, self.cfg)
        self.assertEqual(ids(found), ["N-CPLX-01"])

    def test_improved_is_a_note(self):
        files, b, h = make("m.py", branchy("f", 20), branchy("f", 10))
        found, notes = complexity_ratchet(files, b, h, self.cfg)
        self.assertEqual(found, [])
        self.assertTrue(any("improved 21 -> 11" in n for n in notes))

    def test_untouched_function_is_ignored(self):
        base = branchy("big", 20) + "\n\n" + SIMPLE
        head = branchy("big", 20) + "\n\n" + SIMPLE.replace("return x", "return x + 1")
        files, b, h = make("m.py", base, head)
        self.assertEqual(complexity_ratchet(files, b, h, self.cfg)[0], [])

    def test_advisory_only_downgrades(self):
        files, b, h = make("tests/test_m.py", None, branchy("big", 16))
        cfg = rules(complexity={"python": {"advisory_only": ["tests/**"]}}).config
        self.assertEqual(ids(complexity_ratchet(files, b, h, cfg)[0]), ["N-CPLX-01"])

    def test_syntax_error_is_skipped_with_note(self):
        files, b, h = make("m.py", None, "def broken(:\n")
        found, notes = complexity_ratchet(files, b, h, self.cfg)
        self.assertEqual(found, [])
        self.assertIn("does not parse", notes[0])


UI = {"always": ["static/**/*.css"], "exclude": [],
      "conditional": [{"globs": ["static/**/*.js"], "line_regex": r"classList"}]}


def one_line_diff(path: str, line: str) -> list:
    return parse_diff(f"--- a/{path}\n+++ b/{path}\n@@ -1,0 +1,1 @@\n+{line}\n")


class ScreenshotTests(unittest.TestCase):
    cfg = rules(ui=UI).config

    def test_css_change_without_images_blocks(self):
        found, _ = screenshot_rule(one_line_diff("static/a.css", "a { color: red; }"), "No pictures.", self.cfg)
        self.assertEqual(ids(found), ["B-UI-01"])

    def test_markdown_image_satisfies(self):
        body = "Before ![before](https://example.com/b.png) after ![after](https://example.com/a.png)"
        self.assertEqual(screenshot_rule(one_line_diff("static/a.css", "a{}"), body, self.cfg)[0], [])

    def test_github_attachment_satisfies(self):
        body = "https://github.com/user-attachments/assets/0f1e2d3c"
        self.assertEqual(screenshot_rule(one_line_diff("static/a.css", "a{}"), body, self.cfg)[0], [])

    def test_conditional_needs_matching_line(self):
        logic = one_line_diff("static/app.js", "const total = a + b;")
        looks = one_line_diff("static/app.js", "el.classList.add('open');")
        self.assertEqual(screenshot_rule(logic, "", self.cfg)[0], [])
        self.assertEqual(ids(screenshot_rule(looks, "", self.cfg)[0]), ["B-UI-01"])

    def test_non_ui_file_is_ignored(self):
        self.assertEqual(screenshot_rule(one_line_diff("service/app.py", "x = 1"), "", self.cfg)[0], [])


if __name__ == "__main__":
    unittest.main()

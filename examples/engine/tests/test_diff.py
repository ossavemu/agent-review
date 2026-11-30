import unittest

from engine.diff import chunk_diff, glob_to_regex, matches, parse_diff
from tests.helpers import file_diff


class DiffTests(unittest.TestCase):
    def test_parse_counts_and_line_numbers(self):
        text = (
            "diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n"
            "@@ -1,3 +1,4 @@\n x = 1\n-y = 2\n+y = 3\n+z = 4\n w = 5\n"
        )
        [f] = parse_diff(text)
        self.assertEqual(f.path, "a.py")
        self.assertEqual((f.added_count, f.removed_count), (2, 1))
        self.assertEqual(f.added_lines(), {2, 3})

    def test_removed_line_that_looks_like_a_header(self):
        text = "--- a/a.txt\n+++ b/a.txt\n@@ -1,2 +1,1 @@\n--- not a header\n keep\n"
        [f] = parse_diff(text)
        self.assertEqual(f.removed_count, 1)

    def test_new_file(self):
        [f] = parse_diff(file_diff("pkg/new.py", 3))
        self.assertEqual(f.added_count, 3)

    def test_globs(self):
        self.assertTrue(glob_to_regex("**/*.css").match("static/a/b.css"))
        self.assertTrue(glob_to_regex("**/*.css").match("b.css"))
        self.assertFalse(glob_to_regex("static/*.css").match("static/a/b.css"))
        self.assertTrue(matches("tests/fixtures/a.pdf", ["tests/fixtures/**"]))

    def test_chunks_cut_at_hunk_boundaries(self):
        text = "".join(file_diff(f"f{i}.py", 400, hunks=4, line_text="value_{n} = 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'")
                       for i in range(10))
        chunks = chunk_diff(parse_diff(text))
        self.assertGreater(len(chunks), 1)
        self.assertEqual(sum(len(c) for c in chunks), 40)


if __name__ == "__main__":
    unittest.main()

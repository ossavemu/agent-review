import os
import tempfile
import unittest

from service.app import safe_name
from service.extract import extract_text
from service.insights import _parse


class ServiceTests(unittest.TestCase):
    def test_safe_name_drops_directories(self):
        self.assertEqual(safe_name("../../etc/passwd"), "passwd")
        self.assertEqual(safe_name("C:\\docs\\report 1.pdf"), "report_1.pdf")
        self.assertEqual(safe_name(""), "upload.pdf")

    def test_placeholder_extraction_reads_tj_strings(self):
        fd, path = tempfile.mkstemp(suffix=".pdf")
        with os.fdopen(fd, "wb") as fh:
            fh.write(b"%PDF-1.4\nBT (Quarterly report) Tj ET\nBT (Total \\(net\\): 120) Tj ET\n")
        try:
            self.assertEqual(extract_text(path), "Quarterly report\nTotal (net): 120")
        finally:
            os.remove(path)

    def test_model_output_is_allow_listed(self):
        out = _parse('{"summary": "s", "fields": {"title": "T", "run": "rm -rf /"}}')
        self.assertEqual(out["fields"], {"title": "T", "date": None, "parties": None, "total": None})


if __name__ == "__main__":
    unittest.main()

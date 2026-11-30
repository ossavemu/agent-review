import unittest

from engine.pipeline import effective_status, gate, is_blocking


def f(fid, status="open", probes=()):
    return {"id": fid, "file": "a.py", "line": 1, "title": fid, "evidence": "", "status": status,
            "probes": list(probes)}


def probe(pid, p, kind="investigation"):
    return {"id": pid, "p": p, "kind": kind, "criterion": "B-X-01", "file": "a.py", "line": 2, "excerpt": "+x"}


class GateTests(unittest.TestCase):
    def test_severity_from_id_prefix(self):
        for fid, blocks in [("B-PRIV-01", True), ("GEN-BUG", True), ("GEN-SECURITY", True),
                            ("GEN-INJECTION", True), ("X-ANY", True), ("N-UI-01", False), ("N-CPLX-01", False)]:
            with self.subTest(fid=fid):
                self.assertEqual(is_blocking(fid), blocks)

    def test_only_n_findings_pass(self):
        self.assertEqual(gate([f("N-UI-01"), f("N-REF-01")]).verdict, "pass")

    def test_open_blocking_fails(self):
        self.assertEqual(gate([f("N-UI-01"), f("GEN-BUG")]).verdict, "fail")

    def test_closed_blocking_passes(self):
        self.assertEqual(gate([f("B-SEC-01", "resolved"), f("B-SEC-02", "false_positive"),
                               f("B-SEC-03", "superseded")]).verdict, "pass")

    def test_unknown_or_missing_status_stays_open(self):
        for status in ("fixed", "", None, "RESOLVED"):
            with self.subTest(status=status):
                self.assertEqual(effective_status({"status": status}), "open")
                self.assertEqual(gate([f("B-SEC-01", status)]).verdict, "fail")

    def test_unadjudicated_high_probe_blocks(self):
        result = gate([], [probe("P1.1", 0.9)], [])
        self.assertEqual(result.verdict, "fail")
        self.assertEqual(result.unadjudicated[0]["id"], "GEN-UNADJUDICATED")

    def test_unadjudicated_n_probe_still_blocks(self):
        p = dict(probe("P1.1", 0.95), criterion="N-UI-01")
        self.assertEqual(gate([], [p], []).verdict, "fail")

    def test_cited_or_dismissed_with_reason_is_adjudicated(self):
        probes = [probe("P1.1", 0.9), probe("P1.2", 0.86)]
        findings = [f("N-UI-01", probes=["P1.1"])]
        self.assertEqual(gate(findings, probes, [{"probe": "P1.2", "reason": "guarded by safe_name"}]).verdict, "pass")

    def test_dismissal_without_reason_is_not_a_dismissal(self):
        result = gate([], [probe("P1.1", 0.9)], [{"probe": "P1.1", "reason": "  "}])
        self.assertEqual(result.verdict, "fail")

    def test_below_threshold_and_resolution_probes_need_no_adjudication(self):
        self.assertEqual(gate([], [probe("P1.1", 0.84), probe("R1", 0.99, "resolution")], []).verdict, "pass")

    def test_incomplete_never_passes(self):
        self.assertEqual(gate([], incomplete=True).verdict, "incomplete")


if __name__ == "__main__":
    unittest.main()

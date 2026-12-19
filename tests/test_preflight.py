import unittest,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nexo_preflight import preflight

class Preflight(unittest.TestCase):
    def test_local(self):
        r=preflight({"type":"request","text":"suma 7 y 12"})
        self.assertTrue(r["final"])
        self.assertEqual(r["result"],"19")
        self.assertIsNone(r["handoff"])
    def test_review_and_explicit_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d,"audit.md").write_text("Evidence 42")
            Path(d,"other.md").write_text("Private")
            r=preflight({"type":"request","text":"Explain audit.md"},d,evidence=["audit.md"],assistant="claude")
            self.assertFalse(r["final"])
            self.assertIn("Evidence 42",r["handoff"]["evidence"])
            self.assertNotIn("Private",r["handoff"]["evidence"])
            self.assertEqual(r["cloud_calls"],0)
            with self.assertRaises(ValueError):
                preflight({"type":"request","text":"Explain"},d,evidence=["../outside.md"])
    def test_no_implicit_evidence(self):
        r=preflight({"type":"request","text":"Explain the research"})
        self.assertIsNone(r["handoff"]["evidence"])

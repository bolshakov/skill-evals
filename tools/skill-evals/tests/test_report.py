import json
import tempfile
import unittest
from pathlib import Path

from skill_evals.judge import evaluate
from skill_evals.report import CaseResult, sha256, write_last_run


class CaseResultTest(unittest.TestCase):
    def test_pass_rate_excludes_errors_from_denominator(self):
        r = CaseResult(name="c", samples=5, passes=3, errors=1)
        self.assertEqual(r.scored, 4)
        self.assertEqual(r.pass_rate, 0.75)
        self.assertEqual(r.status, "flaky")

    def test_status_thresholds(self):
        self.assertEqual(CaseResult("c", samples=4, passes=4).status, "green")
        self.assertEqual(CaseResult("c", samples=4, passes=2).status, "red")
        self.assertEqual(CaseResult("c", samples=4, passes=3).status, "flaky")
        self.assertEqual(CaseResult("c", samples=4, errors=4).status, "error")


class EvaluateTest(unittest.TestCase):
    def test_requires_all_hits_and_no_violations(self):
        self.assertTrue(evaluate({"must_flag_hits": [True, True], "must_not_flag_violations": [False]}))
        self.assertFalse(evaluate({"must_flag_hits": [True, False], "must_not_flag_violations": [False]}))
        self.assertFalse(evaluate({"must_flag_hits": [True], "must_not_flag_violations": [True]}))


class WriteLastRunTest(unittest.TestCase):
    def test_records_skill_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = Path(tmp)
            (skill_dir / "evals").mkdir()
            skill_md = "# skill body"
            path = write_last_run(skill_dir, skill_md, "sonnet", [CaseResult("c", samples=3, passes=3)])
            payload = json.loads(path.read_text())
            self.assertEqual(payload["skill_md_sha256"], sha256(skill_md))
            self.assertEqual(payload["model"], "sonnet")
            self.assertEqual(payload["cases"]["c"]["status"], "green")


if __name__ == "__main__":
    unittest.main()

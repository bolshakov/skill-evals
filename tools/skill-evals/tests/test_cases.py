import tempfile
import unittest
from pathlib import Path

from skill_evals.cases import parse_case
from skill_evals.runner import extract_json

FIXTURE = Path(__file__).parent / "fixtures" / "sample-case.md"


class ParseCaseTest(unittest.TestCase):
    def test_reads_frontmatter_and_sections(self):
        case = parse_case(FIXTURE)
        self.assertEqual(case.skill, "documentation")
        self.assertEqual(case.mode, "review")
        self.assertEqual(case.samples, 4)
        self.assertEqual(case.name, "sample-case")
        self.assertIn("i++", case.scenario)

    def test_splits_rubric_bullets(self):
        case = parse_case(FIXTURE)
        self.assertEqual(case.must_flag, ['The "// increment i" comment restates the code.'])
        self.assertEqual(case.must_not_flag, ["The `i++` line."])

    def test_none_sentinel_yields_empty_rubric(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.md"
            path.write_text(
                "---\nskill: documentation\nmode: review\n---\n"
                "## Scenario\nx\n\n## Must flag\n- (none)\n\n## Must not flag\n- a real item\n"
            )
            case = parse_case(path)
            self.assertEqual(case.must_flag, [])
            self.assertEqual(case.must_not_flag, ["a real item"])


class ExtractJsonTest(unittest.TestCase):
    def test_handles_fenced_array(self):
        text = '```json\n[{"location": "x", "issue": "y", "severity": "low"}]\n```'
        self.assertEqual(extract_json(text), [{"location": "x", "issue": "y", "severity": "low"}])

    def test_handles_prose_around_object(self):
        text = 'Here is my verdict:\n{"pass": true}\nDone.'
        self.assertEqual(extract_json(text), {"pass": True})


if __name__ == "__main__":
    unittest.main()

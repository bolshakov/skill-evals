import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from skill_evals.cases import parse_case, project_root, skills_dir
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


class SkillsDirResolutionTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self._env_backup = dict(os.environ)
        os.environ.pop("CLAUDE_SKILLS_DIR", None)
        os.environ.pop("CLAUDE_PROJECT_DIR", None)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._env_backup)
        self._tmp.cleanup()

    def test_prefers_dot_claude_skills_when_present(self):
        (self.root / ".claude" / "skills").mkdir(parents=True)
        (self.root / "skills").mkdir()
        os.environ["CLAUDE_PROJECT_DIR"] = str(self.root)
        self.assertEqual(skills_dir(), self.root / ".claude" / "skills")

    def test_falls_back_to_repo_root_skills(self):
        (self.root / "skills").mkdir()
        os.environ["CLAUDE_PROJECT_DIR"] = str(self.root)
        self.assertEqual(skills_dir(), self.root / "skills")

    def test_env_override_wins_over_both_conventions(self):
        (self.root / ".claude" / "skills").mkdir(parents=True)
        override = self.root / "elsewhere"
        override.mkdir()
        os.environ["CLAUDE_PROJECT_DIR"] = str(self.root)
        os.environ["CLAUDE_SKILLS_DIR"] = str(override)
        self.assertEqual(skills_dir(), override)

    def test_project_root_prefers_env_over_git_toplevel(self):
        os.environ["CLAUDE_PROJECT_DIR"] = str(self.root)
        self.assertEqual(project_root(), self.root)

    def test_project_root_falls_back_to_git_toplevel(self):
        nested = self.root / "sub"
        nested.mkdir()
        cwd = Path.cwd()
        os.chdir(nested)
        try:
            self.assertEqual(project_root().resolve(), self.root.resolve())
        finally:
            os.chdir(cwd)


if __name__ == "__main__":
    unittest.main()

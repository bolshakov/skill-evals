"""skill-evals: run regression evals for prose skills.

    skill-evals                 # every skill that has an evals/ dir
    skill-evals documentation   # one skill
    skill-evals --samples 5 --model sonnet
"""
from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

from .cases import Case, discover_cases, skills_dir
from .judge import judge_sample
from .report import CaseResult, write_last_run
from .runner import ClaudeError, run_review_sample

DEFAULT_SAMPLES = 3
DEFAULT_MODEL = "sonnet"
DEFAULT_WORKERS = 4

_ICON = {"green": "✓", "flaky": "~", "red": "✗", "error": "!"}


def _run_one_sample(case: Case, skill_md: str, model: str) -> bool | None:
    """True/False for pass/fail, or None when the run itself errored."""
    try:
        if case.mode != "review":
            raise ClaudeError(f"mode '{case.mode}' is not supported yet")
        findings = run_review_sample(case, skill_md, model)
        return judge_sample(findings, case, model).passed
    except ClaudeError:
        return None


def run_case(case: Case, skill_md: str, model: str, samples: int, workers: int) -> CaseResult:
    n = case.samples or samples
    result = CaseResult(name=case.name, samples=n)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_run_one_sample, case, skill_md, model) for _ in range(n)]
        for future in as_completed(futures):
            outcome = future.result()
            if outcome is None:
                result.errors += 1
            elif outcome:
                result.passes += 1
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="skill-evals", description=__doc__)
    parser.add_argument("skill", nargs="?", help="skill name (default: all skills with evals/)")
    parser.add_argument("--samples", type=int, default=DEFAULT_SAMPLES)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    args = parser.parse_args(argv)

    cases = discover_cases(args.skill)
    if not cases:
        target = args.skill or "any skill"
        print(f"no eval cases found for {target}", file=sys.stderr)
        return 1

    by_skill: dict[str, list[Case]] = defaultdict(list)
    for case in cases:
        by_skill[case.skill].append(case)

    ok = True
    for skill, skill_cases in sorted(by_skill.items()):
        skill_dir = skills_dir() / skill
        skill_md = (skill_dir / "SKILL.md").read_text()
        print(f"\n{skill}  ({len(skill_cases)} cases, {args.samples} samples, model={args.model})")
        results = []
        for case in skill_cases:
            result = run_case(case, skill_md, args.model, args.samples, args.workers)
            results.append(result)
            errored = f"  ({result.errors} errored)" if result.errors else ""
            print(f"  {_ICON[result.status]} {case.name:<28} "
                  f"{result.passes}/{result.scored} pass{errored}")
            if result.status in ("red", "error"):
                ok = False
        path = write_last_run(skill_dir, skill_md, args.model, results)
        print(f"  → wrote {path.relative_to(skills_dir().parent)}")

    return 0 if ok else 2

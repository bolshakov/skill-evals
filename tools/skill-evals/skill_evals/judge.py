"""Grade a review's findings against a case rubric with an LLM judge.

Output is prose, so equality assertions don't work; the judge decides semantically
whether each must-flag item was raised and whether any must-not-flag item was wrongly
flagged. Keep rubric items concrete (quote the offending text) or the judge gets generous.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from .cases import Case
from .runner import extract_json, run_claude


@dataclass
class JudgeResult:
    passed: bool
    must_flag_hits: list[bool]
    must_not_flag_violations: list[bool]
    reasoning: str


JUDGE_PROMPT = """You are grading a code review against a rubric. Be strict and semantic: \
a rubric item is "hit" if the review raised that issue in substance, regardless of wording.

REVIEW FINDINGS (JSON):
{findings}

The review SHOULD have raised each of these (must-flag):
{must_flag}

The review must NOT have raised any of these - they are correct code or legitimate comments, \
so flagging them is a false positive (must-not-flag):
{must_not_flag}

Output ONLY JSON:
{{"must_flag_hits": [<one bool per must-flag item, in order>],
  "must_not_flag_violations": [<one bool per must-not-flag item, in order; true = the review wrongly flagged it>],
  "reasoning": "<one or two sentences>"}}"""


def _fmt(items: list[str]) -> str:
    if not items:
        return "(none)"
    return "\n".join(f"{i + 1}. {item}" for i, item in enumerate(items))


def evaluate(data: dict) -> bool:
    hits = data.get("must_flag_hits", [])
    violations = data.get("must_not_flag_violations", [])
    return all(hits) and not any(violations)


def judge_sample(findings: list[dict], case: Case, model: str | None) -> JudgeResult:
    prompt = JUDGE_PROMPT.format(
        findings=json.dumps(findings, indent=2),
        must_flag=_fmt(case.must_flag),
        must_not_flag=_fmt(case.must_not_flag),
    )
    data = extract_json(run_claude(prompt, model))
    return JudgeResult(
        passed=evaluate(data),
        must_flag_hits=data.get("must_flag_hits", []),
        must_not_flag_violations=data.get("must_not_flag_violations", []),
        reasoning=data.get("reasoning", ""),
    )

"""Run a skill against a scenario using headless `claude -p`.

The skill body is inlined into the prompt rather than loaded by name, so the eval
tests the skill's *judgment* in isolation from whether an agent decides to load it.
"""
from __future__ import annotations

import json
import re
import subprocess

from .cases import Case

_FENCE = re.compile(r"^```[a-zA-Z]*\n(.*)\n```$", re.DOTALL)


class ClaudeError(RuntimeError):
    pass


def run_claude(prompt: str, model: str | None) -> str:
    cmd = ["claude", "-p", prompt, "--output-format", "json"]
    if model:
        cmd += ["--model", model]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise ClaudeError(proc.stderr.strip() or f"claude exited {proc.returncode}")
    try:
        envelope = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise ClaudeError(f"could not parse claude envelope: {exc}") from exc
    return envelope.get("result", "")


def extract_json(text: str):
    text = text.strip()
    fence = _FENCE.match(text)
    if fence:
        text = fence.group(1).strip()
    starts = [i for i in (text.find("["), text.find("{")) if i != -1]
    if not starts:
        raise ClaudeError(f"no JSON found in response: {text[:200]}")
    start = min(starts)
    end = max(text.rfind("]"), text.rfind("}"))
    return json.loads(text[start:end + 1])


REVIEW_PROMPT = """You are reviewing a code change by applying the skill below. \
Apply ONLY this skill's judgment - do not invent rules it does not state.

<skill>
{skill_md}
</skill>

Review the following scenario. Report every issue the skill would flag, and nothing it would not.

<scenario>
{scenario}
</scenario>

Output ONLY a JSON array, no prose. Each element:
{{"location": "<where>", "issue": "<what the skill objects to, one line>", "severity": "low|medium|high"}}
If there is nothing to flag, output []."""


def run_review_sample(case: Case, skill_md: str, model: str | None) -> list[dict]:
    prompt = REVIEW_PROMPT.format(skill_md=skill_md, scenario=case.scenario)
    data = extract_json(run_claude(prompt, model))
    if not isinstance(data, list):
        raise ClaudeError("expected a JSON array of findings")
    return data

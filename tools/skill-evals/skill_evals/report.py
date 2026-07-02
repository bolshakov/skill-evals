"""Aggregate eval results and persist the last run.

`.last-run.json` records the sha256 of the SKILL.md the suite ran against. The stale-evals
hook compares that hash to the working-tree SKILL.md and blocks a commit if they differ -
i.e. the skill changed but its evals were not re-run.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class CaseResult:
    name: str
    samples: int
    passes: int = 0
    errors: int = 0
    notes: list[str] = field(default_factory=list)

    @property
    def scored(self) -> int:
        return self.samples - self.errors

    @property
    def pass_rate(self) -> float:
        return self.passes / self.scored if self.scored else 0.0

    @property
    def status(self) -> str:
        if self.errors == self.samples:
            return "error"
        if self.pass_rate >= 1.0:
            return "green"
        if self.pass_rate <= 0.5:
            return "red"
        return "flaky"


def write_last_run(skill_dir: Path, skill_md: str, model: str, results: list[CaseResult]) -> Path:
    payload = {
        "skill_md_sha256": sha256(skill_md),
        "model": model,
        "ran_at": datetime.now(timezone.utc).isoformat(),
        "cases": {
            r.name: {
                "samples": r.samples,
                "passes": r.passes,
                "errors": r.errors,
                "pass_rate": round(r.pass_rate, 3),
                "status": r.status,
            }
            for r in results
        },
    }
    path = skill_dir / "evals" / ".last-run.json"
    path.write_text(json.dumps(payload, indent=2) + "\n")
    return path

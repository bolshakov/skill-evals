"""Discover and parse skill eval case files.

A case lives at skills/<skill>/evals/<name>.md and looks like:

    ---
    skill: documentation
    mode: review
    samples: 5            # optional, overrides the run default
    ---
    ## Scenario
    <a diff or code snippet>

    ## Must flag
    - one issue the skill is expected to raise

    ## Must not flag
    - legitimate code the skill must leave alone
"""
from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Case:
    skill: str
    mode: str
    name: str
    path: Path
    scenario: str
    must_flag: list[str] = field(default_factory=list)
    must_not_flag: list[str] = field(default_factory=list)
    samples: int | None = None


def project_root() -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env)
    out = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        capture_output=True, text=True,
    )
    if out.returncode == 0 and out.stdout.strip():
        return Path(out.stdout.strip())
    return Path.cwd()


def skills_dir() -> Path:
    env = os.environ.get("CLAUDE_SKILLS_DIR")
    if env:
        return Path(env)
    root = project_root()
    dotclaude = root / ".claude" / "skills"
    if dotclaude.is_dir():
        return dotclaude
    return root / "skills"


def _split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    meta: dict[str, str] = {}
    i = 1
    while i < len(lines) and lines[i].strip() != "---":
        key, sep, value = lines[i].partition(":")
        if sep:
            meta[key.strip()] = value.strip()
        i += 1
    body = "\n".join(lines[i + 1:]) if i < len(lines) else ""
    return meta, body


def _sections(body: str) -> dict[str, str]:
    out: dict[str, list[str]] = {}
    current: str | None = None
    for line in body.splitlines():
        if line.startswith("## "):
            current = line[3:].strip().lower()
            out[current] = []
        elif current is not None:
            out[current].append(line)
    return {key: "\n".join(val).strip() for key, val in out.items()}


def _bullets(section: str) -> list[str]:
    items = []
    for line in section.splitlines():
        stripped = line.strip()
        if stripped.startswith("- "):
            item = stripped[2:].strip()
            if item.lower() != "(none)":  # explicit empty sentinel
                items.append(item)
    return items


def parse_case(path: Path) -> Case:
    meta, body = _split_frontmatter(path.read_text())
    secs = _sections(body)
    samples = meta.get("samples")
    return Case(
        skill=meta.get("skill", path.parent.parent.name),
        mode=meta.get("mode", "review"),
        name=path.stem,
        path=path,
        scenario=secs.get("scenario", ""),
        must_flag=_bullets(secs.get("must flag", "")),
        must_not_flag=_bullets(secs.get("must not flag", "")),
        samples=int(samples) if samples else None,
    )


def discover_cases(skill: str | None = None) -> list[Case]:
    root = skills_dir()
    if skill:
        skill_dirs = [root / skill]
    else:
        skill_dirs = sorted(p for p in root.iterdir() if p.is_dir())
    cases: list[Case] = []
    for skill_dir in skill_dirs:
        evals = skill_dir / "evals"
        if not evals.is_dir():
            continue
        for f in sorted(evals.glob("*.md")):
            if f.name.startswith("."):
                continue
            cases.append(parse_case(f))
    return cases

# skill-evals

A Claude Code plugin: regression evals for prose skills, plus a Stop hook that forces the
case-vs-exempt decision when a skill is refined.

Refining a skill for a new case can silently degrade an older one - the prose reads fine, but
behavior shifts. This persists each tempting scenario as a fixture and re-checks all of them, so a
regression shows up instead of slipping through.

## What it installs

- The `skill-evals` skill (`skills/skill-evals/`) - teaches an agent when to persist a scenario as
  an eval case vs. exempt a skill from having any.
- A `Stop` hook (`hooks/hooks.json`) - blocks a commit when a changed `SKILL.md` has neither fresh
  eval cases nor an exemption.
- A CLI (`tools/skill-evals/bin/skill-evals`) - runs the eval suite for one or all skills.

## Requirements

Python 3, bash, and `jq`. On macOS these ship together via the Xcode Command Line Tools (the same
tools that provide `git`), so if `git` works, `python3` and its stdlib are already present -
`jq` is the one dependency you may need to install separately (`brew install jq`).

## Install

```
/plugin marketplace add https://github.com/<you>/skill-evals
/plugin install skill-evals
```

## Skills directory convention

Auto-detected per project: `.claude/skills/` under the project root if it exists, else `skills/`
at the git root. Override with `CLAUDE_SKILLS_DIR`.

## Case format, running the suite, and development

See `tools/skill-evals/README.md`.

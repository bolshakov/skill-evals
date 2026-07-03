# skill-evals

A Claude Code plugin that catches regressions in your prose skills - the `SKILL.md` files that
teach an agent how to do something.

## The problem

Skills are prompts, and prompts drift. You write a `SKILL.md`, it handles the scenario in front of
you well, and you move on. Weeks later you tweak the wording to fix a different case - maybe
soften a rule, maybe add an exception - and the prose still reads fine. But an LLM's behavior on
the *original* scenario can quietly shift underneath you. Nothing crashes, no test fails, because
there was no test: skills aren't code, so nothing was checking that old behavior still held.

This plugin treats skills like code that needs regression coverage. Every time you're tempted by a
scenario while refining a skill, you persist it as an eval case instead of throwing it away. A
small CLI then replays every case for a skill against the current prose, using an LLM to run the
scenario and another LLM to judge the result against a rubric - so a regression shows up as a
dropped pass rate instead of slipping through unnoticed. A Stop hook makes the habit stick: if you
edit a `SKILL.md` and neither its cases were re-run nor the skill was explicitly exempted, it
blocks you from ending the turn until you make that call.

In practice you don't run any of this by hand. The plugin installs a `skill-evals` skill alongside
the hook, so when Claude is the one refining your `SKILL.md`, it already knows the drill: persist
the scenario it was just working from as a case, or write a one-line exemption if the skill doesn't
fit a single-scenario eval - then run the suite before ending the turn. The manual commands below
are for when you're refining a skill by hand, or want to run the suite yourself.

The same mechanism doubles as a model-migration check. A new model release can shift how it reads
your existing prose even when you haven't touched it - a rule that was unambiguous to one model can
be read more loosely by another. Point the suite at the new model
(`skill-evals <skill> --model <new-model>`) and re-run your accumulated cases before you switch;
a dropped pass rate tells you which skills need rewording for the new model, instead of finding out
from a live failure.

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
/plugin marketplace add https://github.com/bolshakov/skill-evals
/plugin install skill-evals
```

## Skills directory convention

Auto-detected per project: `.claude/skills/` under the project root if it exists, else `skills/`
at the git root. Override with `CLAUDE_SKILLS_DIR`.

## Case format, running the suite, and development

See `tools/skill-evals/README.md`.

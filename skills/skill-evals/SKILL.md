---
name: skill-evals
description: How to persist a skill's tempting scenario as a regression eval, and when a skill earns eval cases versus an exemption instead. Load when you've refined a skill and have a scenario worth keeping, or when the eval Stop hook blocks a skill that has neither cases nor an exemption.
---

# Skill evals

Refining a skill for a new case silently degrades an older one - the prose reads fine either way,
but behavior shifts. Persist each tempting scenario so the regression surfaces instead of slipping
through.

## Persist the scenario

Keep the scenario you tested when you refined the skill - it's a regression case, not a throwaway.
Drop it and its rubric into `skills/<skill>/evals/<case>.md` and run
`tools/skill-evals/bin/skill-evals <skill>`; it re-checks every case against the skill's current
hash, not just the new one. Case format and run mechanics: `tools/skill-evals/README.md`.

Installed as a plugin, the binary is `${CLAUDE_PLUGIN_ROOT}/tools/skill-evals/bin/skill-evals`;
the `tools/skill-evals/...` form above is for dogfooding from this repo's own root.

## The hook blocked - which case are you in

- **The skill already has `evals/*.md` cases.** Your edit just made them stale - the hook compares
  `SKILL.md`'s hash against the last run. Re-run `tools/skill-evals/bin/skill-evals <skill>` to
  refresh `.last-run.json`, and commit the refreshed manifest. Don't add a redundant case; only fix
  wording if a case actually regressed.
- **The skill has no evals yet.** Make the call:
  - **Review or generative skill** - a single scenario produces a gradable finding: add a case.
  - **Multi-step trajectory skill** - behavior is a sequence with nothing to score in review mode
    (e.g. `team-review`): exempt it with a one-line reason in
    `skills/<skill>/evals/.exempt`.

The Stop hook forces this the first time you refine a skill: neither cases nor an exemption blocks
the commit.

## What makes a case that holds

- Quote the exact offending text under **Must flag** - vague items make the judge generous.
- Include **Must not flag** - legitimate code the skill must leave alone, to catch over-flagging.
- Read it as a pass-rate over N samples, not pass/fail - a drop from 5/5 to 3/5 is a regression
  even when nothing turns fully red.

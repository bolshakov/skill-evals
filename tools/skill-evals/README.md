# skill-evals

Regression evals for prose skills. Refining a skill for a new case can silently degrade an
older one - the prose reads fine, but behavior shifts. This persists each tempting scenario as
a fixture and re-checks all of them, so a regression shows up instead of slipping through.

These are **evals, not unit tests**: a skill is judgment exercised by a non-deterministic model,
so a case is scored as a pass-rate over N samples, not asserted for equality.

## Layout

Cases live with the skill they test, so a skill stays self-contained:

```
skills/<skill>/evals/
  <case>.md          # scenario + rubric
  .last-run.json     # written by the runner: skill hash, model, pass-rates
```

A case file:

```markdown
---
skill: documentation
mode: review          # only `review` is implemented today
samples: 5            # optional, overrides the run default
---
## Scenario
<a diff or code snippet>

## Must flag
- an issue the skill is expected to raise (quote the offending text)

## Must not flag
- legitimate code/comments the skill must leave alone (guards against over-flagging)
```

Keep rubric items concrete - quote the exact text. Vague items make the judge generous.

## Running

```sh
tools/skill-evals/bin/skill-evals                 # all skills with an evals/ dir
tools/skill-evals/bin/skill-evals documentation   # one skill
tools/skill-evals/bin/skill-evals documentation --samples 5 --model sonnet
```

Each sample runs the skill against the scenario via headless `claude -p` (the skill body is
inlined, so the eval tests its judgment, not whether an agent loads it), then an LLM judge grades
the findings against the rubric. Output per case: `✓` green (all samples pass), `~` flaky
(split - the skill is ambiguous on this case), `✗` red, `!` errored. Exit code is non-zero if any
case is red or errored.

This costs real model calls (~2 per sample per case), so it is a **pre-commit / pre-release**
check, not a per-commit hook.

When installed as a plugin, the binary lives at
`${CLAUDE_PLUGIN_ROOT}/tools/skill-evals/bin/skill-evals`. The skills directory is
auto-detected - `.claude/skills/` under the project root if it exists, else `skills/` at the
git root - and can be overridden with `CLAUDE_SKILLS_DIR`.

## How it gates

The runner stamps `.last-run.json` with the sha256 of the `SKILL.md` it ran against. When a
`SKILL.md` changes, the `bin/stale-evals-hook.sh` Stop hook (registered by this plugin's
`hooks/hooks.json` via `${CLAUDE_PLUGIN_ROOT}`) requires one of:

- **eval cases, re-run** - `evals/*.md` exist and `.last-run.json`'s recorded hash matches the
  current `SKILL.md` (you ran the suite after editing). A mismatch blocks the commit.
- **an exemption** - `evals/.exempt` holds a one-line reason, for skills that do not fit a
  single-scenario eval (process/config/orchestration - e.g. `wire-hooks`).

A changed skill with *neither* blocks the commit until you add a case or an exemption. So the
"should this skill have evals?" decision gets forced the first time you refine each skill, and
coverage grows from there. The hook never runs the suite itself (too slow); it only enforces that
the decision was made and that cases are fresh.

## Caveats

- **Statistical, not deterministic.** Track the pass-rate; a drop from 5/5 to 3/5 is a regression
  even though nothing turned fully red.
- **Pin the model.** A model change shifts behavior - you want to detect that, but record which
  model ran (the runner does, in `.last-run.json`) so a red suite isn't misread.
- **The judge is a model too.** Concrete rubric items keep it honest.

## Development

```sh
cd tools/skill-evals && python3 -m unittest discover -s tests -t .
```

Stdlib only, no dependencies. The tests cover parsing, JSON extraction, and aggregation - not
the model calls.

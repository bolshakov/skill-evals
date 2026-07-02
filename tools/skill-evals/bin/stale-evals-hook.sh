#!/usr/bin/env bash
# Stop hook: when a skill's SKILL.md changes, require that the skill either has
# eval cases (re-run since the change) or an explicit exemption. This forces the
# "should this skill have evals?" decision once, at the moment of refinement.
#
# Three outcomes per changed SKILL.md:
#   - evals/.exempt present   → skip (intentionally no evals; the file holds the reason)
#   - evals/*.md present      → gate on staleness (hash must match .last-run.json)
#   - neither                 → block: add a case or exempt the skill
#
# Skills dir: CLAUDE_SKILLS_DIR override -> <root>/.claude/skills if present -> <root>/skills.
# Project root: CLAUDE_PROJECT_DIR (set by Claude Code) -> git toplevel.
#
# Mechanical only - file presence plus a hash compare. WHETHER a skill should have
# evals is the human's judgment, recorded once as cases or an exemption; the hook
# only enforces that the decision was made and the cases were re-run.
set -euo pipefail

input=$(cat)
[ "$(printf '%s' "$input" | jq -r '.stop_hook_active // false')" = "true" ] && exit 0

root="${CLAUDE_PROJECT_DIR:-}"
[ -z "$root" ] && root=$(git rev-parse --show-toplevel 2>/dev/null) || true
[ -z "$root" ] && exit 0
cd "$root" || exit 0

if [ -n "${CLAUDE_SKILLS_DIR:-}" ]; then
  skills_dir="$CLAUDE_SKILLS_DIR"
elif [ -d "$root/.claude/skills" ]; then
  skills_dir="$root/.claude/skills"
else
  skills_dir="$root/skills"
fi
skills_rel="${skills_dir#"$root"/}"

self_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bin="$self_dir/skill-evals"

block=""
changed=$(git status --porcelain -- "$skills_rel/*/SKILL.md" 2>/dev/null | awk '{print $NF}')
for skill_md in $changed; do
  evals_dir="$(dirname "$skill_md")/evals"
  name=$(basename "$(dirname "$skill_md")")

  [ -f "$evals_dir/.exempt" ] && continue   # intentionally opted out

  if ! ls "$evals_dir"/*.md >/dev/null 2>&1; then
    block="$block"$'\n'"  - $name has no evals (see the skill-evals skill for the case-vs-exempt call). If it is a review/generative skill, add a case under $skills_rel/$name/evals/ then run: $bin $name. If it does not fit (process/config/orchestration), exempt it: mkdir -p $skills_rel/$name/evals && echo 'reason' > $skills_rel/$name/evals/.exempt"
    continue
  fi

  current=$(shasum -a 256 "$skill_md" | awk '{print $1}')
  recorded=""
  [ -f "$evals_dir/.last-run.json" ] && recorded=$(jq -r '.skill_md_sha256 // ""' "$evals_dir/.last-run.json")
  if [ "$current" != "$recorded" ]; then
    block="$block"$'\n'"  - $name changed but its evals were not re-run. Run: $bin $name"
  fi
done

[ -z "$block" ] && exit 0
reason="A refined skill must have its evals re-run, or be explicitly exempt - old cases may have regressed unseen:$block"
jq -n --arg r "$reason" '{decision:"block",reason:$r}'

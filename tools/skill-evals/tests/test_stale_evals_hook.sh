#!/usr/bin/env bash
# Drives bin/stale-evals-hook.sh's stdin/stdout contract against scratch git repos
# in both skills-dir conventions. No model calls - file presence and hash compares only.
set -euo pipefail

hook="$(cd "$(dirname "${BASH_SOURCE[0]}")/../bin" && pwd)/stale-evals-hook.sh"
fail=0

assert_blocks() {
  local desc="$1" repo="$2"
  local out
  out=$(cd "$repo" && CLAUDE_PROJECT_DIR="$repo" printf '{"stop_hook_active":false}' | CLAUDE_PROJECT_DIR="$repo" "$hook")
  if ! printf '%s' "$out" | jq -e '.decision == "block"' >/dev/null 2>&1; then
    echo "FAIL: $desc - expected a block decision, got: $out"
    fail=1
  else
    echo "PASS: $desc"
  fi
}

assert_passes() {
  local desc="$1" repo="$2"
  local out
  out=$(cd "$repo" && printf '{"stop_hook_active":false}' | CLAUDE_PROJECT_DIR="$repo" "$hook")
  if [ -n "$out" ]; then
    echo "FAIL: $desc - expected silent exit 0, got: $out"
    fail=1
  else
    echo "PASS: $desc"
  fi
}

make_repo() {
  local repo="$1" skills_rel="$2"
  rm -rf "$repo"
  mkdir -p "$repo"
  (cd "$repo" && git init -q)
  mkdir -p "$repo/$skills_rel/demo/evals"
  echo "# demo" > "$repo/$skills_rel/demo/SKILL.md"
  (cd "$repo" && git add -A && git commit -q -m init)
}

for layout in "skills" ".claude/skills"; do
  repo=$(mktemp -d)
  make_repo "$repo" "$layout"

  # stop_hook_active short-circuit
  out=$(cd "$repo" && printf '{"stop_hook_active":true}' | CLAUDE_PROJECT_DIR="$repo" "$hook")
  [ -z "$out" ] && echo "PASS: stop_hook_active short-circuit ($layout)" || { echo "FAIL: stop_hook_active short-circuit ($layout): $out"; fail=1; }

  # dirty SKILL.md, no evals -> block
  echo "# demo v2" > "$repo/$layout/demo/SKILL.md"
  assert_blocks "no evals blocks ($layout)" "$repo"

  # .exempt present -> pass
  echo "process skill" > "$repo/$layout/demo/evals/.exempt"
  assert_passes "exempt skips ($layout)" "$repo"
  rm "$repo/$layout/demo/evals/.exempt"

  # a case exists but .last-run.json is stale -> block
  echo "## Scenario" > "$repo/$layout/demo/evals/case.md"
  echo '{"skill_md_sha256":"deadbeef"}' > "$repo/$layout/demo/evals/.last-run.json"
  assert_blocks "stale hash blocks ($layout)" "$repo"

  # hash matches current SKILL.md -> pass
  current=$(shasum -a 256 "$repo/$layout/demo/SKILL.md" | awk '{print $1}')
  echo "{\"skill_md_sha256\":\"$current\"}" > "$repo/$layout/demo/evals/.last-run.json"
  assert_passes "fresh hash passes ($layout)" "$repo"

  rm -rf "$repo"
done

exit $fail

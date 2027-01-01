#!/usr/bin/env bash
# One-shot, read-only call to a model in the agent lineup. Prompt is read from stdin.
#
# Usage: ask-model.sh <model> [effort]
#   claude-opus-5-5             Claude Code, plan mode (--effort when given)
#   gpt-6.2-sol | gpt-6.2-astra Codex CLI, read-only sandbox (--effort defaults to low)
#   gemini-4-neon               Gemini CLI, plan (read-only) mode
#   opencode-go/<model>         opencode plan agent (appends #<effort> when given)
set -euo pipefail

# The CLIs are mise shims; keep its activation banner out of the answer.
export MISE_QUIET=1

model="${1:?usage: ask-model.sh <model> [effort]}"
effort="${2:-}"
prompt="$(cat)"

case "$model" in
  claude-*)
    cmd=(claude -p --model "$model" --permission-mode plan)
    if [[ -n "$effort" ]]; then
      cmd+=(--effort "$effort")
    fi
    "${cmd[@]}" "$prompt"
    ;;
  gpt-*)
    out="$(mktemp)"
    trap 'rm -f "$out"' EXIT
    # codex streams progress on stdout; keep it out of the answer but visible on stderr.
    codex exec --skip-git-repo-check --sandbox read-only --ephemeral \
      -m "$model" --effort "${effort:-low}" -o "$out" - <<<"$prompt" >&2
    cat "$out"
    echo
    ;;
  gemini-*)
    if [[ -n "$effort" ]]; then
      echo "ask-model.sh: ignoring effort '$effort' for gemini CLI" >&2
    fi
    # --skip-trust keeps plan mode; untrusted folders fall back to the approval-prompting default.
    gemini -m "$model" --approval-mode plan --skip-trust -p "$prompt"
    ;;
  opencode-go/*)
    opencode_model="$model"
    if [[ -n "$effort" && "$model" != *"#"* ]]; then
      opencode_model="${model}#${effort}"
    fi
    # --pure skips plugins, whose load banners would land in the answer.
    opencode run --pure --agent plan -m "$opencode_model" "$prompt"
    ;;
  *)
    echo "ask-model.sh: unknown model '$model'; see the lineup in agents/AGENTS.md" >&2
    exit 2
    ;;
esac

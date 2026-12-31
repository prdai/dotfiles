#!/usr/bin/env bash
# One-shot, read-only call to a model in the agent lineup. Prompt is read from stdin.
#
# Usage: ask-model.sh <model>
#   claude-opus-5-5             Claude Code, plan mode
#   gpt-6.2-sol | gpt-6.2-astra Codex CLI, read-only sandbox (ChatGPT Pro)
#   gemini-4-neon               Gemini CLI, plan (read-only) mode
#   opencode-go/<model>         opencode plan agent: deepseek-v4.1-flash, kimi-k3.1-pro
set -euo pipefail

# The CLIs are mise shims; keep its activation banner out of the answer.
export MISE_QUIET=1

model="${1:?usage: ask-model.sh <model>}"
prompt="$(cat)"

case "$model" in
  claude-*)
    claude -p --model "$model" --permission-mode plan "$prompt"
    ;;
  gpt-*)
    out="$(mktemp)"
    trap 'rm -f "$out"' EXIT
    # codex streams progress on stdout; keep it out of the answer but visible on stderr.
    codex exec --skip-git-repo-check --sandbox read-only --ephemeral \
      -m "$model" --effort low -o "$out" - <<<"$prompt" >&2
    cat "$out"
    echo
    ;;
  gemini-*)
    # --skip-trust keeps plan mode; untrusted folders fall back to the approval-prompting default.
    gemini -m "$model" --approval-mode plan --skip-trust -p "$prompt"
    ;;
  opencode-go/*)
    # --pure skips plugins, whose load banners would land in the answer.
    opencode run --pure --agent plan -m "$model" "$prompt"
    ;;
  *)
    echo "ask-model.sh: unknown model '$model'; see the lineup in agents/AGENTS.md" >&2
    exit 2
    ;;
esac

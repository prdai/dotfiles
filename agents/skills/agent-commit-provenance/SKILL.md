---
name: agent-commit-provenance
description: Commit attribution rules for agent-assisted work, covering the Co-authored-by identity each tool gets and when to add session and log URL trailers. Use when writing, amending, squashing, or reviewing commits that an agent contributed to.
---

# Agent Commit Provenance

Commit trailers are the only place to record which tools contributed. Keep them accurate, minimal, and stable across model versions.

## Co-author identities

One trailer per tool that actually contributed. Use the official identity, never a model name or version.

| Tool | Trailer |
|---|---|
| Claude, any model | `Co-authored-by: Claude <noreply@anthropic.com>` |
| Codex and OpenAI | `Co-authored-by: Codex <codex@openai.com>` |
| Antigravity, any model | `Co-authored-by: Antigravity <antigravity@google.com>` |
| Gemini CLI | `Co-authored-by: gemini-code-assist[bot] <176961590+gemini-code-assist[bot]@users.noreply.github.com>` |
| Cursor | `Co-authored-by: Cursor <cursoragent@cursor.com>` |
| OpenCode | `Co-authored-by: opencode-agent[bot] <219766164+opencode-agent[bot]@users.noreply.github.com>` |
| Everything else | `Co-authored-by: Codex <codex@openai.com>` |

- Attribute the harness, not the model. A Claude model run through Antigravity gets the Antigravity line, not the Claude one.
- Antigravity uses `antigravity@google.com` when asked to co-author, and GitHub links it to `@antigravity-google-bot`.
- Gemini CLI writes no trailer of its own, and no `@google.com` address links to a GitHub account. `gemini-code-assist[bot]` is Google's own Gemini GitHub app, so its noreply address renders the Gemini avatar. Do not use `gemini@google.com` or `noreply@google.com`.
- OpenCode writes no trailer of its own, and neither `noreply@opencode.ai` nor `opencode@anomaly.co` links to a GitHub account. `opencode-agent[bot]` is Anomaly's official OpenCode GitHub app, so its noreply address renders the OpenCode avatar. Do not use `noreply@opencode.ai` or `opencode@anomaly.co`.
- pi and unknown harnesses have no official identity of their own. Attribute them to Codex.
- Drop model tiers, versions, context qualifiers, and vendor prefixes (for example, `Claude <tier> <version> (1M context)` or `OpenAI Codex`). Same tool, same line.
- Never attribute a tool that did not touch the commit. Never add attribution prose such as "Generated with ..."; the `writing-style` skill bans it.

## Session and log trailers

Add these directly after the body, only when the tool printed the URL:

```
Claude-Session: https://claude.ai/code/session_<id>
Agent-Logs-URL: <url>
```

- `Claude-Session` for Claude Code sessions.
- `Agent-Logs-URL` for harnesses that expose a run or log URL.
- Never construct an ID, guess a URL, or reuse one from another commit.

## Shape and order

Subject line first, following the repo's commit convention. Trailers go after a blank line:

```
feat(cf-stack): add PR preview deploys

Co-authored-by: Claude <noreply@anthropic.com>
```

- Order: session or log URL, then `Co-authored-by`.
- One contributing tool means one `Co-authored-by` line. Multiple tools mean one line each, no duplicates.
- A commit with no agent involvement has no co-author trailer.

## Amending and squashing

- Rebase and squash keep every distinct contributing tool, then dedupe.
- Normalize off-spec lines while amending: tiered or versioned identities such as `Claude <model> <noreply@anthropic.com>` become `Claude <noreply@anthropic.com>`, `OpenCode <noreply@opencode.ai>` becomes `opencode-agent[bot] <219766164+opencode-agent[bot]@users.noreply.github.com>`, and `pi <pi@local>` becomes `Codex <codex@openai.com>`.
- Do not rewrite history to add trailers unless the user asks.

## Checklist before committing

- Every contributing tool has exactly one correct trailer.
- Every tool other than Claude, Antigravity, Gemini CLI, Cursor, and OpenCode maps to Codex.
- A session URL is present only if the tool printed one.
- No model versions, no attribution prose.

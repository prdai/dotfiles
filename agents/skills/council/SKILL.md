---
name: council
description: Runs a critical decision or code review through four independent models, an anonymized peer review, and a chaired verdict, looping until delegates are satisfied. Use when a decision hits the critical bar (irreversible or destructive action, public API or architecture, large refactor or release, production incident) or when the user says "council", "council this", "run the council", "critical check", or "pressure-test this". Do not use for routine edits, factual lookups, or reversible low-cost choices.
---

# Council

Four models answer independently. They review each other blind. The current
agent chairs and verifies. The point is to surface disagreement, not manufacture
consensus.

## When to convene

Convene only when at least one is true:

- irreversible or destructive action: delete, force-push, credential change, infra teardown
- public API, architecture, or dependency contract
- large refactor, release, or breaking change
- production incident, rollback, or hotfix
- anything else the user explicitly flags as critical

Do not convene for routine edits, formatting, single-file fixes, factual
lookups, brainstorming without stakes, or anything cheap to reverse.

The agent proposes, the user confirms. Check provider usage limits first
(`AGENTS.md` → "Usage limits"), then state which criterion matched, the proposed
voices with each voice's reasoning effort and brief task-fit rationale plus any
quota-driven substitutions (or that limits could not be checked), and the cost
(four voices, two rounds, eight model calls), then wait for an explicit yes.
Manual triggers: "council", "council this", "run the council", "critical check",
"pressure-test this".

## Before a review round

When the request is a code review, address outstanding PR comments, fix known
issues, and run relevant checks first. Give council the updated implementation;
do not defer known fixes until reviews return. If the user wants to discard the
implementation and explore new ideas, skip fixes to code being replaced.

## Voices

Discover available providers, models, and effort options at runtime
(`orchestrator_capabilities` in T3 Code, or installed CLI catalogs such as
`opencode models` outside T3 Code) and pick four voices from distinct model
families across the configured providers in `AGENTS.md` → "Models and Routing".

Tailor both the model tier and reasoning effort of each voice to the specific
decision or review at hand rather than using a fixed lineup:

- Match model strengths to the task: coding/systems models for code, infra, or
  migration reviews; long-context/multimodal models for repo-wide diffs, long
  specs, or visual/UI checks; strong research/reasoning models for architecture,
  API contracts, or policy tradeoffs.
- Set each voice's reasoning effort via its live catalog option
  (`reasoningEffort`, `effort`, `thought_level`, `variant`) or CLI effort arg:
  use higher effort (`medium` to `high`) for subtle, adversarial, or
  irreversible decisions, and lighter effort (`low` to `medium`) for bounded
  reviews, sanity-check voices, or tight quota. Round 2 peer review can use
  lighter effort than Round 1 when critiques are straightforward.

In T3 Code, voices run via read-only `delegate_task` with the chosen provider,
model, and effort `target.options` (or through
`~/.dotfiles/scripts/ask-model.sh <model> [effort]` for CLI-backed voices).
Outside T3 Code, every voice runs through
`~/.dotfiles/scripts/ask-model.sh <model> [effort]`, which routes by model id
prefix to Claude Code, Codex, Gemini CLI, or opencode in read-only mode.

Any voice from the same family as the chair runs in a fresh session with no
chair context, but still shares the chair's training. Keep that in mind when it
sides with the chair.

A project overrides the selection in its `AGENTS.md` with:

```
Council: <model-1>, <model-2>, <model-3>, <model-4>
```

Members are model ids available in `delegate_task` or `ask-model.sh`. Use the
override when it is in context. If the user names council members, use those.
Members must come from configured providers in `AGENTS.md` → "Models and
Routing". The chair is the agent reading this skill. Never delegate the chair.
If a named member is unavailable, report it instead of substituting.

### Usage limits

Before finalizing voices, check provider quotas per `AGENTS.md` → "Usage limits"
(`t3 usage limits`). A two-round council makes two calls per voice (multiply by
the number of voices sharing a provider).

- If a preferred voice's provider pool is exhausted (`0%` remaining) or low on
  headroom (`<20%` on an active window not resetting soon), substitute another
  currently-available model on a configured provider pool with headroom while
  preserving family diversity.
- If a `Council:` override or user-named member sits on an exhausted or
  low-headroom provider, report the remaining percentage and reset time and wait
  for the user to confirm or name a substitute instead of swapping silently.
- If limits cannot be read, note that and proceed with the best available
  diverse set of voices.

## Build the blind input

Write one neutral decision brief:

- the decision as a question, without the user's preference, recommendation, or lean
- facts and constraints, including relevant file paths and short excerpts
- success criteria and what is out of scope
- open unknowns

Do not include "the user thinks", "I lean toward", or any phrasing that invites
agreement. If the decision only exists because of the user's proposal, state it
as "Evaluate: migrate X to Y", not "Should we do what the user wants".

## Round 1: independent answers

Send the same brief to all four, in parallel. Tell each voice:

- it is one of four independent advisors and cannot see the others
- do not edit files, do not run commands, do not ask questions, do not start subagents
- label uncertain facts as unverified

Ask for:

1. recommendation in one sentence
2. strongest case for it, max five bullets
3. strongest case against it and its failure modes, max five bullets
4. assumptions made
5. what evidence would change the recommendation
6. for a code review, a score out of 10

### Running the voices

Run all four in parallel, one background job each:

```bash
mkdir -p /tmp/council
brief=/tmp/council/brief.md
ask=~/.dotfiles/scripts/ask-model.sh
"$ask" "$VOICE_1" "${EFFORT_1:-}" < "$brief" > /tmp/council/voice-1.md 2> /tmp/council/voice-1.err &
"$ask" "$VOICE_2" "${EFFORT_2:-}" < "$brief" > /tmp/council/voice-2.md 2> /tmp/council/voice-2.err &
"$ask" "$VOICE_3" "${EFFORT_3:-}" < "$brief" > /tmp/council/voice-3.md 2> /tmp/council/voice-3.err &
"$ask" "$VOICE_4" "${EFFORT_4:-}" < "$brief" > /tmp/council/voice-4.md 2> /tmp/council/voice-4.err &
wait
```

No voice caps tokens; each runs to its own stop. Reasoning-heavy or
remote-hosted voices can take several minutes; that is normal, not a hang. If a
call exits non-zero, its error sits in that voice's `.err` file: report it and
continue with the others. Do not retry more than once.

Keep the four outputs separate and labelled by voice. If one provider cannot run
at all (Claude, Codex, or opencode not logged in, network down), report that
gap; do not invent answers for the missing voices.

## Round 2: anonymized peer review

Relabel the answers A, B, C, D in a fixed order. Remove model names and anything
self-identifying. Send all four answers to all four voices with:

- the same neutral brief
- all four anonymous answers
- do not guess authors
- do not converge for agreement's sake

Ask for:

1. ranking by decision quality, with reasons
2. factual errors or unsupported claims, quoted
3. the strongest objection to the current leading answer
4. whether their round-1 view changed, and why

Use the same scripts and the same parallel pattern. Keep the label map to
yourself until synthesis.

## Synthesis

Before writing the verdict, verify what is cheap to verify: repo facts,
versions, documented API behavior, current official docs. The chair does this,
not the voices. If a claim cannot be checked, keep it in `Unverified`.

Output in chat:

```
Verdict: <recommendation>
Confidence: high | medium | low, with the reason
Consensus: <what held across voices>
Disagreements: <the real split, with the strongest dissent quoted or paraphrased>
Evidence checked: <what was verified, how>
Unverified: <claims left unchecked>
What would change this: <the evidence or condition>
Bias check: <relation to the user's stated position; say plainly if the evidence contradicts it>
Next step: <one action>
```

Rules:

- Majority is not truth. Model agreement is not evidence; shared training bias is possible.
- Preserve dissent. Do not average incompatible recommendations.
- Do not soften a verdict to match the user. If their position lost, say so.
- Do not say "all four agreed" unless they did.
- Do not edit code during the council. Implement only after the verdict and the user's go-ahead.

## Loop after fixes

When the council recommends changes and the user agrees, make them and request a
fresh round. Count each full review pass as one round; a fresh review after
fixes starts a new round. Continue until all delegates are satisfied or an item
stays disputed after two replies, then show both sides in two or three lines and
let the user decide.

Do not let repeated reviews grow scope. Keep the change at the size the goal
needs, decline nits with a written reason, and prefer fixes that delete or
narrow code.

## Council results in a PR

If the work ends in a pull request, put the results in the PR description, above
the model and harness line:

```markdown
## Council review

Rounds: 2

| Delegate | Round 1 | Round 2 |
| --- | --- | --- |
| <model 1> | 7/10 | 9/10 |
| <model 2> | 7/10 | 9/10 |
| <model 3> | 7/10 | 9/10 |
| <model 4> | 8/10 | 9/10 |
```

Use the real delegate names. If a delegate gives no score, write `no score`; do
not invent one. If the PR is open, edit the description instead of posting a
comment. If there is no PR, put the same results in the final reply only.

## Failure handling

| Failure | Action |
|---|---|
| One voice fails | Continue with three, state the gap, lower confidence |
| Two or more fail | Stop. Report the errors. Do not invent answers |
| Round 2 partial | Synthesize from available reviews, mark confidence low |
| Same decision asked twice | Reuse the verdict unless new evidence exists |

Retry a failed voice at most once.

## Cost

Eight model calls across a two-round pass: four independent answers, then four
reviews. Subscription-backed providers draw from their active quota windows;
metered providers (such as OpenCode Go) bill per token, with larger reasoning
models costing more than fast tiers. Do not run the council twice for the same
decision without new evidence. If a model is unavailable or out of quota,
report the gap instead of reaching for an unconfigured provider. Check
`t3 usage limits` before proposing or running a pass.

Origin: adapted from Karpathy's LLM Council by way of aiwithremy/claude-skills-llm-council and gcpdev/llm-council-skill, merged with t3dotgg/tstack council.

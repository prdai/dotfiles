---
name: arena
description: Runs N parallel candidates at the same task, picks one base, and grafts the strongest parts of the losers into it. Use for /arena, "arena this", "throw it in the arena", or when a single attempt at a non-trivial artifact would lock in the wrong shape.
---

# Arena

Several models attempt the same artifact independently. You pick a base against a
written rubric, port the best ideas from the losers, and verify the result. The
point is coverage of shape, not a vote.

Open a todolist with one entry per phase (Frame, Fan out, Cross-judge, Pick,
Graft, Verify) before launching anything.

## Phase A: Frame

Every candidate gets the same prompt, so the prompt is the contract.

1. State the artifact each candidate is producing.
2. Derive the rubric: 3-6 concrete, gradeable criteria for success on this task.
   The rubric is your picker's tool in Phase D. Candidates only see the task.
3. Pick the runners and their reasoning effort for the specific artifact.
   - Call `orchestrator_capabilities` once per thread before the first
     `delegate_task`, then check provider usage limits per `AGENTS.md` →
     "Usage limits" (`t3 usage limits`) before choosing models, counts, and
     reasoning effort.
   - Default trio: pick three models across distinct configured providers from
     the live `orchestrator_capabilities` catalog (one candidate per provider),
     tailoring each provider's model tier and live effort option
     (`reasoningEffort`, `effort`, `thought_level`, `variant`) to the artifact
     per `AGENTS.md` → "Models and Routing": coding models for implementations
     or refactors, long-context/multimodal models for UI/visual or repo-wide
     artifacts, and strong reasoning/writing models for architecture, specs, or
     complex algorithms. Runners come only from configured providers in
     `AGENTS.md` → "Models and Routing".
   - Match reasoning effort and speed per runner to artifact difficulty and
     quota: `medium` to `high` for subtle architecture, concurrency, or
     correctness tradeoffs; `low` to `medium` for generation-bound variants, UI
     explorations, or straightforward prototypes. Do not default every runner to
     max effort or the heaviest tier when the task does not need it.
   - If a preferred provider pool is exhausted (`0%` remaining) or low on
     headroom (`<20%` on an active window not resetting soon), step down effort
     or swap that slot to another currently-available model on a configured
     provider pool with headroom. Do not fan out multiple copies or high
     reasoning effort on a low-headroom provider.
   - A project overrides the trio in its `AGENTS.md` with
     `Arena: providerInstanceId:model:option=value, ...`. Use the override when it
     is in context.
   - If the user names runners, use those. If a named or overridden provider or
     model is unavailable, exhausted, or critically low on quota, report it with
     the remaining percentage and reset time instead of substituting silently.
   - Spawn more runners when the arena covers multiple design directions. Use the
     same model N times when the work is generation-bound rather than
     judgment-sensitive.
4. Give each candidate its own output location. Use `isolation: "worktree"` on
   `delegate_task` so candidates cannot see or clobber each other's edits. If
   worktrees are unavailable, use `/tmp/arena-<slug>/candidate-<n>/`.

## Phase B: Fan out

Spawn all N candidates in one message with `mode: "async"`, each with the task,
the shared grounding, its own output path, and instructions to produce the
artifact plus a short rationale naming the alternatives it considered and what it
rejected.

Use `delegate_task` for any runner that differs from your provider or needs a
worktree or settings beyond yours. Use your native subagent tool only for a
runner that uses your own provider, model, and settings.

Fan out runs in parallel. Do not start Phase C until every candidate has
finished. If a candidate produces no output, continue with N-1 and note the
dropout.

## Phase C: Cross-judge

After all candidates complete, spawn one read-only judge on a configured
provider other than the one running this agent. Match the judge's model and
reasoning effort to the rubric (higher reasoning for subtle correctness,
architecture, or security criteria; long-context/multimodal for large diffs,
long docs, or visual artifacts; lighter effort for straightforward rubrics),
choosing a provider pool with headroom from the Phase A usage check (or a fresh
`t3 usage limits` check) and stepping down or switching to another non-parent
provider if the first choice's pool is tight or exhausted.

Outside T3 Code, run the judge with
`~/.dotfiles/scripts/ask-model.sh <model> [effort]` using a model available in
that provider's CLI.

If the parent's provider cannot be determined, try configured providers in
catalog order and say the vendor check did not run. If every candidate judge
provider is unavailable, skip the judge, pick the base alone in Phase D, and
say so.

The judge sees the rubric and the candidates by path label only, scores each
criterion, and recommends a base with rationale. It must not edit files or run
commands. It runs in parallel with your own reading in Phase D. Do not spawn it
while candidates are still writing.

## Phase D: Pick a base

Read every candidate end to end before picking. Score each against the rubric
criterion by criterion, not on holistic feel, and compare with the cross-judge
when Phase C ran one.

Agreement on the base confirms the pick. Disagreement means one of you is biased
or the rubric was ambiguous. Read both rationales before deciding.

Pick the base a future maintainer can extend most easily without breaking its
invariants. When two feel tied, prefer the cleaner boundary or smaller surface
area.

## Phase E: Graft

Walk each losing candidate once more for what is worth porting into the base,
usually one or two things per candidate, not most of it. Fold each graft in by
hand so the result stays coherent under one mental model. Do not paste
mechanically, and keep the code style of the base.

If the candidates converge on one shape, that is strong agreement. Note it and
ship the consensus shape. No graft is needed. If they diverge wildly, Phase A
was under-specified: reframe and re-run rather than averaging the divergence.

## Phase F: Verify

Verify the synthesized artifact like any other output: run the checks, compare
against the rubric, and report what was and was not verified. When the base or
any graft came from a non-Claude runner, run a review round on the result per
`AGENTS.md` → "Review Rounds" before reporting. If verification
finds a problem the arena missed, either Phase A was wrong (reframe and re-run)
or a candidate caught it and you missed the graft (go back to Phase E). Do not
paper over it.

## Failure handling

| Failure | Action |
|---|---|
| One candidate fails | Continue with N-1, note the dropout |
| Fewer than two candidates succeed | Re-run the arena or fall back to a single attempt and say so |
| Cross-judge unavailable | Pick the base alone and say so |
| Candidates converge | Ship the consensus shape, skip the graft |
| Candidates diverge wildly | Reframe Phase A and re-run |

Retry a failed candidate at most once.

## Outputs

One synthesized artifact, plus a short synthesis note alongside it:

- the base chosen and why
- the cross-judge's verdict, or that Phase C skipped the judge
- each graft with its source candidate
- what was rejected and why
- convergence or dropouts
- runners and judge used (model and effort), plus any quota-driven swaps (or that usage limits could not be checked)
- the verification result

Origin: adapted from cursor/plugins pstack arena for this repo's providers and
T3 Code delegation. MIT, Copyright (c) 2026 Lauren Tan. See
[../ATTRIBUTION.md](../ATTRIBUTION.md).

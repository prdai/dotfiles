---
name: swarm
description: Fan out N parallel workers, drain them, and return one consolidated report. Use for /swarm, "swarm this", or parallel coverage, races, gauntlets, and exploration.
---

# Swarm

Fan out N parallel workers across slices or identical race briefs, drain their
terminal results, and return one consolidated report.

## Start

Open a todolist with one entry per phase before launching anything:

1. Frame
2. Fan out
3. Aggregate
4. Report

## Phase A: Frame

1. State the done predicate and the artifact or report the swarm must return.
2. Choose the shape: partition into slices, race N workers on identical briefs,
   or mix both. For a race or mixed shape, declare `first pass`, `rank all`, or
   `best-of` before spawning.
3. Pick each worker's model and reasoning effort for its specific task.
   - Call `orchestrator_capabilities` once per thread before the first
     `delegate_task`, then check provider usage limits per `AGENTS.md` ->
     "Usage limits" (`t3 usage limits`, or `opencode-mystatus` outside T3 Code)
     before choosing models, worker count, and reasoning effort.
   - Choose models and effort from configured providers in `AGENTS.md` ->
     "Models and Routing" (never hardcode model names) using each model's live
     effort option (`reasoningEffort`, `effort`, `thought_level`, `variant`).
   - Match model tier and reasoning effort to each slice or role rather than
     inheriting one heavy model across the whole fan-out: fast/cheap models at
     `low` effort for scouting, search, classification, or mechanical sweeps;
     coding models at `low` (default) to `medium` effort for well-specified
     code/test slices; stronger reasoning models at `medium` to `high` effort
     only for hard debugging, security audits, or design-heavy slices;
     long-context/multimodal models for repo-wide reads or visual checks. Omit
     `model` to inherit the parent only when the parent model and effort
     genuinely fit that slice.
   - If a preferred provider pool is exhausted (`0%` remaining) or low on
     headroom (`<20%` on an active window not resetting soon), avoid fanning out
     multiple workers or high reasoning effort on it; step down effort or swap
     to another available model on a configured provider pool with headroom and
     note the swap.
   - A project overrides worker selection in its `AGENTS.md` with
     `Swarm: providerInstanceId:model:option=value, ...`. Use the override when
     it is in context. If a user-named or overridden model is unavailable,
     exhausted, or critically low on quota, report the remaining percentage and
     reset time instead of substituting silently.
   - For a model race, name each arm's model and reasoning effort up front so
     every contender fits the task and remaining quota.
4. Give each writing worker its own writable location (`isolation: "worktree"`
   on `delegate_task`, or a dedicated path such as `/tmp/swarm-<slug>/worker-<n>/`
   when worktrees are unavailable). When workers verify or measure commits, each
   brief names the exact SHAs. A measurement brief also names the method (sample
   count, what one sample is, order). The worker records both in its result.

## Phase B: Fan out

Spawn all N workers in one message with `mode: "async"`.

- In T3 Code, use `delegate_task` for any worker that differs from your
  provider, needs a worktree, or needs settings beyond yours. Use your native
  subagent tool only for a worker on your own provider, model, and settings.
- Outside T3 Code, use the harness's subagent tool (`Agent` in Claude Code,
  `task` in OpenCode, `spawn_agent` in Codex) with separate worktrees or output
  paths for writers. If the harness has no subagent tool, run the workers
  serially.

Every brief stands alone. Include the goal, scope, exact slice or race arm, how
to verify, and what to report. Reports use `PASS`, `ISSUES`, or `BLOCKED` with
evidence. A worker that can prove a defect reports `ISSUES` and lists every
issue it can prove, not only the first.

If a worker drops out, proceed with N-1 and note it.

## Phase C: Aggregate

Wait for terminal results. Drop a result that does not record the SHAs and
method its brief names, and respawn that worker once. After a second miss,
record a gap; a gap does not count as a pass.

For coverage, every required slice needs a result. For a race, apply the
selection rule declared up front (`first pass`, `rank all`, or `best-of`). When
non-Claude workers produce code or load-bearing outputs that will be kept or
reported as verified, run a review round per `AGENTS.md` -> "Review Rounds"
before reporting. Do not paste raw worker dumps.

## Phase D: Report

Return one consolidated in-chat report with:

- result table (slice or arm, model/effort, status, key evidence)
- issue one-liners
- gaps or dropouts
- race rule when used
- any quota-driven model swaps (or that usage limits could not be checked)

Origin: adapted from backnotprop/pstack (also mirrored in cursor/plugins pstack)
swarm for this repo's providers and T3 Code delegation. MIT, Copyright (c) 2026
Lauren Tan. See [../ATTRIBUTION.md](../ATTRIBUTION.md).

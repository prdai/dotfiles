---
name: tailscale-remote
description: Discovers Tailscale tailnet peers, checks live CPU, RAM, and battery headroom, and runs standalone, parallel, or cross-OS commands over SSH with ephemeral /tmp sandboxes and result pull-back. Use when asked to execute commands on another device, offload heavy builds/tests/scripts to an idle peer, parallelize work across machines, or run OS-specific checks (such as macOS or Linux) on another machine in the tailnet.
---

# Tailscale Remote

Offload standalone, parallel, or platform-specific work to idle peers on the current Tailscale tailnet and pull outputs back so the remote hop stays transparent. Peers come from `tailscale status --json` and use standard non-interactive `ssh`, which works with both Tailscale SSH servers and passwordless OpenSSH peers without extra configuration.

## When to offload vs ask first

| Workload | Policy |
|---|---|
| Standalone, stateless, or parallelizable jobs (builds, tests, lints, benchmarks, scripts, cross-OS checks) | Offload automatically when an eligible peer is idle; fall back locally if none qualify. |
| Editing persistent files outside `/tmp` on a remote peer (repos, configs, global installs) | Ask first unless the user explicitly targeted that host. |
| Running `sudo`, restarting services, or leaving background daemons behind | Ask first. |
| Heavy compute on a laptop running on battery | Skip automatically; only override with `--allow-battery` when the user asks. |

Present the command result directly as part of the task output. Mention the remote host only when relevant (platform differences, explicit host requests, or failure diagnostics).

## Step 1: pick an idle peer

Run the bundled probe script to inspect online peers in parallel and check live CPU load (`<= 60%`), free RAM (`>= 20%` and `>= 1024 MB`), and power state (AC vs battery):

```bash
agents/skills/tailscale-remote/scripts/ts-peers.sh
agents/skills/tailscale-remote/scripts/ts-peers.sh --include-offline
agents/skills/tailscale-remote/scripts/ts-peers.sh --pick
agents/skills/tailscale-remote/scripts/ts-peers.sh --pick --os darwin
```

- `--pick` prints the highest-headroom ready target (preferring direct connections, AC power, free cores, and free RAM) and exits `0`, or exits `2` when no peer qualifies.
- If `--pick` exits non-zero and the user did not require a specific remote host or OS, run the job locally instead.

## Step 2: run with guardrails

Always use non-interactive SSH flags (`-o BatchMode=yes -o ConnectTimeout=3 -o StrictHostKeyChecking=accept-new`) so unreachable or unauthenticated peers fail fast rather than hanging.

Wrap offloaded compute with `nice -n 15` (plus `ionice -c 3` on Linux when present) and a bounded timeout so interactive desktop sessions on the peer stay smooth:

```bash
SSH="ssh -o BatchMode=yes -o ConnectTimeout=3 -o StrictHostKeyChecking=accept-new"
HOST="$(agents/skills/tailscale-remote/scripts/ts-peers.sh --pick)"

$SSH "$HOST" '
  run() {
    if command -v ionice >/dev/null 2>&1; then
      nice -n 15 ionice -c 3 "$@"
    else
      nice -n 15 "$@"
    fi
  }
  if command -v timeout >/dev/null 2>&1; then
    timeout -k 10 600 sh -c "nice -n 15 uname -a"
  else
    run uname -a
  fi
'
```

## Step 3: sync ephemeral workspace and pull outputs back

For standalone jobs that need local files, stage into a unique `/tmp/ts-remote-*` directory on the peer, run there, copy requested outputs back even if the command fails, and always delete the remote temp directory afterward:

```bash
SSH="ssh -o BatchMode=yes -o ConnectTimeout=3 -o StrictHostKeyChecking=accept-new"
HOST="$(agents/skills/tailscale-remote/scripts/ts-peers.sh --pick)"
REMOTE_DIR="$($SSH "$HOST" 'mktemp -d /tmp/ts-remote-XXXXXX')"
trap '$SSH "$HOST" "rm -rf \"$REMOTE_DIR\"" >/dev/null 2>&1 || true' EXIT

rsync -az -e "$SSH" \
  --exclude .git --exclude node_modules --exclude .venv \
  --exclude __pycache__ --exclude dist --exclude build --exclude target \
  ./ "$HOST:$REMOTE_DIR/"

rc=0
$SSH "$HOST" "cd '$REMOTE_DIR' && nice -n 15 npm test" || rc=$?

# Pull artifacts or reports back before cleanup
rsync -az -e "$SSH" "$HOST:$REMOTE_DIR/dist" ./ || true
exit "$rc"
```

- Drop `--exclude .git` when the remote command needs Git history or diffs.
- If `rsync` is missing on the peer, stream with `tar`:
  `tar -czf - --exclude .git --exclude node_modules . | $SSH "$HOST" "tar -xzf - -C '$REMOTE_DIR'"`
- For an explicit in-place command on an existing remote path (when the user asks), run directly in that directory without creating or deleting a `/tmp` sandbox.

## Parallel fan-out

Run `ts-peers.sh` once to list all `ready` peers, then run independent shards in parallel (one remote SSH command per ready peer, optionally alongside a local shard). Pull each shard's outputs into distinct local paths so concurrent runs do not overwrite one another.

## Prerequisites

- Local machine authenticated with Tailscale (`tailscale status` succeeds) and `jq` installed.
- Linux peers: enable Tailscale SSH (`tailscale up --ssh`) or run `sshd` with authorized keys.
- macOS peers: enable Remote Login in System Settings -> General -> Sharing and authorize the local SSH key.
- If a peer uses a different username, port, or key, put a standard `Host` entry in `~/.ssh/config` rather than hardcoding host details into shared dotfiles.

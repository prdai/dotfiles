---
name: tailscale-remote
description: Uses the Tailscale CLI and SSH to discover tailnet peers, check live CPU, RAM, and battery headroom, and run standalone, parallel, or cross-OS commands with ephemeral /tmp sandboxes and result pull-back. Use when asked to execute commands on another device, offload heavy builds/tests/scripts to an idle peer, parallelize work across machines, or run OS-specific checks (such as macOS or Linux) on another machine in the tailnet.
---

# Tailscale Remote

Offload standalone, parallel, or platform-specific work to idle peers on the current Tailscale tailnet and pull outputs back so the remote hop stays transparent. Navigate directly with the `tailscale` CLI and standard non-interactive `ssh`, which works with both Tailscale SSH servers and passwordless OpenSSH peers.

## When to offload vs ask first

| Workload | Policy |
|---|---|
| Standalone, stateless, or parallelizable jobs (builds, tests, lints, benchmarks, scripts, cross-OS checks) | Offload automatically when an eligible peer is idle; fall back locally if none qualify. |
| Editing persistent files outside `/tmp` on a remote peer (repos, configs, global installs) | Ask first unless the user explicitly targeted that host. |
| Running `sudo`, restarting services, or leaving background daemons behind | Ask first. |
| Heavy compute on a laptop running on battery | Skip automatically unless the user explicitly asks to run on that laptop. |

Present the command result directly as part of the task output. Mention the remote host only when relevant (platform differences, explicit host requests, or failure diagnostics).

## Step 1: discover peers with the Tailscale CLI

Inspect the tailnet with `tailscale status` (or `tailscale status --json` when checking OS, MagicDNS names, direct vs DERP relay, and Tailscale SSH support):

```bash
tailscale status
tailscale status --json | jq -r '.Peer[] | [.HostName, (.DNSName | sub("\\.$"; "")), .OS, .Online, (if .CurAddr != "" then "direct" else "relay:" + .Relay end), ((.sshHostKeys // []) | length > 0)] | @tsv'
```

Prefer online peers with a direct connection and matching OS. If no peers are online (or none match a required OS), fall back to local execution unless the user specifically required a remote host or OS.

## Step 2: check resource headroom before offloading

Before running compute on a candidate peer, probe its CPU load, free RAM, and power state over non-interactive SSH (`BatchMode=yes` and `ConnectTimeout=3` so unreachable or unauthenticated peers fail fast):

```bash
SSH="ssh -o BatchMode=yes -o ConnectTimeout=3 -o StrictHostKeyChecking=accept-new"

# Linux peer
$SSH "$HOST" 'nproc; awk "{print \$1}" /proc/loadavg; awk "/MemTotal|MemAvailable/" /proc/meminfo; cat /sys/class/power_supply/BAT*/status /sys/class/power_supply/BAT*/capacity 2>/dev/null || true'

# macOS peer
$SSH "$HOST" 'sysctl -n hw.ncpu vm.loadavg hw.memsize; vm_stat | head -n 10; pmset -g batt'
```

Skip the peer if any guardrail trips:

- **CPU load**: normalized 1-minute load (`load1 / cores`) above `60%`.
- **Free RAM**: available memory below `20%` of total or below `1024 MB`.
- **Battery**: laptop currently discharging on battery (`Discharging` on Linux, `Battery Power` on macOS).
- **Unreachable**: SSH refuses the connection, times out, or asks for interactive auth.

When multiple peers qualify, prefer AC-powered machines with a direct Tailscale path and the most free cores and RAM. If none qualify, run locally instead.

## Step 3: run with guardrails

Wrap offloaded commands with low scheduling priority (`nice -n 15`, plus `ionice -c 3` on Linux when installed) and a bounded timeout (default `600s`) so interactive sessions on the peer stay smooth:

```bash
SSH="ssh -o BatchMode=yes -o ConnectTimeout=3 -o StrictHostKeyChecking=accept-new"

# Linux (nice + ionice + timeout)
$SSH "$HOST" 'timeout -k 10 600 nice -n 15 ionice -c 3 <command>'

# macOS (nice; GNU timeout is not installed by default)
$SSH "$HOST" 'nice -n 15 <command>'
```

Use `tailscale ssh "$HOST" -- <command>` instead of plain `ssh` only when MagicDNS is disabled or Tailscale runs in userspace networking mode.

## Step 4: ephemeral `/tmp` sandbox and result pull-back

For standalone tasks that need local files, stage into a temporary directory under `/tmp` on the peer, execute there, pull requested outputs back even if the command returns non-zero, and always remove the remote directory on exit:

```bash
SSH="ssh -o BatchMode=yes -o ConnectTimeout=3 -o StrictHostKeyChecking=accept-new"
REMOTE_DIR="$($SSH "$HOST" 'mktemp -d /tmp/ts-remote-XXXXXX')"
trap '$SSH "$HOST" "rm -rf \"$REMOTE_DIR\"" >/dev/null 2>&1 || true' EXIT

rsync -az -e "$SSH" \
  --exclude .git --exclude node_modules --exclude .venv \
  --exclude __pycache__ --exclude dist --exclude build --exclude target \
  ./ "$HOST:$REMOTE_DIR/"

rc=0
$SSH "$HOST" "cd '$REMOTE_DIR' && nice -n 15 npm test" || rc=$?

rsync -az -e "$SSH" "$HOST:$REMOTE_DIR/dist" ./ || true
exit "$rc"
```

- Drop `--exclude .git` when the remote command needs Git history or diffs.
- If `rsync` is missing on the peer, stream with `tar`:
  `tar -czf - --exclude .git --exclude node_modules . | $SSH "$HOST" "tar -xzf - -C '$REMOTE_DIR'"`
- When the user asks to act on an existing remote directory, run directly in that path without creating or deleting a `/tmp` sandbox.

## Parallel fan-out

Probe online peers in parallel, then launch independent SSH jobs concurrently across the qualifying peers (optionally alongside a local shard). Pull each shard's outputs into distinct local paths so concurrent runs do not overwrite one another.

## Prerequisites

- Local machine authenticated with Tailscale (`tailscale status` succeeds).
- Linux peers: enable Tailscale SSH (`tailscale up --ssh`) or run `sshd` with authorized keys.
- macOS peers: enable Remote Login in System Settings -> General -> Sharing and authorize the local SSH key.
- Put any per-host username, port, or key overrides in `~/.ssh/config` rather than committing personal host details to shared dotfiles.

---
name: tailscale-remote
description: Discovers Tailscale tailnet peers, checks live CPU, RAM, and battery headroom, and executes standalone or parallel commands over SSH with ephemeral /tmp sandboxes and artifact pull-back. Use when asked to run commands on another device, offload heavy builds/tests/scripts to an idle peer, fan out parallel jobs across machines, or execute OS-specific tasks (such as macOS or Linux checks) on another machine in the tailnet.
---

# Tailscale Remote

Offload standalone, parallel, or platform-specific commands to idle peers on the current Tailscale tailnet and bring outputs back into the local workflow. Peers are discovered dynamically from `tailscale status --json` and reached over non-interactive `ssh`, which works with both Tailscale SSH servers and passwordless OpenSSH peers.

## When to offload vs ask first

| Workload | Policy |
|---|---|
| Standalone, stateless, or parallelizable jobs (builds, tests, lints, benchmarks, data scripts, cross-OS checks) | Offload automatically when an eligible peer is idle; fall back locally if none qualify. |
| Mutating persistent files outside `/tmp` on a remote peer (editing repos, configs, installing global packages) | Ask the user first unless they explicitly requested the change on that host. |
| Running `sudo`, restarting services, or leaving long-lived processes behind | Ask the user first. |
| Running heavy compute on a laptop on battery | Skip automatically; only override with `--allow-battery` or `--force` when the user asks. |

Keep remote execution transparent in normal replies. Report the command result directly; mention the remote host only when it matters for context (platform differences, explicit host requests, or failure diagnostics).

## Resource and safety guardrails

The bundled scripts enforce these defaults before running anything remotely:

- **CPU headroom**: skip peers above `60%` normalized 1-minute load (`load1 / cores`).
- **Memory headroom**: skip peers below `20%` available RAM or below `1024 MB` free.
- **Battery protection**: skip laptops currently discharging on battery unless `--allow-battery` is passed.
- **Low-impact scheduling**: wrap remote commands in `nice -n 15` and `ionice -c 3` (on Linux) so interactive desktop sessions stay responsive.
- **Bounded runtime**: apply a `600s` default timeout both locally and remotely (when `timeout` is available on the peer).
- **Non-interactive SSH**: always set `BatchMode=yes`, `ConnectTimeout=3`, `StrictHostKeyChecking=accept-new`, and SSH `ControlMaster` multiplexing so unreachable or unconfigured peers fail fast instead of hanging.
- **Clean sandboxes**: `--sync` runs inside `/tmp/ts-remote-<id>`, pulls requested outputs even on non-zero exit, and deletes the remote sandbox on exit.

## Quick start

Bundled scripts live alongside this file under `scripts/`:

- `scripts/ts_probe.py`: discover peers, probe live resources in parallel, and rank candidates.
- `scripts/ts_exec.py`: select a peer (or target one explicitly), optionally sync a workspace, execute with guardrails, pull artifacts back, and clean up.

### 1. Probe tailnet peers

```bash
scripts/ts_probe.py
scripts/ts_probe.py --include-offline
scripts/ts_probe.py --json
scripts/ts_probe.py --pick --os darwin
```

`--pick` prints the single highest-scoring eligible host name and exits `0`, or exits `2` with skip reasons on stderr when no peer qualifies.

### 2. Run a standalone command with local fallback

```bash
scripts/ts_exec.py --fallback-local -- uname -a
scripts/ts_exec.py --os linux --min-cores 4 --fallback-local -- sh -c 'nproc && free -h'
```

If no remote peer is online, reachable, and idle, `--fallback-local` runs the command on the local machine instead of failing.

### 3. Sync a local directory, run in `/tmp`, and pull results back

```bash
scripts/ts_exec.py --sync . --pull dist --pull test-results.xml --out . -- npm test
```

- `--sync <dir>` uploads the directory with `rsync` (falling back to `tar` over SSH if `rsync` is missing) while excluding `.git`, `node_modules`, `.venv`, `__pycache__`, `dist`, `build`, and `target`.
- Pass `--include-git` when the remote command needs Git metadata, or `--exclude <pattern>` to add more excludes.
- Pass `--pull <rel_path>` (repeatable) to copy build artifacts, logs, or reports back into `--out <dir>` before the sandbox is deleted.

### 4. Target a specific peer or existing remote directory

```bash
scripts/ts_exec.py --host build-box --cwd /srv/app -- git status -sb
scripts/ts_exec.py --host macbook --allow-battery -- sw_vers
```

Explicit `--host` runs still check resource guardrails unless `--force` is passed (or `--no-probe` to skip the probe round-trip).

### 5. Parallel fan-out across multiple peers

Query eligible peers once with `ts_probe.py --json`, filter for `"eligible": true`, then launch independent `ts_exec.py --host <name> --no-probe` processes in parallel (one shard per peer, plus local execution if desired). Keep shard outputs in distinct `--out` paths or distinct filenames so `--pull` does not overwrite sibling results.

## Local overrides (`hosts.json`)

No config file is required when Tailscale SSH or default SSH keys already work. For custom usernames, SSH ports, identity files, tags, or per-host offload rules, create `${XDG_CONFIG_HOME:-$HOME/.config}/tailscale-remote/hosts.json` (or point `TAILSCALE_REMOTE_CONFIG` to a JSON file):

```json
{
  "defaults": {
    "max_load_pct": 60,
    "min_free_mem_pct": 20,
    "min_free_mem_mb": 1024,
    "allow_battery": false,
    "connect_timeout_s": 3,
    "exec_timeout_s": 600,
    "nice": 15
  },
  "hosts": {
    "macbook": {
      "user": "alice",
      "identity_file": "~/.ssh/id_ed25519",
      "allow_battery": false,
      "tags": ["macos", "arm64"]
    },
    "build-box": {
      "allow_auto_offload": true,
      "max_load_pct": 75,
      "tags": ["linux", "gpu"]
    }
  }
}
```

Keep personal hostnames, usernames, and key paths in this local file rather than committing them to shared dotfiles.

## Prerequisites and troubleshooting

- **Local Tailscale**: `tailscale status` must succeed on the invoking machine.
- **Linux peers**: enable Tailscale SSH with `tailscale up --ssh` (recommended, needs no SSH key management) or run `sshd` with authorized keys.
- **macOS peers**: enable System Settings -> General -> Sharing -> Remote Login and authorize the local public key in `~/.ssh/authorized_keys` on the Mac (or configure `user` and `identity_file` in `hosts.json`).
- **Verify setup**: run `scripts/ts_probe.py --include-offline`. Any peer showing `skip: ssh: Connection refused` or `Permission denied` needs SSH enabled or key auth added on that peer.

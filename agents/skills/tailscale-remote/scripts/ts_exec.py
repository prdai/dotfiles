#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import secrets
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from ts_lib import (
    DEFAULT_PROBE_TIMEOUT_S,
    DEFAULT_SYNC_EXCLUDES,
    HostConfig,
    LocalConfig,
    PeerInfo,
    ProbeResult,
    Requirements,
    build_ssh_base,
    discover_peers,
    evaluate_peer,
    find_peer,
    host_config_for,
    load_config,
    pick_best,
    probe_all,
    probe_peer,
    ssh_destination,
    wrap_remote_command,
)

REMOTE_SANDBOX_PREFIX = "/tmp/ts-remote-"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run a command on an idle Tailscale peer with optional sandbox sync and artifact pull-back.",
        epilog="Separate remote command arguments with --, e.g. ts_exec.py --sync . -- pytest -q",
    )
    parser.add_argument("--host", help="target a specific Tailscale peer by name, DNS, or IP")
    parser.add_argument("--os", help="require OS (linux or darwin/macos)")
    parser.add_argument("--arch", help="require CPU architecture (x86_64 or arm64)")
    parser.add_argument("--tag", action="append", default=[], help="require tag (repeatable)")
    parser.add_argument("--min-cores", type=int, default=1, help="minimum CPU cores")
    parser.add_argument("--min-ram-mb", type=int, default=0, help="minimum available RAM in MB")
    parser.add_argument("--max-load-pct", type=float, help="override max normalized CPU load %%")
    parser.add_argument("--min-free-mem-pct", type=float, help="override min available RAM %%")
    parser.add_argument(
        "--allow-battery",
        action="store_true",
        default=None,
        help="allow peers running on battery",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="ignore resource guardrails when targeting an explicit --host",
    )
    parser.add_argument(
        "--no-probe",
        action="store_true",
        help="skip the live resource probe when targeting an explicit --host",
    )
    parser.add_argument(
        "--fallback-local",
        action="store_true",
        help="run locally if no eligible remote peer is available",
    )
    parser.add_argument("--sync", help="local directory to copy into an ephemeral remote /tmp sandbox")
    parser.add_argument("--cwd", help="existing working directory on the remote peer")
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="additional exclude pattern for --sync (repeatable)",
    )
    parser.add_argument(
        "--include-git",
        action="store_true",
        help="include .git when using --sync",
    )
    parser.add_argument(
        "--no-default-excludes",
        action="store_true",
        help="do not apply default build/cache excludes to --sync",
    )
    parser.add_argument(
        "--pull",
        action="append",
        default=[],
        help="relative path inside the remote sandbox to copy back after execution (repeatable)",
    )
    parser.add_argument(
        "--out",
        help="local destination directory for --pull artifacts (default: --sync dir or cwd)",
    )
    parser.add_argument(
        "--keep-sandbox",
        action="store_true",
        help="keep the remote /tmp sandbox after execution for debugging",
    )
    parser.add_argument("--nice", type=int, help="remote nice level (default from config or 15)")
    parser.add_argument("--no-nice", action="store_true", help="run without nice/ionice")
    parser.add_argument("--timeout", type=int, help="command timeout in seconds (0 disables)")
    parser.add_argument("--probe-timeout", type=int, default=DEFAULT_PROBE_TIMEOUT_S)
    parser.add_argument("--config", help="path to hosts.json override")
    parser.add_argument("--dry-run", action="store_true", help="print plan without executing")
    parser.add_argument("--quiet", action="store_true", help="suppress status lines on stderr")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="command to execute after --")

    args = parser.parse_args(argv)
    if args.command and args.command[0] == "--":
        args.command = args.command[1:]
    return args


def validate_pull_path(rel_path: str) -> Path:
    p = Path(rel_path)
    if not rel_path or p.is_absolute() or ".." in p.parts:
        raise ValueError(f"Invalid --pull path '{rel_path}': must be a relative path without '..'")
    return p


def build_excludes(args: argparse.Namespace) -> list[str]:
    excludes: list[str] = []
    if not args.no_default_excludes:
        for pattern in DEFAULT_SYNC_EXCLUDES:
            if args.include_git and pattern == ".git":
                continue
            excludes.append(pattern)
    excludes.extend(args.exclude)
    return excludes


def resolve_target(
    args: argparse.Namespace,
    config: LocalConfig,
    peers: list[PeerInfo],
) -> tuple[ProbeResult | None, str]:
    req = Requirements(
        os=args.os,
        arch=args.arch,
        tags=tuple(args.tag),
        min_cores=args.min_cores,
        min_ram_mb=args.min_ram_mb,
        allow_battery=args.allow_battery,
        max_load_pct=args.max_load_pct,
        min_free_mem_pct=args.min_free_mem_pct,
    )

    if args.host:
        peer = find_peer(peers, args.host)
        if peer is None:
            return None, f"peer '{args.host}' not found in tailscale status"
        if args.no_probe:
            result = ProbeResult(
                peer=peer,
                reachable=peer.online,
                os=peer.os,
                has_rsync=True,
                has_ionice=peer.os == "linux",
                has_timeout=peer.os == "linux",
                eligible=peer.online,
                reasons=[] if peer.online else ["offline"],
            )
            return (result, "") if result.eligible else (None, f"{peer.name}: offline")

        probed = probe_peer(peer, config, probe_timeout_s=args.probe_timeout)
        evaluated = evaluate_peer(
            probed,
            config,
            req,
            explicit_host=True,
            ignore_guardrails=args.force,
        )
        if not evaluated.eligible:
            return None, f"{peer.name}: {', '.join(evaluated.reasons)}"
        return evaluated, ""

    results = probe_all(peers, config, req, probe_timeout_s=args.probe_timeout)
    best = pick_best(results)
    if best is None:
        summary = "; ".join(f"{r.peer.name} ({', '.join(r.reasons)})" for r in results)
        return None, summary or "no Tailscale peers found"
    return best, ""


def _stdin_is_devnull() -> bool:
    try:
        stdin_stat = os.fstat(sys.stdin.fileno())
        null_stat = os.stat(os.devnull)
        return (stdin_stat.st_dev, stdin_stat.st_ino) == (null_stat.st_dev, null_stat.st_ino)
    except OSError:
        return False


def _ssh_transport_string(ssh_base: list[str]) -> str:
    return " ".join(shlex.quote(part) for part in ssh_base)


def sync_to_sandbox(
    ssh_base: list[str],
    dest: str,
    local_dir: Path,
    sandbox: str,
    excludes: list[str],
    use_rsync: bool,
) -> None:
    mkdir_proc = subprocess.run(
        [*ssh_base, "-n", dest, "sh", "-c", f"mkdir -p {shlex.quote(sandbox)}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if mkdir_proc.returncode != 0:
        raise RuntimeError(f"Failed to create remote sandbox {sandbox}: {mkdir_proc.stderr.strip()}")

    if use_rsync and shutil.which("rsync"):
        cmd = ["rsync", "-az", "-e", _ssh_transport_string(ssh_base)]
        for pattern in excludes:
            cmd.extend(["--exclude", pattern])
        cmd.extend([f"{local_dir}/", f"{dest}:{sandbox}/"])
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"rsync upload failed: {proc.stderr.strip()}")
        return

    tar_cmd = ["tar", "-czf", "-"]
    for pattern in excludes:
        tar_cmd.extend(["--exclude", pattern])
    tar_cmd.extend(["-C", str(local_dir), "."])

    unpack_cmd = [*ssh_base, dest, "sh", "-c", f"tar -xzf - -C {shlex.quote(sandbox)}"]
    tar_proc = subprocess.Popen(tar_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    ssh_proc = subprocess.Popen(
        unpack_cmd, stdin=tar_proc.stdout, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    assert tar_proc.stdout is not None
    tar_proc.stdout.close()
    _, ssh_err = ssh_proc.communicate()
    _, tar_err = tar_proc.communicate()
    if tar_proc.returncode != 0 or ssh_proc.returncode != 0:
        detail = (ssh_err or tar_err).decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"tar upload failed: {detail}")


def pull_artifacts(
    ssh_base: list[str],
    dest: str,
    sandbox: str,
    pull_paths: list[Path],
    out_dir: Path,
    use_rsync: bool,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for rel in pull_paths:
        target_parent = out_dir / rel.parent
        target_parent.mkdir(parents=True, exist_ok=True)
        rel_posix = rel.as_posix()

        if use_rsync and shutil.which("rsync"):
            cmd = [
                "rsync",
                "-az",
                "-e",
                _ssh_transport_string(ssh_base),
                f"{dest}:{sandbox}/{rel_posix}",
                f"{target_parent}/",
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if proc.returncode != 0:
                print(
                    f"ts-exec: warning: failed to pull '{rel_posix}': {proc.stderr.strip()}",
                    file=sys.stderr,
                )
            continue

        pack_cmd = [
            *ssh_base,
            "-n",
            dest,
            "sh",
            "-c",
            f"tar -czf - -C {shlex.quote(sandbox)} {shlex.quote(rel_posix)}",
        ]
        ssh_proc = subprocess.Popen(pack_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        tar_proc = subprocess.Popen(
            ["tar", "-xzf", "-", "-C", str(out_dir)],
            stdin=ssh_proc.stdout,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert ssh_proc.stdout is not None
        ssh_proc.stdout.close()
        _, tar_err = tar_proc.communicate()
        _, ssh_err = ssh_proc.communicate()
        if ssh_proc.returncode != 0 or tar_proc.returncode != 0:
            detail = (ssh_err or tar_err).decode("utf-8", errors="replace").strip()
            print(f"ts-exec: warning: failed to pull '{rel_posix}': {detail}", file=sys.stderr)


def cleanup_sandbox(ssh_base: list[str], dest: str, sandbox: str) -> None:
    if not sandbox.startswith(REMOTE_SANDBOX_PREFIX):
        return
    subprocess.run(
        [*ssh_base, "-n", dest, "sh", "-c", f"rm -rf {shlex.quote(sandbox)}"],
        capture_output=True,
        timeout=15,
        check=False,
    )


def run_local(command: list[str], cwd: Path | None, timeout_s: int) -> int:
    try:
        proc = subprocess.run(
            command,
            cwd=str(cwd) if cwd else None,
            timeout=timeout_s if timeout_s > 0 else None,
            check=False,
        )
        return proc.returncode
    except subprocess.TimeoutExpired:
        print(f"ts-exec: local command timed out after {timeout_s}s", file=sys.stderr)
        return 124


def execute_remote(
    target: ProbeResult,
    host_cfg: HostConfig,
    config: LocalConfig,
    args: argparse.Namespace,
    pull_paths: list[Path],
) -> int:
    ssh_base = build_ssh_base(
        target.peer, host_cfg, connect_timeout_s=config.defaults.connect_timeout_s
    )
    dest = ssh_destination(target.peer, host_cfg)
    nice_level = None if args.no_nice else (args.nice if args.nice is not None else config.defaults.nice)
    timeout_s = args.timeout if args.timeout is not None else config.defaults.exec_timeout_s
    use_ionice = (not args.no_nice) and target.has_ionice

    sandbox: str | None = None
    remote_cwd = args.cwd
    if args.sync:
        sandbox = f"{REMOTE_SANDBOX_PREFIX}{secrets.token_hex(6)}"
        remote_cwd = sandbox

    remote_cmd = wrap_remote_command(
        args.command,
        cwd=remote_cwd,
        nice_level=nice_level,
        use_ionice=use_ionice,
        timeout_s=timeout_s,
        use_remote_timeout=target.has_timeout,
    )

    if args.dry_run:
        print(f"host: {target.peer.name} ({dest})")
        if sandbox:
            print(f"sync: {Path(args.sync).resolve()} -> {sandbox}")
            print(f"excludes: {build_excludes(args)}")
        if pull_paths:
            out_dir = Path(args.out or args.sync or ".").resolve()
            print(f"pull: {[p.as_posix() for p in pull_paths]} -> {out_dir}")
        print(f"remote_cmd: {remote_cmd}")
        return 0

    if not args.quiet:
        if args.no_probe:
            print(f"ts-exec: running on {target.peer.name} (unprobed)", file=sys.stderr)
        else:
            print(
                f"ts-exec: running on {target.peer.name} ({target.os}/{target.arch}, "
                f"load {target.load_pct:.0f}%, free {target.mem_avail_mb}MB)",
                file=sys.stderr,
            )

    try:
        if sandbox:
            sync_to_sandbox(
                ssh_base,
                dest,
                Path(args.sync).resolve(),
                sandbox,
                build_excludes(args),
                use_rsync=target.has_rsync,
            )

        ssh_cmd = [*ssh_base, dest, "sh", "-c", remote_cmd]
        if _stdin_is_devnull():
            ssh_cmd.insert(len(ssh_base), "-n")

        try:
            proc = subprocess.run(
                ssh_cmd,
                timeout=(timeout_s + 15) if timeout_s > 0 else None,
                check=False,
            )
            exit_code = proc.returncode
        except subprocess.TimeoutExpired:
            print(
                f"ts-exec: remote command on {target.peer.name} timed out after {timeout_s}s",
                file=sys.stderr,
            )
            exit_code = 124

        if sandbox and pull_paths:
            out_dir = Path(args.out or args.sync or ".").resolve()
            pull_artifacts(
                ssh_base,
                dest,
                sandbox,
                pull_paths,
                out_dir,
                use_rsync=target.has_rsync,
            )
        return exit_code
    finally:
        if sandbox and not args.keep_sandbox:
            cleanup_sandbox(ssh_base, dest, sandbox)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.command:
        print("ts-exec: missing command. Pass remote command after --.", file=sys.stderr)
        return 2
    if args.sync and args.cwd:
        print("ts-exec: --sync and --cwd are mutually exclusive.", file=sys.stderr)
        return 2
    if args.pull and not args.sync:
        print("ts-exec: --pull requires --sync.", file=sys.stderr)
        return 2

    if args.sync and not Path(args.sync).is_dir():
        print(f"ts-exec: --sync path is not a directory: {args.sync}", file=sys.stderr)
        return 2

    try:
        pull_paths = [validate_pull_path(p) for p in args.pull]
        config = load_config(args.config)
    except ValueError as exc:
        print(f"ts-exec: {exc}", file=sys.stderr)
        return 2

    try:
        peers = discover_peers()
    except RuntimeError as exc:
        if args.fallback_local and not args.host:
            if not args.quiet:
                print(f"ts-exec: {exc}; falling back to local execution", file=sys.stderr)
            timeout_s = args.timeout if args.timeout is not None else config.defaults.exec_timeout_s
            return run_local(
                args.command,
                Path(args.sync).resolve() if args.sync else None,
                timeout_s,
            )
        print(f"ts-exec: {exc}", file=sys.stderr)
        return 1

    target, reason = resolve_target(args, config, peers)
    if target is None:
        if args.fallback_local:
            if not args.quiet:
                print(
                    f"ts-exec: no eligible remote peer ({reason}); running locally",
                    file=sys.stderr,
                )
            timeout_s = args.timeout if args.timeout is not None else config.defaults.exec_timeout_s
            return run_local(
                args.command,
                Path(args.sync).resolve() if args.sync else None,
                timeout_s,
            )
        print(f"ts-exec: no eligible peer: {reason}", file=sys.stderr)
        return 2

    host_cfg = host_config_for(target.peer, config)
    try:
        return execute_remote(target, host_cfg, config, args, pull_paths)
    except RuntimeError as exc:
        print(f"ts-exec: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys

from ts_lib import (
    DEFAULT_PROBE_TIMEOUT_S,
    ProbeResult,
    Requirements,
    discover_peers,
    load_config,
    pick_best,
    probe_all,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Discover Tailscale peers, probe live resources, and rank offload candidates."
    )
    parser.add_argument("--json", action="store_true", help="output machine-readable JSON")
    parser.add_argument(
        "--pick",
        action="store_true",
        help="print the single best eligible peer (exit 2 if none qualify)",
    )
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
        help="allow peers currently running on battery",
    )
    parser.add_argument(
        "--include-offline",
        action="store_true",
        help="include offline peers in table output",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_PROBE_TIMEOUT_S,
        help=f"per-peer probe timeout in seconds (default: {DEFAULT_PROBE_TIMEOUT_S})",
    )
    parser.add_argument("--config", help="path to hosts.json override")
    return parser.parse_args(argv)


def _format_power(result: ProbeResult) -> str:
    if not result.reachable:
        return "-"
    if result.on_battery is None:
        return "AC"
    pct = f" {result.battery_pct}%" if result.battery_pct is not None else ""
    return f"BATT{pct}" if result.on_battery else f"AC{pct}"


def format_table(results: list[ProbeResult], include_offline: bool = False) -> str:
    rows = [r for r in results if include_offline or r.peer.online]
    if not rows:
        return "No online Tailscale peers found."

    headers = ("HOST", "OS/ARCH", "NET", "CORES", "LOAD", "FREE RAM", "POWER", "STATUS")
    data: list[tuple[str, ...]] = [headers]
    for r in rows:
        os_arch = f"{r.os or '?'}/{r.arch or '?'}" if r.reachable else (r.os or "?")
        net = "direct" if r.peer.direct else (f"relay:{r.peer.relay}" if r.peer.relay else "-")
        cores = str(r.cores) if r.reachable else "-"
        load = f"{r.load1:.2f} ({r.load_pct:.0f}%)" if r.reachable else "-"
        ram = (
            f"{r.mem_avail_mb}/{r.mem_total_mb}MB ({r.mem_free_pct:.0f}%)"
            if r.reachable and r.mem_total_mb > 0
            else "-"
        )
        power = _format_power(r)
        status = f"ready (score {r.score:.1f})" if r.eligible else f"skip: {', '.join(r.reasons)}"
        data.append((r.peer.name, os_arch, net, cores, load, ram, power, status))

    widths = [max(len(row[i]) for row in data) for i in range(len(headers))]
    lines = ["  ".join(val.ljust(widths[i]) for i, val in enumerate(data[0]))]
    lines.append("  ".join("-" * w for w in widths))
    for row in data[1:]:
        lines.append("  ".join(val.ljust(widths[i]) for i, val in enumerate(row)))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        config = load_config(args.config)
        peers = discover_peers()
    except (RuntimeError, ValueError) as exc:
        print(f"ts-probe: {exc}", file=sys.stderr)
        return 1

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
    results = probe_all(peers, config, req, probe_timeout_s=args.timeout)

    if args.pick:
        best = pick_best(results)
        if best is None:
            summary = "; ".join(f"{r.peer.name} ({', '.join(r.reasons)})" for r in results)
            print(f"ts-probe: no eligible peer ({summary or 'no peers'})", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(best.to_dict(), indent=2))
        else:
            print(best.peer.name)
        return 0

    if args.json:
        print(json.dumps([r.to_dict() for r in results], indent=2))
    else:
        print(format_table(results, include_offline=args.include_offline))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

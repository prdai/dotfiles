from __future__ import annotations

import concurrent.futures
import json
import os
import shlex
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

DEFAULT_CONNECT_TIMEOUT_S = 3
DEFAULT_PROBE_TIMEOUT_S = 6
DEFAULT_EXEC_TIMEOUT_S = 600
DEFAULT_MAX_LOAD_PCT = 60.0
DEFAULT_MIN_FREE_MEM_PCT = 20.0
DEFAULT_MIN_FREE_MEM_MB = 1024
DEFAULT_NICE_LEVEL = 15
CONTROL_PERSIST_S = 120
MAX_PROBE_WORKERS = 8

DEFAULT_SYNC_EXCLUDES = (
    ".git",
    "node_modules",
    ".venv",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    "dist",
    "build",
    "target",
)

REMOTE_PROBE_SCRIPT = r"""
os=$(uname -s | tr '[:upper:]' '[:lower:]')
arch=$(uname -m)
if [ "$os" = "darwin" ]; then
  cores=$(sysctl -n hw.ncpu 2>/dev/null || echo 1)
  load1=$(sysctl -n vm.loadavg 2>/dev/null | awk '{print $2}')
  mem_total=$(sysctl -n hw.memsize 2>/dev/null | awk '{printf "%d", $1/1048576}')
  psize=$(pagesize 2>/dev/null || echo 16384)
  mem_avail=$(vm_stat 2>/dev/null | awk -v ps="$psize" '
    /Pages free:|Pages inactive:|Pages speculative:|Pages purgeable:/ {
      gsub(/\./, "", $NF); sum += $NF
    }
    END { printf "%d", (sum * ps) / 1048576 }
  ')
  batt_line=$(pmset -g batt 2>/dev/null || true)
  case "$batt_line" in
    *"Battery Power"*) on_batt=1 ;;
    *"AC Power"*) on_batt=0 ;;
    *) on_batt=-1 ;;
  esac
  batt_pct=$(printf '%s\n' "$batt_line" | awk -F'[;%]' '/[0-9]+%/ { gsub(/[^0-9]/, "", $1); print $1; exit }')
else
  cores=$(nproc 2>/dev/null || getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1)
  load1=$(awk '{print $1}' /proc/loadavg 2>/dev/null || echo 0)
  mem_total=$(awk '/^MemTotal:/ {printf "%d", $2/1024}' /proc/meminfo 2>/dev/null || echo 0)
  mem_avail=$(awk '/^MemAvailable:/ {printf "%d", $2/1024}' /proc/meminfo 2>/dev/null || echo 0)
  on_batt=-1
  batt_pct=""
  for p in /sys/class/power_supply/*; do
    [ -r "$p/type" ] || continue
    t=$(cat "$p/type" 2>/dev/null || true)
    if [ "$t" = "Battery" ]; then
      if [ -r "$p/scope" ] && [ "$(cat "$p/scope" 2>/dev/null || true)" = "Device" ]; then
        continue
      fi
      [ -r "$p/capacity" ] && [ -z "$batt_pct" ] && batt_pct=$(cat "$p/capacity" 2>/dev/null || true)
      st=$(cat "$p/status" 2>/dev/null || true)
      if [ "$st" = "Discharging" ]; then
        on_batt=1
      elif [ -n "$st" ] && [ "$on_batt" != "1" ]; then
        on_batt=0
      fi
    fi
  done
fi
has_rsync=0; command -v rsync >/dev/null 2>&1 && has_rsync=1
has_ionice=0; command -v ionice >/dev/null 2>&1 && has_ionice=1
has_timeout=0; command -v timeout >/dev/null 2>&1 && has_timeout=1
printf 'os=%s\narch=%s\ncores=%s\nload1=%s\nmem_total_mb=%s\nmem_avail_mb=%s\non_battery=%s\nbattery_pct=%s\nhas_rsync=%s\nhas_ionice=%s\nhas_timeout=%s\n' \
  "$os" "$arch" "$cores" "$load1" "$mem_total" "$mem_avail" "$on_batt" "$batt_pct" "$has_rsync" "$has_ionice" "$has_timeout"
""".strip()


@dataclass(frozen=True)
class PeerInfo:
    name: str
    dns_name: str
    tailscale_ip: str
    os: str
    online: bool
    direct: bool
    relay: str
    tailscale_ssh: bool
    tags: tuple[str, ...] = ()

    @property
    def target_address(self) -> str:
        return self.dns_name or self.tailscale_ip


@dataclass(frozen=True)
class HostConfig:
    address: str | None = None
    user: str | None = None
    port: int | None = None
    identity_file: str | None = None
    ssh_options: tuple[str, ...] = ()
    allow_auto_offload: bool = True
    allow_battery: bool | None = None
    max_load_pct: float | None = None
    min_free_mem_pct: float | None = None
    min_free_mem_mb: int | None = None
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class Thresholds:
    max_load_pct: float = DEFAULT_MAX_LOAD_PCT
    min_free_mem_pct: float = DEFAULT_MIN_FREE_MEM_PCT
    min_free_mem_mb: int = DEFAULT_MIN_FREE_MEM_MB
    allow_battery: bool = False
    connect_timeout_s: int = DEFAULT_CONNECT_TIMEOUT_S
    exec_timeout_s: int = DEFAULT_EXEC_TIMEOUT_S
    nice: int = DEFAULT_NICE_LEVEL


@dataclass(frozen=True)
class Requirements:
    os: str | None = None
    arch: str | None = None
    tags: tuple[str, ...] = ()
    min_cores: int = 1
    min_ram_mb: int = 0
    allow_battery: bool | None = None
    max_load_pct: float | None = None
    min_free_mem_pct: float | None = None


@dataclass(frozen=True)
class LocalConfig:
    defaults: Thresholds = field(default_factory=Thresholds)
    hosts: dict[str, HostConfig] = field(default_factory=dict)


@dataclass
class ProbeResult:
    peer: PeerInfo
    reachable: bool
    error: str | None = None
    os: str = ""
    arch: str = ""
    cores: int = 0
    load1: float = 0.0
    mem_total_mb: int = 0
    mem_avail_mb: int = 0
    on_battery: bool | None = None
    battery_pct: int | None = None
    has_rsync: bool = False
    has_ionice: bool = False
    has_timeout: bool = False
    tags: tuple[str, ...] = ()
    eligible: bool = False
    reasons: list[str] = field(default_factory=list)
    score: float = 0.0

    @property
    def load_pct(self) -> float:
        if self.cores <= 0:
            return 100.0
        return (self.load1 / self.cores) * 100.0

    @property
    def mem_free_pct(self) -> float:
        if self.mem_total_mb <= 0:
            return 0.0
        return (self.mem_avail_mb / self.mem_total_mb) * 100.0

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["load_pct"] = round(self.load_pct, 1) if self.reachable else None
        data["mem_free_pct"] = round(self.mem_free_pct, 1) if self.reachable else None
        data["score"] = round(self.score, 2)
        return data


def normalize_os(value: str) -> str:
    lowered = value.strip().lower()
    if lowered in ("macos", "osx", "darwin"):
        return "darwin"
    return lowered


def normalize_arch(value: str) -> str:
    lowered = value.strip().lower()
    if lowered in ("aarch64", "arm64"):
        return "arm64"
    if lowered in ("amd64", "x86_64"):
        return "x86_64"
    return lowered


def config_path(override: str | None = None) -> Path:
    if override:
        return Path(override).expanduser()
    env_path = os.environ.get("TAILSCALE_REMOTE_CONFIG")
    if env_path:
        return Path(env_path).expanduser()
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".config"
    return base / "tailscale-remote" / "hosts.json"


def load_config(override: str | None = None) -> LocalConfig:
    path = config_path(override)
    if not path.is_file():
        return LocalConfig()

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Failed to read config at {path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ValueError(f"Config at {path} must be a JSON object")

    defaults_raw = raw.get("defaults") or {}
    defaults = Thresholds(
        max_load_pct=float(defaults_raw.get("max_load_pct", DEFAULT_MAX_LOAD_PCT)),
        min_free_mem_pct=float(defaults_raw.get("min_free_mem_pct", DEFAULT_MIN_FREE_MEM_PCT)),
        min_free_mem_mb=int(defaults_raw.get("min_free_mem_mb", DEFAULT_MIN_FREE_MEM_MB)),
        allow_battery=bool(defaults_raw.get("allow_battery", False)),
        connect_timeout_s=int(defaults_raw.get("connect_timeout_s", DEFAULT_CONNECT_TIMEOUT_S)),
        exec_timeout_s=int(defaults_raw.get("exec_timeout_s", DEFAULT_EXEC_TIMEOUT_S)),
        nice=int(defaults_raw.get("nice", DEFAULT_NICE_LEVEL)),
    )

    hosts: dict[str, HostConfig] = {}
    for host_key, entry in (raw.get("hosts") or {}).items():
        if not isinstance(entry, dict):
            continue
        hosts[host_key.strip().lower()] = HostConfig(
            address=entry.get("address"),
            user=entry.get("user"),
            port=int(entry["port"]) if entry.get("port") is not None else None,
            identity_file=entry.get("identity_file"),
            ssh_options=tuple(str(o) for o in (entry.get("ssh_options") or ())),
            allow_auto_offload=bool(entry.get("allow_auto_offload", True)),
            allow_battery=entry.get("allow_battery"),
            max_load_pct=(
                float(entry["max_load_pct"]) if entry.get("max_load_pct") is not None else None
            ),
            min_free_mem_pct=(
                float(entry["min_free_mem_pct"])
                if entry.get("min_free_mem_pct") is not None
                else None
            ),
            min_free_mem_mb=(
                int(entry["min_free_mem_mb"]) if entry.get("min_free_mem_mb") is not None else None
            ),
            tags=tuple(str(t).lower() for t in (entry.get("tags") or ())),
        )

    return LocalConfig(defaults=defaults, hosts=hosts)


def host_config_for(peer: PeerInfo, config: LocalConfig) -> HostConfig:
    dns_short = peer.dns_name.split(".")[0].lower() if peer.dns_name else ""
    for candidate in (dns_short, peer.name.lower(), peer.dns_name.lower(), peer.tailscale_ip):
        if candidate and candidate in config.hosts:
            return config.hosts[candidate]
    return HostConfig()


def parse_tailscale_status(payload: dict[str, Any]) -> list[PeerInfo]:
    peers_raw = payload.get("Peer") or {}
    peers: list[PeerInfo] = []
    for entry in peers_raw.values():
        if not isinstance(entry, dict):
            continue
        dns_name = str(entry.get("DNSName") or "").rstrip(".")
        short_name = dns_name.split(".")[0] if dns_name else str(entry.get("HostName") or "")
        ips = entry.get("TailscaleIPs") or []
        ipv4 = next((str(ip) for ip in ips if ":" not in str(ip)), str(ips[0]) if ips else "")
        tags = tuple(str(t).removeprefix("tag:").lower() for t in (entry.get("Tags") or ()))
        peers.append(
            PeerInfo(
                name=short_name,
                dns_name=dns_name,
                tailscale_ip=ipv4,
                os=normalize_os(str(entry.get("OS") or "")),
                online=bool(entry.get("Online", False)),
                direct=bool(entry.get("CurAddr")),
                relay=str(entry.get("Relay") or ""),
                tailscale_ssh=bool(entry.get("sshHostKeys")),
                tags=tags,
            )
        )
    peers.sort(key=lambda p: p.name.lower())
    return peers


def discover_peers() -> list[PeerInfo]:
    try:
        proc = subprocess.run(
            ["tailscale", "status", "--json"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(
            "tailscale binary not found in PATH. Install Tailscale or check PATH."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("tailscale status timed out after 10s.") from exc

    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(f"tailscale status failed ({proc.returncode}): {detail}")

    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON from tailscale status: {exc}") from exc

    return parse_tailscale_status(payload)


def find_peer(peers: list[PeerInfo], selector: str) -> PeerInfo | None:
    needle = selector.strip().lower().rstrip(".")
    for peer in peers:
        candidates = (
            peer.name.lower(),
            peer.dns_name.lower(),
            peer.dns_name.split(".")[0].lower() if peer.dns_name else "",
            peer.tailscale_ip.lower(),
        )
        if needle in candidates:
            return peer
    return None


def control_dir() -> Path:
    # Keep socket paths under /tmp to stay below OpenSSH's ~104-byte UNIX_PATH_MAX on macOS.
    path = Path("/tmp") / f"tsr-{os.getuid()}"
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def build_ssh_base(
    peer: PeerInfo,
    host_cfg: HostConfig,
    connect_timeout_s: int = DEFAULT_CONNECT_TIMEOUT_S,
    use_control_master: bool = True,
) -> list[str]:
    cmd = [
        "ssh",
        "-o",
        "BatchMode=yes",
        "-o",
        f"ConnectTimeout={connect_timeout_s}",
        "-o",
        "StrictHostKeyChecking=accept-new",
        "-o",
        "ServerAliveInterval=15",
        "-o",
        "ServerAliveCountMax=3",
    ]
    if use_control_master:
        sock = str(control_dir() / "%C")
        cmd.extend(
            [
                "-o",
                "ControlMaster=auto",
                "-o",
                f"ControlPath={sock}",
                "-o",
                f"ControlPersist={CONTROL_PERSIST_S}s",
            ]
        )
    if host_cfg.port is not None:
        cmd.extend(["-p", str(host_cfg.port)])
    if host_cfg.identity_file:
        cmd.extend(["-i", str(Path(host_cfg.identity_file).expanduser())])
    for opt in host_cfg.ssh_options:
        cmd.extend(["-o", opt])
    return cmd


def ssh_destination(peer: PeerInfo, host_cfg: HostConfig) -> str:
    address = host_cfg.address or peer.target_address
    if host_cfg.user:
        return f"{host_cfg.user}@{address}"
    return address


def parse_probe_output(output: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in output.splitlines():
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        values[key.strip()] = val.strip()
    return values


def _to_int(value: str | None, default: int = 0) -> int:
    try:
        return int(float(value or ""))
    except ValueError:
        return default


def _to_float(value: str | None, default: float = 0.0) -> float:
    try:
        return float(value or "")
    except ValueError:
        return default


def build_probe_result(
    peer: PeerInfo,
    host_cfg: HostConfig,
    raw_output: str | None,
    error: str | None,
) -> ProbeResult:
    merged_tags = tuple(sorted(set(peer.tags) | set(host_cfg.tags)))
    if not peer.online:
        return ProbeResult(peer=peer, reachable=False, error="offline", os=peer.os, tags=merged_tags)
    if error is not None or raw_output is None:
        return ProbeResult(
            peer=peer,
            reachable=False,
            error=error or "unreachable",
            os=peer.os,
            tags=merged_tags,
        )

    kv = parse_probe_output(raw_output)
    on_batt_raw = kv.get("on_battery", "-1")
    on_battery: bool | None = None
    if on_batt_raw == "1":
        on_battery = True
    elif on_batt_raw == "0":
        on_battery = False

    batt_pct_raw = kv.get("battery_pct", "")
    battery_pct = _to_int(batt_pct_raw, -1) if batt_pct_raw else None
    if battery_pct is not None and battery_pct < 0:
        battery_pct = None

    return ProbeResult(
        peer=peer,
        reachable=True,
        os=normalize_os(kv.get("os") or peer.os),
        arch=normalize_arch(kv.get("arch") or ""),
        cores=max(1, _to_int(kv.get("cores"), 1)),
        load1=_to_float(kv.get("load1"), 0.0),
        mem_total_mb=_to_int(kv.get("mem_total_mb"), 0),
        mem_avail_mb=_to_int(kv.get("mem_avail_mb"), 0),
        on_battery=on_battery,
        battery_pct=battery_pct,
        has_rsync=kv.get("has_rsync") == "1",
        has_ionice=kv.get("has_ionice") == "1",
        has_timeout=kv.get("has_timeout") == "1",
        tags=merged_tags,
    )


def probe_peer(
    peer: PeerInfo,
    config: LocalConfig,
    probe_timeout_s: int = DEFAULT_PROBE_TIMEOUT_S,
) -> ProbeResult:
    host_cfg = host_config_for(peer, config)
    if not peer.online:
        return build_probe_result(peer, host_cfg, None, "offline")

    cmd = build_ssh_base(peer, host_cfg, connect_timeout_s=config.defaults.connect_timeout_s)
    cmd.extend(["-n", ssh_destination(peer, host_cfg), "sh", "-c", REMOTE_PROBE_SCRIPT])

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=probe_timeout_s,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return build_probe_result(peer, host_cfg, None, f"timeout after {probe_timeout_s}s")
    except OSError as exc:
        return build_probe_result(peer, host_cfg, None, str(exc))

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout).strip().splitlines()
        summary = err[-1] if err else f"exit {proc.returncode}"
        return build_probe_result(peer, host_cfg, None, summary)

    return build_probe_result(peer, host_cfg, proc.stdout, None)


def _effective_guardrails(
    host_cfg: HostConfig,
    defaults: Thresholds,
    req: Requirements,
) -> tuple[float, float, int, bool]:
    max_load = (
        req.max_load_pct
        if req.max_load_pct is not None
        else (host_cfg.max_load_pct if host_cfg.max_load_pct is not None else defaults.max_load_pct)
    )
    min_mem_pct = (
        req.min_free_mem_pct
        if req.min_free_mem_pct is not None
        else (
            host_cfg.min_free_mem_pct
            if host_cfg.min_free_mem_pct is not None
            else defaults.min_free_mem_pct
        )
    )
    min_mem_mb = (
        host_cfg.min_free_mem_mb
        if host_cfg.min_free_mem_mb is not None
        else defaults.min_free_mem_mb
    )
    allow_battery = (
        req.allow_battery
        if req.allow_battery is not None
        else (
            host_cfg.allow_battery
            if host_cfg.allow_battery is not None
            else defaults.allow_battery
        )
    )
    return max_load, min_mem_pct, min_mem_mb, allow_battery


def evaluate_peer(
    probe: ProbeResult,
    config: LocalConfig,
    req: Requirements,
    explicit_host: bool = False,
    ignore_guardrails: bool = False,
) -> ProbeResult:
    if not probe.peer.online:
        probe.reasons = ["offline"]
        probe.eligible = False
        probe.score = 0.0
        return probe

    if not probe.reachable:
        err = probe.error or "unreachable"
        probe.reasons = [err if err.startswith("ssh:") else f"ssh: {err}"]
        probe.eligible = False
        probe.score = 0.0
        return probe

    host_cfg = host_config_for(probe.peer, config)
    max_load, min_mem_pct, default_min_mem_mb, allow_battery = _effective_guardrails(
        host_cfg, config.defaults, req
    )
    reasons: list[str] = []

    if not explicit_host and not host_cfg.allow_auto_offload:
        reasons.append("auto_offload_disabled")
    if req.os and probe.os != normalize_os(req.os):
        reasons.append(f"os={probe.os} (want {normalize_os(req.os)})")
    if req.arch and probe.arch != normalize_arch(req.arch):
        reasons.append(f"arch={probe.arch} (want {normalize_arch(req.arch)})")
    if req.tags:
        missing = [t for t in req.tags if t.lower() not in probe.tags]
        if missing:
            reasons.append(f"missing_tags={','.join(missing)}")
    if probe.cores < req.min_cores:
        reasons.append(f"cores={probe.cores} < {req.min_cores}")

    min_ram = req.min_ram_mb if ignore_guardrails else max(req.min_ram_mb, default_min_mem_mb)
    if probe.mem_total_mb > 0 and probe.mem_avail_mb < min_ram:
        reasons.append(f"free_ram={probe.mem_avail_mb}MB < {min_ram}MB")

    if not ignore_guardrails:
        if probe.load_pct > max_load:
            reasons.append(f"load={probe.load_pct:.0f}% > {max_load:.0f}%")
        if probe.mem_total_mb > 0 and probe.mem_free_pct < min_mem_pct:
            reasons.append(f"free_ram={probe.mem_free_pct:.0f}% < {min_mem_pct:.0f}%")
        if probe.on_battery is True and not allow_battery:
            pct = f" ({probe.battery_pct}%)" if probe.battery_pct is not None else ""
            reasons.append(f"on_battery{pct}")

    probe.reasons = reasons
    probe.eligible = len(reasons) == 0
    probe.score = score_peer(probe)
    return probe


def score_peer(probe: ProbeResult) -> float:
    free_ratio = max(0.0, 1.0 - min(probe.load_pct, 100.0) / 100.0)
    free_cores = probe.cores * free_ratio
    mem_gb = min(probe.mem_avail_mb / 1024.0, 64.0)
    score = free_cores * 10.0 + mem_gb * 1.5
    if probe.peer.direct:
        score += 5.0
    if probe.on_battery is True:
        score -= 10.0
    elif probe.on_battery is False:
        score += 2.0
    return score


def probe_all(
    peers: list[PeerInfo],
    config: LocalConfig,
    req: Requirements,
    probe_timeout_s: int = DEFAULT_PROBE_TIMEOUT_S,
) -> list[ProbeResult]:
    if not peers:
        return []

    workers = min(MAX_PROBE_WORKERS, len(peers))
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(probe_peer, peer, config, probe_timeout_s) for peer in peers]
        results = [
            evaluate_peer(fut.result(), config, req, explicit_host=False) for fut in futures
        ]

    results.sort(key=lambda r: (not r.eligible, -r.score, r.peer.name.lower()))
    return results


def pick_best(results: list[ProbeResult]) -> ProbeResult | None:
    eligible = [r for r in results if r.eligible]
    if not eligible:
        return None
    eligible.sort(key=lambda r: (-r.score, r.peer.name.lower()))
    return eligible[0]


def wrap_remote_command(
    command: list[str],
    cwd: str | None = None,
    nice_level: int | None = DEFAULT_NICE_LEVEL,
    use_ionice: bool = False,
    timeout_s: int = DEFAULT_EXEC_TIMEOUT_S,
    use_remote_timeout: bool = False,
) -> str:
    quoted = " ".join(shlex.quote(arg) for arg in command)
    prefix: list[str] = []
    if use_remote_timeout and timeout_s > 0:
        prefix.extend(["timeout", "-k", "10", str(timeout_s)])
    if nice_level is not None and nice_level > 0:
        prefix.extend(["nice", "-n", str(nice_level)])
    if use_ionice:
        prefix.extend(["ionice", "-c", "3"])

    full = f"{' '.join(prefix)} {quoted}".strip() if prefix else quoted
    if cwd:
        return f"cd {shlex.quote(cwd)} && exec {full}"
    return f"exec {full}"

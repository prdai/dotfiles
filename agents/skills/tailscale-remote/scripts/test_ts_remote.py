from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import ts_exec
import ts_lib
import ts_probe


def _peer(
    name: str = "box",
    *,
    dns: str | None = None,
    ip: str = "100.64.0.10",
    os_name: str = "linux",
    online: bool = True,
    direct: bool = True,
    relay: str = "",
    tailscale_ssh: bool = True,
    tags: tuple[str, ...] = (),
) -> ts_lib.PeerInfo:
    return ts_lib.PeerInfo(
        name=name,
        dns_name=dns if dns is not None else f"{name}.example.ts.net",
        tailscale_ip=ip,
        os=os_name,
        online=online,
        direct=direct,
        relay=relay,
        tailscale_ssh=tailscale_ssh,
        tags=tags,
    )


def _probe(
    peer: ts_lib.PeerInfo | None = None,
    *,
    reachable: bool = True,
    error: str | None = None,
    os_name: str = "linux",
    arch: str = "x86_64",
    cores: int = 8,
    load1: float = 1.0,
    mem_total_mb: int = 16384,
    mem_avail_mb: int = 8192,
    on_battery: bool | None = None,
    battery_pct: int | None = None,
    tags: tuple[str, ...] = (),
) -> ts_lib.ProbeResult:
    p = peer or _peer(os_name=os_name)
    return ts_lib.ProbeResult(
        peer=p,
        reachable=reachable,
        error=error,
        os=os_name,
        arch=arch,
        cores=cores,
        load1=load1,
        mem_total_mb=mem_total_mb,
        mem_avail_mb=mem_avail_mb,
        on_battery=on_battery,
        battery_pct=battery_pct,
        has_rsync=True,
        has_ionice=os_name == "linux",
        has_timeout=os_name == "linux",
        tags=tags,
    )


class TailscaleParsingTests(unittest.TestCase):
    def test_parse_tailscale_status_extracts_peers(self) -> None:
        payload = {
            "Peer": {
                "k2": {
                    "HostName": "MacBook",
                    "DNSName": "macbook.tail123.ts.net.",
                    "OS": "macOS",
                    "Online": True,
                    "CurAddr": "192.168.1.5:41641",
                    "Relay": "sin",
                    "TailscaleIPs": ["100.64.0.2", "fd7a::2"],
                    "Tags": ["tag:Builder"],
                },
                "k1": {
                    "HostName": "build-linux",
                    "DNSName": "build-linux.tail123.ts.net.",
                    "OS": "linux",
                    "Online": False,
                    "CurAddr": "",
                    "Relay": "bom",
                    "TailscaleIPs": ["100.64.0.1"],
                    "sshHostKeys": ["ssh-ed25519 AAAA"],
                },
            }
        }
        peers = ts_lib.parse_tailscale_status(payload)
        self.assertEqual([p.name for p in peers], ["build-linux", "macbook"])

        linux_peer, mac_peer = peers
        self.assertFalse(linux_peer.online)
        self.assertFalse(linux_peer.direct)
        self.assertTrue(linux_peer.tailscale_ssh)
        self.assertEqual(linux_peer.dns_name, "build-linux.tail123.ts.net")

        self.assertTrue(mac_peer.online)
        self.assertTrue(mac_peer.direct)
        self.assertEqual(mac_peer.os, "darwin")
        self.assertEqual(mac_peer.tags, ("builder",))
        self.assertFalse(mac_peer.tailscale_ssh)

    def test_find_peer_matches_name_dns_and_ip(self) -> None:
        peers = [_peer("alpha", ip="100.64.0.10"), _peer("beta", ip="100.64.0.20")]
        self.assertEqual(ts_lib.find_peer(peers, "ALPHA"), peers[0])
        self.assertEqual(ts_lib.find_peer(peers, "beta.example.ts.net."), peers[1])
        self.assertEqual(ts_lib.find_peer(peers, "100.64.0.20"), peers[1])
        self.assertIsNone(ts_lib.find_peer(peers, "gamma"))

    def test_build_probe_result_parses_metrics_and_battery(self) -> None:
        raw = "\n".join(
            [
                "os=Darwin",
                "arch=arm64",
                "cores=10",
                "load1=2.50",
                "mem_total_mb=32768",
                "mem_avail_mb=16384",
                "on_battery=1",
                "battery_pct=64",
                "has_rsync=1",
                "has_ionice=0",
                "has_timeout=0",
            ]
        )
        res = ts_lib.build_probe_result(_peer("mbp", os_name="darwin"), ts_lib.HostConfig(), raw, None)
        self.assertTrue(res.reachable)
        self.assertEqual(res.os, "darwin")
        self.assertEqual(res.arch, "arm64")
        self.assertEqual(res.cores, 10)
        self.assertAlmostEqual(res.load_pct, 25.0)
        self.assertAlmostEqual(res.mem_free_pct, 50.0)
        self.assertTrue(res.on_battery)
        self.assertEqual(res.battery_pct, 64)
        self.assertTrue(res.has_rsync)
        self.assertFalse(res.has_ionice)


class EligibilityAndScoringTests(unittest.TestCase):
    def test_evaluate_peer_guardrails(self) -> None:
        cases = [
            ("idle desktop is eligible", _probe(), ts_lib.LocalConfig(), ts_lib.Requirements(), False, False, True, ""),
            ("offline peer skipped", _probe(_peer(online=False), reachable=False), ts_lib.LocalConfig(), ts_lib.Requirements(), False, False, False, "offline"),
            ("unreachable ssh skipped", _probe(reachable=False, error="ssh: connect refused"), ts_lib.LocalConfig(), ts_lib.Requirements(), False, False, False, "ssh: connect refused"),
            ("high cpu load skipped", _probe(cores=4, load1=3.2), ts_lib.LocalConfig(), ts_lib.Requirements(), False, False, False, "load=80%"),
            ("low free ram pct skipped", _probe(mem_total_mb=16384, mem_avail_mb=2048), ts_lib.LocalConfig(), ts_lib.Requirements(), False, False, False, "free_ram=12%"),
            ("low free ram mb skipped", _probe(mem_total_mb=2048, mem_avail_mb=800), ts_lib.LocalConfig(), ts_lib.Requirements(), False, False, False, "800MB < 1024MB"),
            ("laptop on battery skipped by default", _probe(on_battery=True, battery_pct=55), ts_lib.LocalConfig(), ts_lib.Requirements(), False, False, False, "on_battery (55%)"),
            ("laptop on battery allowed with flag", _probe(on_battery=True, battery_pct=55), ts_lib.LocalConfig(), ts_lib.Requirements(allow_battery=True), False, False, True, ""),
            ("force ignores resource guardrails", _probe(cores=4, load1=3.6, on_battery=True), ts_lib.LocalConfig(), ts_lib.Requirements(), True, True, True, ""),
            ("os mismatch rejected", _probe(os_name="linux"), ts_lib.LocalConfig(), ts_lib.Requirements(os="macos"), False, False, False, "os=linux"),
            ("arch mismatch rejected", _probe(arch="x86_64"), ts_lib.LocalConfig(), ts_lib.Requirements(arch="aarch64"), False, False, False, "arch=x86_64"),
            ("missing tag rejected", _probe(tags=("cpu",)), ts_lib.LocalConfig(), ts_lib.Requirements(tags=("gpu",)), False, False, False, "missing_tags=gpu"),
            ("auto offload disabled skipped in auto mode", _probe(_peer("locked")), ts_lib.LocalConfig(hosts={"locked": ts_lib.HostConfig(allow_auto_offload=False)}), ts_lib.Requirements(), False, False, False, "auto_offload_disabled"),
            ("auto offload disabled allowed for explicit host", _probe(_peer("locked")), ts_lib.LocalConfig(hosts={"locked": ts_lib.HostConfig(allow_auto_offload=False)}), ts_lib.Requirements(), True, False, True, ""),
        ]

        for label, probe, cfg, req, explicit, force, want_eligible, want_reason in cases:
            with self.subTest(label):
                evaluated = ts_lib.evaluate_peer(
                    probe, cfg, req, explicit_host=explicit, ignore_guardrails=force
                )
                self.assertEqual(evaluated.eligible, want_eligible)
                if want_reason:
                    self.assertTrue(
                        any(want_reason in r for r in evaluated.reasons),
                        f"expected '{want_reason}' in {evaluated.reasons}",
                    )

    def test_pick_best_prefers_more_headroom_and_direct_ac(self) -> None:
        busy = ts_lib.evaluate_peer(
            _probe(_peer("busy", direct=False), cores=8, load1=4.0, mem_avail_mb=4096),
            ts_lib.LocalConfig(),
            ts_lib.Requirements(),
        )
        idle = ts_lib.evaluate_peer(
            _probe(_peer("idle", direct=True), cores=8, load1=0.5, mem_avail_mb=12000, on_battery=False),
            ts_lib.LocalConfig(),
            ts_lib.Requirements(),
        )
        best = ts_lib.pick_best([busy, idle])
        self.assertIsNotNone(best)
        assert best is not None
        self.assertEqual(best.peer.name, "idle")


class CommandAndConfigTests(unittest.TestCase):
    def test_wrap_remote_command_quotes_and_applies_guardrails(self) -> None:
        wrapped = ts_lib.wrap_remote_command(
            ["pytest", "-k", "a b; rm -rf /"],
            cwd="/tmp/ts-remote-abc",
            nice_level=15,
            use_ionice=True,
            timeout_s=120,
            use_remote_timeout=True,
        )
        self.assertEqual(
            wrapped,
            "cd /tmp/ts-remote-abc && exec timeout -k 10 120 nice -n 15 ionice -c 3 pytest -k 'a b; rm -rf /'",
        )

    def test_build_ssh_base_applies_host_overrides(self) -> None:
        peer = _peer("mac", dns="mac.tail.ts.net")
        cfg = ts_lib.HostConfig(
            user="alice",
            port=2222,
            identity_file="~/.ssh/custom_key",
            ssh_options=("ForwardAgent=no",),
        )
        cmd = ts_lib.build_ssh_base(peer, cfg, connect_timeout_s=5, use_control_master=False)
        self.assertIn("BatchMode=yes", cmd)
        self.assertIn("ConnectTimeout=5", cmd)
        self.assertIn("-p", cmd)
        self.assertIn("2222", cmd)
        self.assertIn("ForwardAgent=no", cmd)
        self.assertEqual(ts_lib.ssh_destination(peer, cfg), "alice@mac.tail.ts.net")

    def test_load_config_reads_overrides_and_rejects_bad_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_file = Path(tmp) / "hosts.json"
            cfg_file.write_text(
                json.dumps(
                    {
                        "defaults": {"max_load_pct": 50, "nice": 10},
                        "hosts": {"Mac": {"user": "dev", "tags": ["GPU"]}},
                    }
                ),
                encoding="utf-8",
            )
            cfg = ts_lib.load_config(str(cfg_file))
            self.assertEqual(cfg.defaults.max_load_pct, 50.0)
            self.assertEqual(cfg.defaults.nice, 10)
            self.assertEqual(cfg.hosts["mac"].user, "dev")
            self.assertEqual(cfg.hosts["mac"].tags, ("gpu",))

            bad_file = Path(tmp) / "bad.json"
            bad_file.write_text("{not valid", encoding="utf-8")
            with self.assertRaises(ValueError):
                ts_lib.load_config(str(bad_file))

    def test_validate_pull_path_blocks_traversal(self) -> None:
        self.assertEqual(ts_exec.validate_pull_path("dist/app.bin"), Path("dist/app.bin"))
        for bad in ("", "/etc/passwd", "../secret", "a/../../b"):
            with self.subTest(bad):
                with self.assertRaises(ValueError):
                    ts_exec.validate_pull_path(bad)


class ExecFallbackAndProbeCliTests(unittest.TestCase):
    def test_exec_fallback_local_runs_when_no_peers_eligible(self) -> None:
        with mock.patch.object(ts_exec, "discover_peers", return_value=[_peer("offline", online=False)]):
            rc = ts_exec.main(["--fallback-local", "--quiet", "--", "python3", "-c", "import sys; sys.exit(0)"])
        self.assertEqual(rc, 0)

    def test_exec_without_fallback_returns_2_when_no_peers_eligible(self) -> None:
        with mock.patch.object(ts_exec, "discover_peers", return_value=[_peer("offline", online=False)]):
            rc = ts_exec.main(["--quiet", "--", "echo", "hi"])
        self.assertEqual(rc, 2)

    def test_remote_probe_script_runs_on_local_host(self) -> None:
        proc = subprocess.run(
            ["sh", "-c", ts_lib.REMOTE_PROBE_SCRIPT],
            capture_output=True,
            text=True,
            check=True,
        )
        kv = ts_lib.parse_probe_output(proc.stdout)
        self.assertIn(kv["os"], ("linux", "darwin"))
        self.assertGreaterEqual(int(kv["cores"]), 1)
        self.assertGreater(int(kv["mem_total_mb"]), 0)

    def test_probe_table_formats_cleanly(self) -> None:
        res = ts_lib.evaluate_peer(_probe(_peer("worker")), ts_lib.LocalConfig(), ts_lib.Requirements())
        table = ts_probe.format_table([res])
        self.assertIn("worker", table)
        self.assertIn("ready", table)


if __name__ == "__main__":
    unittest.main()

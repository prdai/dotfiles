#!/usr/bin/python3
"""Keep NVIDIA GPU fans running at a configured floor with a thermal ramp via NVML."""

from __future__ import annotations

import argparse
import ctypes
import signal
import sys
import threading

NVML_LIB = "libnvidia-ml.so.1"
NVML_SUCCESS = 0
NVML_TEMPERATURE_GPU = 0
NVML_FAN_POLICY_MANUAL = 1

POLL_INTERVAL_SECONDS = 3.0
RECONNECT_DELAY_SECONDS = 5.0
HYSTERESIS_C = 3

FAN_CURVE: tuple[tuple[int, int], ...] = (
    (65, 50),
    (72, 65),
    (78, 80),
    (84, 95),
    (88, 100),
)


class NvmlError(RuntimeError):
    def __init__(self, func_name: str, code: int, detail: str) -> None:
        super().__init__(f"{func_name} failed ({code}): {detail}")
        self.func_name = func_name
        self.code = code


class NvmlClient:
    def __init__(self) -> None:
        lib = ctypes.CDLL(NVML_LIB)
        self._lib = lib
        self._initialized = False

        lib.nvmlErrorString.argtypes = [ctypes.c_int]
        lib.nvmlErrorString.restype = ctypes.c_char_p

        lib.nvmlInit_v2.argtypes = []
        lib.nvmlInit_v2.restype = ctypes.c_int

        lib.nvmlShutdown.argtypes = []
        lib.nvmlShutdown.restype = ctypes.c_int

        lib.nvmlDeviceGetCount_v2.argtypes = [ctypes.POINTER(ctypes.c_uint)]
        lib.nvmlDeviceGetCount_v2.restype = ctypes.c_int

        lib.nvmlDeviceGetHandleByIndex_v2.argtypes = [
            ctypes.c_uint,
            ctypes.POINTER(ctypes.c_void_p),
        ]
        lib.nvmlDeviceGetHandleByIndex_v2.restype = ctypes.c_int

        lib.nvmlDeviceGetNumFans.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_uint),
        ]
        lib.nvmlDeviceGetNumFans.restype = ctypes.c_int

        lib.nvmlDeviceGetMinMaxFanSpeed.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_uint),
            ctypes.POINTER(ctypes.c_uint),
        ]
        lib.nvmlDeviceGetMinMaxFanSpeed.restype = ctypes.c_int

        lib.nvmlDeviceGetTemperature.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint,
            ctypes.POINTER(ctypes.c_uint),
        ]
        lib.nvmlDeviceGetTemperature.restype = ctypes.c_int

        lib.nvmlDeviceGetFanSpeed_v2.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint,
            ctypes.POINTER(ctypes.c_uint),
        ]
        lib.nvmlDeviceGetFanSpeed_v2.restype = ctypes.c_int

        lib.nvmlDeviceGetFanControlPolicy_v2.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint,
            ctypes.POINTER(ctypes.c_uint),
        ]
        lib.nvmlDeviceGetFanControlPolicy_v2.restype = ctypes.c_int

        lib.nvmlDeviceGetTargetFanSpeed.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint,
            ctypes.POINTER(ctypes.c_uint),
        ]
        lib.nvmlDeviceGetTargetFanSpeed.restype = ctypes.c_int

        lib.nvmlDeviceSetFanSpeed_v2.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint,
            ctypes.c_uint,
        ]
        lib.nvmlDeviceSetFanSpeed_v2.restype = ctypes.c_int

        lib.nvmlDeviceSetDefaultFanSpeed_v2.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint,
        ]
        lib.nvmlDeviceSetDefaultFanSpeed_v2.restype = ctypes.c_int

    def _check(self, func_name: str, code: int) -> None:
        if code == NVML_SUCCESS:
            return
        raw = self._lib.nvmlErrorString(code)
        detail = raw.decode("utf-8", errors="replace") if raw else "unknown error"
        raise NvmlError(func_name, code, detail)

    def init(self) -> None:
        if self._initialized:
            return
        self._check("nvmlInit_v2", self._lib.nvmlInit_v2())
        self._initialized = True

    def shutdown(self) -> None:
        if not self._initialized:
            return
        self._initialized = False
        self._lib.nvmlShutdown()

    def device_handles(self) -> list[ctypes.c_void_p]:
        count = ctypes.c_uint()
        self._check("nvmlDeviceGetCount_v2", self._lib.nvmlDeviceGetCount_v2(ctypes.byref(count)))
        handles: list[ctypes.c_void_p] = []
        for idx in range(count.value):
            dev = ctypes.c_void_p()
            self._check(
                "nvmlDeviceGetHandleByIndex_v2",
                self._lib.nvmlDeviceGetHandleByIndex_v2(idx, ctypes.byref(dev)),
            )
            handles.append(dev)
        return handles

    def fan_count(self, device: ctypes.c_void_p) -> int:
        count = ctypes.c_uint()
        self._check("nvmlDeviceGetNumFans", self._lib.nvmlDeviceGetNumFans(device, ctypes.byref(count)))
        return count.value

    def min_max_fan_speed(self, device: ctypes.c_void_p) -> tuple[int, int]:
        low = ctypes.c_uint()
        high = ctypes.c_uint()
        self._check(
            "nvmlDeviceGetMinMaxFanSpeed",
            self._lib.nvmlDeviceGetMinMaxFanSpeed(device, ctypes.byref(low), ctypes.byref(high)),
        )
        return low.value, high.value

    def temperature(self, device: ctypes.c_void_p) -> int:
        temp = ctypes.c_uint()
        self._check(
            "nvmlDeviceGetTemperature",
            self._lib.nvmlDeviceGetTemperature(device, NVML_TEMPERATURE_GPU, ctypes.byref(temp)),
        )
        return temp.value

    def fan_speed(self, device: ctypes.c_void_p, fan: int) -> int:
        speed = ctypes.c_uint()
        self._check(
            "nvmlDeviceGetFanSpeed_v2",
            self._lib.nvmlDeviceGetFanSpeed_v2(device, fan, ctypes.byref(speed)),
        )
        return speed.value

    def fan_policy(self, device: ctypes.c_void_p, fan: int) -> int:
        policy = ctypes.c_uint()
        self._check(
            "nvmlDeviceGetFanControlPolicy_v2",
            self._lib.nvmlDeviceGetFanControlPolicy_v2(device, fan, ctypes.byref(policy)),
        )
        return policy.value

    def target_fan_speed(self, device: ctypes.c_void_p, fan: int) -> int:
        target = ctypes.c_uint()
        self._check(
            "nvmlDeviceGetTargetFanSpeed",
            self._lib.nvmlDeviceGetTargetFanSpeed(device, fan, ctypes.byref(target)),
        )
        return target.value

    def set_fan_speed(self, device: ctypes.c_void_p, fan: int, speed: int) -> None:
        self._check(
            "nvmlDeviceSetFanSpeed_v2",
            self._lib.nvmlDeviceSetFanSpeed_v2(device, fan, speed),
        )

    def restore_default_fan_speed(self, device: ctypes.c_void_p, fan: int) -> None:
        self._check(
            "nvmlDeviceSetDefaultFanSpeed_v2",
            self._lib.nvmlDeviceSetDefaultFanSpeed_v2(device, fan),
        )


def clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def interpolate_curve(temp_c: int, curve: tuple[tuple[int, int], ...] = FAN_CURVE) -> int:
    if temp_c <= curve[0][0]:
        return curve[0][1]
    if temp_c >= curve[-1][0]:
        return curve[-1][1]

    for (t0, s0), (t1, s1) in zip(curve, curve[1:]):
        if temp_c <= t1:
            ratio = (temp_c - t0) / (t1 - t0)
            return round(s0 + ratio * (s1 - s0))

    return curve[-1][1]


def apply_hysteresis(
    temp_c: int,
    effective_temp: int | None,
    hysteresis_c: int = HYSTERESIS_C,
) -> int:
    if effective_temp is None or temp_c > effective_temp:
        return temp_c
    if effective_temp - temp_c >= hysteresis_c:
        return temp_c
    return effective_temp


def restore_all(client: NvmlClient) -> None:
    for gpu_idx, dev in enumerate(client.device_handles()):
        for fan in range(client.fan_count(dev)):
            client.restore_default_fan_speed(dev, fan)
        print(f"gpu={gpu_idx} restored automatic fan control")


def print_status(client: NvmlClient) -> None:
    for gpu_idx, dev in enumerate(client.device_handles()):
        temp = client.temperature(dev)
        low, high = client.min_max_fan_speed(dev)
        for fan in range(client.fan_count(dev)):
            speed = client.fan_speed(dev, fan)
            target = client.target_fan_speed(dev, fan)
            policy = "manual" if client.fan_policy(dev, fan) == NVML_FAN_POLICY_MANUAL else "auto"
            print(
                f"gpu={gpu_idx} fan={fan} temp={temp}C speed={speed}% "
                f"target={target}% policy={policy} range={low}-{high}%"
            )


def apply_once(client: NvmlClient, effective_temps: dict[int, int]) -> None:
    for gpu_idx, dev in enumerate(client.device_handles()):
        temp = client.temperature(dev)
        effective = apply_hysteresis(temp, effective_temps.get(gpu_idx))
        effective_temps[gpu_idx] = effective

        low, high = client.min_max_fan_speed(dev)
        desired = clamp(interpolate_curve(effective), low, high)

        for fan in range(client.fan_count(dev)):
            # Checking policy + target on every tick automatically recovers from suspend/resume resets.
            policy = client.fan_policy(dev, fan)
            target = client.target_fan_speed(dev, fan)
            if policy == NVML_FAN_POLICY_MANUAL and target == desired:
                continue
            client.set_fan_speed(dev, fan, desired)
            print(f"gpu={gpu_idx} fan={fan} temp={temp}C effective={effective}C set={desired}%")


def run_daemon() -> int:
    stop_event = threading.Event()

    def handle_signal(_signum: int, _frame: object) -> None:
        stop_event.set()

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    client = NvmlClient()
    effective_temps: dict[int, int] = {}

    try:
        while not stop_event.is_set():
            try:
                client.init()
                apply_once(client, effective_temps)
                stop_event.wait(POLL_INTERVAL_SECONDS)
            except NvmlError as exc:
                print(f"NVML error: {exc}", file=sys.stderr)
                client.shutdown()
                effective_temps.clear()
                stop_event.wait(RECONNECT_DELAY_SECONDS)
    finally:
        try:
            client.init()
            restore_all(client)
        except NvmlError as exc:
            print(f"Failed to restore automatic fan control on exit: {exc}", file=sys.stderr)
        finally:
            client.shutdown()

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="NVIDIA NVML GPU fan curve controller")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--status", action="store_true", help="Print current GPU temperature and fan state")
    group.add_argument("--restore", action="store_true", help="Restore automatic fan control and exit")
    args = parser.parse_args()

    if not args.status and not args.restore:
        return run_daemon()

    client = NvmlClient()
    try:
        client.init()
        if args.status:
            print_status(client)
        else:
            restore_all(client)
    finally:
        client.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

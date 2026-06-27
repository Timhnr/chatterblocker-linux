from __future__ import annotations

import argparse
from pathlib import Path

from .config import AppConfig


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="chatterblocker-linux",
        description="Filter fast duplicate key presses from a physical Linux keyboard.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="list keyboard-like input devices and exit",
    )
    parser.add_argument(
        "--list-all",
        action="store_true",
        help="list all evdev input devices and exit",
    )
    parser.add_argument(
        "--device",
        help="input device path (/dev/input/eventX) or fnmatch pattern for the device name",
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="load JSON configuration written by the GUI",
    )
    parser.add_argument(
        "--threshold-ms",
        type=float,
        default=None,
        help="minimum allowed time between two press events for the same key (default: 40)",
    )
    parser.add_argument(
        "--ignore-key",
        action="append",
        default=[],
        metavar="CODE",
        help="numeric evdev key code that should never be filtered; alias for --key-threshold CODE=0",
    )
    parser.add_argument(
        "--key-threshold",
        action="append",
        default=[],
        metavar="CODE=MS",
        help="per-key threshold override; use 0 to disable chatterblocking for one key",
    )
    parser.add_argument(
        "--no-grab",
        action="store_true",
        help="do not exclusively grab the physical keyboard; useful only for debugging",
    )
    parser.add_argument(
        "--retry-seconds",
        type=float,
        default=0.0,
        help="retry device lookup every N seconds, useful for systemd boot ordering",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="print startup and blocked-key diagnostics",
    )
    parser.add_argument(
        "--test-chatter",
        action="store_true",
        help="observe the selected device and report fast duplicate key presses without filtering",
    )
    parser.add_argument(
        "--test-duration",
        type=float,
        default=15.0,
        help="seconds to run --test-chatter; use 0 to run until Ctrl+C (default: 15)",
    )
    parser.add_argument(
        "--test-grab",
        action="store_true",
        help="exclusively grab the device during --test-chatter so test input is not typed into other apps",
    )
    parser.add_argument(
        "--test-echo",
        action="store_true",
        help="keep terminal echo enabled during --test-chatter",
    )
    args = parser.parse_args()

    if args.list:
        from .evdev_backend import list_keyboards, stable_device_path

        for device in list_keyboards():
            print(f"{stable_device_path(device)}\t{device.name}")
        return 0

    if args.list_all:
        from .evdev_backend import list_input_devices

        for device in list_input_devices():
            print(f"{device.path}\t{device.name}")
        return 0

    if not args.device:
        config = AppConfig.load(args.config) if args.config else AppConfig()
        device_selector = config.device
    else:
        config = AppConfig.load(args.config) if args.config else AppConfig()
        device_selector = args.device

    if not device_selector:
        parser.error("--device is required unless --list or --config with a device is used")

    from .evdev_backend import resolve_keyboard, run_chatter_test, run_filter, wait_for_device

    threshold_ms = args.threshold_ms if args.threshold_ms is not None else config.threshold_ms
    key_thresholds_ms = dict(config.per_key_threshold_ms)
    for code in args.ignore_key:
        key_thresholds_ms[int(code, 0)] = 0.0
    for value in args.key_threshold:
        key_code, threshold = _parse_key_threshold(value)
        key_thresholds_ms[key_code] = threshold
    grab = config.grab and not args.no_grab
    verbose = config.verbose or args.verbose
    device = (
        wait_for_device(device_selector, args.retry_seconds)
        if args.retry_seconds > 0
        else resolve_keyboard(device_selector)
    )
    if args.test_chatter:
        return run_chatter_test(
            device=device,
            threshold_ms=threshold_ms,
            duration_seconds=args.test_duration,
            verbose=verbose,
            grab=args.test_grab,
            suppress_echo=not args.test_echo,
        )

    run_filter(
        device=device,
        threshold_ms=threshold_ms,
        key_thresholds_ms=key_thresholds_ms,
        grab=grab,
        verbose=verbose,
    )
    return 0


def _parse_key_threshold(value: str) -> tuple[int, float]:
    try:
        key_code, threshold = value.split("=", 1)
        parsed_key_code = int(key_code.strip(), 0)
        parsed_threshold = float(threshold.strip())
    except ValueError as exc:
        raise SystemExit(f"Invalid --key-threshold {value!r}; expected CODE=MS") from exc
    if parsed_threshold < 0:
        raise SystemExit(f"Invalid --key-threshold {value!r}; MS must be 0 or greater")
    return parsed_key_code, parsed_threshold


if __name__ == "__main__":
    raise SystemExit(main())

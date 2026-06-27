from __future__ import annotations

import fnmatch
import signal
import time
from pathlib import Path

from .chatter_test import ChatterTester, suppress_terminal_echo
from .filter import ChatterFilter

try:
    from evdev import InputDevice, UInput, categorize, ecodes, list_devices
except ImportError as exc:  # pragma: no cover - exercised only without dependency
    raise SystemExit(
        "python-evdev is required. Install it with your package manager "
        "(CachyOS/Arch: sudo pacman -S python-evdev) or via pip."
    ) from exc


KEY_EVENT_TYPE = ecodes.EV_KEY


def list_input_devices() -> list[InputDevice]:
    devices: list[InputDevice] = []
    for path in list_devices():
        try:
            devices.append(InputDevice(path))
        except OSError:
            continue
    return devices


def list_stable_input_paths() -> list[tuple[str, str]]:
    choices: list[tuple[str, str]] = []
    for link in _stable_input_links():
        if "event" not in link.name:
            continue
        label = _label_from_stable_link(link)
        choices.append((str(link), label))
    return sorted(dict.fromkeys(choices))


def list_keyboards() -> list[InputDevice]:
    return [device for device in list_input_devices() if _looks_like_keyboard(device)]


def stable_device_path(device: InputDevice) -> str:
    links = _device_symlinks(device)
    by_id_links = [link for link in links if "/by-id/" in str(link)]
    preferred = by_id_links or links
    if not preferred:
        return device.path

    keyboard_links = [link for link in preferred if "event-kbd" in link.name]
    non_mouse_links = [
        link
        for link in preferred
        if "mouse" not in link.name and "event-mouse" not in link.name
    ]
    candidates = keyboard_links or non_mouse_links or preferred
    return str(sorted(candidates, key=lambda link: str(link))[0])


def resolve_keyboard(selector: str) -> InputDevice:
    selector_path = Path(selector)
    if selector_path.exists() and selector_path.is_char_device():
        return InputDevice(selector)

    devices = list_keyboards()
    matches = [
        device
        for device in devices
        if device.path == selector or fnmatch.fnmatchcase(device.name, selector)
    ]

    if not matches:
        available = "\n".join(f"  {device.path}  {device.name}" for device in devices)
        raise SystemExit(
            f"No keyboard matched {selector!r}.\n"
            f"Available keyboard-like devices:\n{available or '  none'}"
        )

    if len(matches) > 1:
        options = "\n".join(f"  {device.path}  {device.name}" for device in matches)
        raise SystemExit(
            f"Selector {selector!r} matched multiple devices. Use an exact /dev/input/eventX path:\n"
            f"{options}"
        )

    return matches[0]


def run_filter(
    device: InputDevice,
    threshold_ms: float,
    key_thresholds_ms: dict[int, float] | None = None,
    grab: bool = True,
    verbose: bool = False,
) -> None:
    chatter_filter = ChatterFilter.from_key_thresholds(threshold_ms, key_thresholds_ms)
    stop = False

    def request_stop(signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True
        if verbose:
            print(f"Received signal {signum}; stopping after current event.")

    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGTERM, request_stop)

    if grab:
        device.grab()

    try:
        with UInput.from_device(device, name=f"chatterblocker: {device.name}") as output:
            if verbose:
                print(f"Filtering {device.path} ({device.name}) with {threshold_ms:g} ms threshold.")

            for event in device.read_loop():
                if stop:
                    break

                if event.type == KEY_EVENT_TYPE:
                    key_event = categorize(event)
                    if not chatter_filter.should_forward_key(
                        key_event.scancode, key_event.keystate, event.timestamp()
                    ):
                        if verbose:
                            print(
                                "Blocked chatter "
                                f"code={key_event.scancode} value={key_event.keystate}"
                            )
                        continue

                output.write_event(event)
    finally:
        if grab:
            try:
                device.ungrab()
            except OSError:
                pass
        device.close()


def run_chatter_test(
    device: InputDevice,
    threshold_ms: float,
    duration_seconds: float,
    verbose: bool = False,
    grab: bool = False,
    suppress_echo: bool = True,
) -> int:
    tester = ChatterTester(threshold_ms=threshold_ms)
    deadline = time.monotonic() + duration_seconds if duration_seconds > 0 else None

    print(
        f"Testing {device.path} ({device.name}) for chatter. "
        f"Threshold: {threshold_ms:g} ms. Press suspect keys now."
    )
    if duration_seconds > 0:
        print(f"Test duration: {duration_seconds:g} seconds.")
    else:
        print("Test duration: until Ctrl+C.")
    if grab:
        print("Device is grabbed for the test; input should not appear in other apps.")
        device.grab()

    try:
        with suppress_terminal_echo(suppress_echo):
            while True:
                if deadline is not None and time.monotonic() >= deadline:
                    break

                timeout = 0.25
                if deadline is not None:
                    timeout = max(0.0, min(timeout, deadline - time.monotonic()))
                if timeout == 0:
                    break

                events = device.read_one()
                if events is None:
                    time.sleep(timeout)
                    continue

                event = events
                if event.type != KEY_EVENT_TYPE:
                    continue

                key_event = categorize(event)
                hit = tester.record_key(key_event.scancode, key_event.keystate, event.timestamp())
                if hit:
                    print(
                        "CHATTER "
                        f"key_code={hit.key_code} elapsed_ms={hit.elapsed_ms:.1f} "
                        f"timestamp={hit.timestamp:.6f}"
                    )
                elif verbose and key_event.keystate == 1:
                    print(f"press key_code={key_event.scancode}")
    except KeyboardInterrupt:
        pass
    finally:
        if grab:
            try:
                device.ungrab()
            except OSError:
                pass
        device.close()

    print(f"Total key presses observed: {tester.result.total_presses}")
    if not tester.result.hits:
        print("No chatter detected.")
        return 0

    print("Chatter summary:")
    for key_code, count in sorted(tester.result.counts_by_key().items()):
        print(f"  key_code={key_code}: {count}")
    return 2


def wait_for_device(selector: str, retry_seconds: float) -> InputDevice:
    while True:
        try:
            return resolve_keyboard(selector)
        except SystemExit as exc:
            if retry_seconds <= 0:
                raise exc
            print(f"{exc}\nRetrying in {retry_seconds:g} seconds...")
            time.sleep(retry_seconds)


def _looks_like_keyboard(device: InputDevice) -> bool:
    if any("event-kbd" in link.name for link in _device_symlinks(device)):
        return True

    capabilities = device.capabilities(absinfo=False)
    keys = capabilities.get(ecodes.EV_KEY, [])
    key_set = set(keys)
    return ecodes.KEY_A in key_set and ecodes.KEY_SPACE in key_set


def _device_symlinks(device: InputDevice) -> list[Path]:
    device_path = Path(device.path)
    links: list[Path] = []
    for directory in (Path("/dev/input/by-id"), Path("/dev/input/by-path")):
        if not directory.exists():
            continue
        for link in directory.iterdir():
            if not link.is_symlink():
                continue
            try:
                if link.resolve() == device_path:
                    links.append(link)
            except OSError:
                continue
    return links


def _stable_input_links() -> list[Path]:
    links: list[Path] = []
    for directory in (Path("/dev/input/by-id"), Path("/dev/input/by-path")):
        if not directory.exists():
            continue
        for link in directory.iterdir():
            if link.is_symlink() and "event" in link.name:
                links.append(link)
    return links


def _label_from_stable_link(link: Path) -> str:
    name = link.name
    for prefix in ("usb-", "pci-", "platform-"):
        if name.startswith(prefix):
            name = name.removeprefix(prefix)
            break
    for suffix in ("-event-kbd", "-event-mouse", "-event"):
        if name.endswith(suffix):
            name = name[: -len(suffix)]
            break
    return name.replace("_", " ")

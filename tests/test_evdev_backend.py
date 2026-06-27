from pathlib import Path

from chatterblocker_linux.evdev_backend import _label_from_stable_link, list_stable_input_paths, stable_device_path


class FakeDevice:
    path = "/dev/input/event25"
    name = "RDR ZUOYA GMK87"


def test_stable_device_path_prefers_event_keyboard_by_id(monkeypatch) -> None:
    links = [
        Path("/dev/input/by-path/pci-test-event-kbd"),
        Path("/dev/input/by-id/usb-RDR_ZUOYA_GMK87-event-kbd"),
        Path("/dev/input/by-id/usb-RDR_ZUOYA_GMK87-event-if02"),
    ]
    monkeypatch.setattr("chatterblocker_linux.evdev_backend._device_symlinks", lambda _device: links)

    assert stable_device_path(FakeDevice()) == "/dev/input/by-id/usb-RDR_ZUOYA_GMK87-event-kbd"


def test_stable_device_path_falls_back_to_device_path(monkeypatch) -> None:
    monkeypatch.setattr("chatterblocker_linux.evdev_backend._device_symlinks", lambda _device: [])

    assert stable_device_path(FakeDevice()) == "/dev/input/event25"


def test_list_stable_input_paths_uses_event_symlinks_without_opening_devices(monkeypatch) -> None:
    links = [
        Path("/dev/input/by-id/usb-RDR_ZUOYA_GMK87-event-kbd"),
        Path("/dev/input/by-id/usb-RDR_ZUOYA_GMK87-if01-hidraw"),
        Path("/dev/input/by-id/usb-RDR_ZUOYA_GMK87-event-mouse"),
    ]
    monkeypatch.setattr("chatterblocker_linux.evdev_backend._stable_input_links", lambda: links)

    assert list_stable_input_paths() == [
        ("/dev/input/by-id/usb-RDR_ZUOYA_GMK87-event-kbd", "RDR ZUOYA GMK87"),
        ("/dev/input/by-id/usb-RDR_ZUOYA_GMK87-event-mouse", "RDR ZUOYA GMK87"),
    ]


def test_label_from_stable_link_cleans_common_prefixes_and_suffixes() -> None:
    assert _label_from_stable_link(Path("/dev/input/by-id/usb-RDR_ZUOYA_GMK87-event-kbd")) == "RDR ZUOYA GMK87"

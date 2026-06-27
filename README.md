# chatterblocker-linux

Linux keyboard chatter blocker for faulty mechanical keyboards.

This project is a Linux variant inspired by
[FreneticLLC/KeyboardChatterBlocker](https://github.com/FreneticLLC/KeyboardChatterBlocker).
If you are using Windows, use the original Windows project instead. This
repository focuses on Linux support and does not reuse the original codebase.

`chatterblocker-linux` reads one physical keyboard through `evdev`, grabs it so
applications no longer see the raw broken events, and writes a filtered virtual
keyboard through `uinput`. Fast duplicate key presses for the same key are
dropped.

The project is built for CachyOS/Arch first, but the runtime approach is plain
Linux: `evdev`, `uinput`, Python, Tkinter, and systemd.

## Features

- Graphical configuration UI with English and German language selection
- Global debounce threshold
- Per-key threshold overrides
- `0 ms` per-key override to disable filtering for one key
- Import and export JSON profiles
- Chatter test mode that reports suspicious duplicate key presses
- Background systemd service with autostart
- Desktop application menu entry
- Arch/CachyOS local package via `makepkg`

## Install on CachyOS/Arch

From this checkout:

```sh
cd /path/to/chatterblocker-linux
sudo pacman -S --needed base-devel python-build python-installer python-setuptools python-wheel python-pytest python-evdev tk polkit
cd packaging/arch-local
makepkg -si
```

After installation, start **ChatterBlocker Linux** from the application menu or
run:

```sh
chatterblocker-linux-gui
```

Do not use `python -m pip install --user ...` on current Arch/CachyOS systems.
Python is externally managed there and `pip --user` is intentionally blocked.

`yay -S chatterblocker-linux` will only work after the package has been
published to the AUR. Until then, `makepkg -si` is the local package install
path.

## Development

```sh
cd /path/to/chatterblocker-linux
python -m venv .venv
.venv/bin/python -m pip install -e '.[test]'
.venv/bin/python -m pytest
```

If you install the Arch build dependencies, the system test runner also works:

```sh
pytest
```

## Configure

Open the GUI:

```sh
chatterblocker-linux-gui
```

Recommended setup:

1. Select the stable `/dev/input/by-id/...event-kbd` path for the broken keyboard.
2. Set a global threshold, commonly `40 ms`.
3. Add per-key overrides for known bad keys, for example `30 = 80 ms`.
4. Save the configuration.
5. Click **Install & autostart**.
6. Check **Status**.

The GUI writes:

- `/etc/chatterblocker-linux.json`
- `/etc/systemd/system/chatterblocker-linux.service`

Then it runs:

```sh
systemctl daemon-reload
systemctl enable --now chatterblocker-linux.service
```

## Find the Keyboard

List detected keyboard-like devices:

```sh
chatterblocker-linux --list
```

List every evdev input device:

```sh
sudo chatterblocker-linux --list-all
```

Prefer stable `/dev/input/by-id/...` paths in saved configuration because
`/dev/input/eventX` numbers can change after reconnects or reboot.

Example:

```sh
sudo chatterblocker-linux \
  --device /dev/input/by-id/usb-RDR_ZUOYA_GMK87-event-kbd \
  --threshold-ms 40 \
  --verbose
```

## Test for Chatter

The tester observes raw input without filtering. Use `--test-grab` to keep test
input from being typed into the terminal:

```sh
sudo chatterblocker-linux \
  --device /dev/input/by-id/usb-RDR_ZUOYA_GMK87-event-kbd \
  --threshold-ms 80 \
  --test-chatter \
  --test-grab \
  --test-duration 30
```

Example output:

```text
CHATTER key_code=30 elapsed_ms=8.0 timestamp=...
Chatter summary:
  key_code=30: 1
```

`key_code=30` is usually `KEY_A`.

Use `--test-echo` only if you explicitly want terminal echo during the test.

## Manual Service Setup

The GUI is the intended setup path. The manual equivalent is:

```sh
sudo cp examples/chatterblocker.json /etc/chatterblocker-linux.json
sudoedit /etc/chatterblocker-linux.json
sudo cp systemd/chatterblocker-linux.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now chatterblocker-linux.service
```

Check service state:

```sh
systemctl status chatterblocker-linux.service
journalctl -u chatterblocker-linux.service -e
```

## Configuration Format

Example:

```json
{
  "device": "/dev/input/by-id/usb-RDR_ZUOYA_GMK87-event-kbd",
  "grab": true,
  "language": "en",
  "per_key_threshold_ms": {
    "30": 80
  },
  "threshold_ms": 40.0,
  "verbose": false
}
```

Fields:

- `device`: physical keyboard input path
- `threshold_ms`: global debounce threshold
- `per_key_threshold_ms`: per-key overrides by evdev key code
- `grab`: exclusively grab the physical keyboard
- `language`: `en` or `de`
- `verbose`: print blocked events to logs/stdout

## Troubleshooting

If the keyboard is not in the GUI list, paste the stable path manually. For
example:

```text
/dev/input/by-id/usb-RDR_ZUOYA_GMK87-event-kbd
```

If the wrong device was selected, the keyboard may stop typing while the service
is active. Stop the service:

```sh
sudo systemctl stop chatterblocker-linux.service
```

If chatter still gets through, raise the threshold globally or add a per-key
override for the affected key.

If real fast double taps are swallowed, lower the threshold or set that key to
`0 ms`.

## Packaging

Build and install a local Arch package:

```sh
cd packaging/arch-local
makepkg -si
```

Validate the desktop launcher:

```sh
desktop-file-validate packaging/linux/chatterblocker-linux.desktop
```

## License

MIT. See [LICENSE](LICENSE).

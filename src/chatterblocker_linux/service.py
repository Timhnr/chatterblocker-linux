from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .config import AppConfig, SYSTEM_CONFIG_PATH


SERVICE_NAME = "chatterblocker-linux.service"
SYSTEM_SERVICE_PATH = Path("/etc/systemd/system") / SERVICE_NAME


def detected_command() -> list[str]:
    command = shutil.which("chatterblocker-linux")
    if command:
        return [command]
    return [sys.executable, "-m", "chatterblocker_linux.cli"]


def service_unit(command: list[str]) -> str:
    command = [os.path.abspath(command[0]), *command[1:]]
    exec_start = " ".join(_systemd_quote(part) for part in command)
    package_parent = Path(__file__).resolve().parent.parent
    return f"""[Unit]
Description=Linux keyboard chatter blocker
After=multi-user.target

[Service]
Type=simple
Environment=PYTHONPATH={_systemd_quote(str(package_parent))}
ExecStart={exec_start} --config {SYSTEM_CONFIG_PATH} --retry-seconds 2
Restart=on-failure
RestartSec=2

[Install]
WantedBy=multi-user.target
"""


def install_or_update_service(config: AppConfig, command: list[str] | None = None) -> None:
    command = command or detected_command()
    with tempfile.TemporaryDirectory(prefix="chatterblocker-linux-") as tmpdir:
        tmp = Path(tmpdir)
        config_path = tmp / "config.json"
        service_path = tmp / SERVICE_NAME
        config.save(config_path)
        service_path.write_text(service_unit(command), encoding="utf-8")

        _run_pkexec(["install", "-Dm644", str(config_path), str(SYSTEM_CONFIG_PATH)])
        _run_pkexec(["install", "-Dm644", str(service_path), str(SYSTEM_SERVICE_PATH)])
        _run_pkexec(["systemctl", "daemon-reload"])
        _run_pkexec(["systemctl", "enable", "--now", SERVICE_NAME])


def start_service() -> None:
    _run_pkexec(["systemctl", "start", SERVICE_NAME])


def stop_service() -> None:
    _run_pkexec(["systemctl", "stop", SERVICE_NAME])


def restart_service() -> None:
    _run_pkexec(["systemctl", "restart", SERVICE_NAME])


def service_status() -> str:
    result = subprocess.run(
        ["systemctl", "status", "--no-pager", SERVICE_NAME],
        check=False,
        text=True,
        capture_output=True,
    )
    return result.stdout or result.stderr


def _run_pkexec(command: list[str]) -> None:
    runner = ["pkexec", *command] if os.geteuid() != 0 else command
    subprocess.run(runner, check=True)


def _systemd_quote(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'

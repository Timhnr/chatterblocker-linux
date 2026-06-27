from chatterblocker_linux.config import SYSTEM_CONFIG_PATH
from chatterblocker_linux.service import service_unit


def test_service_unit_uses_json_config_and_no_legacy_env_file() -> None:
    unit = service_unit(["/usr/bin/chatterblocker-linux"])

    assert f"--config {SYSTEM_CONFIG_PATH}" in unit
    assert "EnvironmentFile=" not in unit
    assert "CHATTERBLOCKER_" not in unit


def test_service_unit_sets_pythonpath() -> None:
    unit = service_unit(["/usr/bin/chatterblocker-linux"])

    assert "Environment=PYTHONPATH=" in unit


def test_service_unit_quotes_execstart_command_parts() -> None:
    unit = service_unit(["/opt/Chatter Blocker/bin/chatterblocker-linux", "--flag"])

    assert 'ExecStart="/opt/Chatter Blocker/bin/chatterblocker-linux" "--flag"' in unit
    assert f"--config {SYSTEM_CONFIG_PATH}" in unit

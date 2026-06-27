from pathlib import Path

from chatterblocker_linux.config import AppConfig


def test_config_roundtrip_preserves_per_key_thresholds(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    AppConfig(
        device="/dev/input/event1",
        threshold_ms=40,
        per_key_threshold_ms={30: 0, 31: 80},
        language="de",
    ).save(path)

    config = AppConfig.load(path)

    assert config.per_key_threshold_ms == {30: 0, 31: 80}
    assert config.language == "de"


def test_old_ignored_key_codes_import_as_zero_thresholds(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text('{"ignored_key_codes": [30, 31]}', encoding="utf-8")

    config = AppConfig.load(path)

    assert config.per_key_threshold_ms == {30: 0, 31: 0}


def test_per_key_threshold_wins_over_old_ignored_key_code(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text(
        '{"ignored_key_codes": [30], "per_key_threshold_ms": {"30": 80}}',
        encoding="utf-8",
    )

    config = AppConfig.load(path)

    assert config.per_key_threshold_ms == {30: 80}

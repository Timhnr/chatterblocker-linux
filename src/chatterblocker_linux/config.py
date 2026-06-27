from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .i18n import default_language, normalize_language


APP_NAME = "chatterblocker-linux"
SYSTEM_CONFIG_PATH = Path("/etc/chatterblocker-linux.json")


def user_config_path() -> Path:
    config_home = os.environ.get("XDG_CONFIG_HOME")
    base = Path(config_home) if config_home else Path.home() / ".config"
    return base / APP_NAME / "config.json"


@dataclass
class AppConfig:
    device: str = ""
    threshold_ms: float = 40.0
    per_key_threshold_ms: dict[int, float] = field(default_factory=dict)
    grab: bool = True
    verbose: bool = False
    language: str = field(default_factory=default_language)

    @classmethod
    def load(cls, path: Path) -> "AppConfig":
        if not path.exists():
            return cls()
        data = json.loads(path.read_text(encoding="utf-8"))
        per_key_threshold_ms = {
            int(code): float(threshold)
            for code, threshold in data.get("per_key_threshold_ms", {}).items()
        }
        for code in data.get("ignored_key_codes", []):
            per_key_threshold_ms.setdefault(int(code), 0.0)

        return cls(
            device=str(data.get("device", "")),
            threshold_ms=float(data.get("threshold_ms", 40.0)),
            per_key_threshold_ms=per_key_threshold_ms,
            grab=bool(data.get("grab", True)),
            verbose=bool(data.get("verbose", False)),
            language=normalize_language(data.get("language")),
        )

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(asdict(self), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

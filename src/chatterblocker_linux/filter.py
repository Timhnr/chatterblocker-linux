from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ChatterFilter:
    """Stateful per-key debounce filter for evdev key values."""

    threshold_ms: float
    key_thresholds_ms: dict[int, float] = field(default_factory=dict)
    _last_press_ts: dict[int, float] = field(default_factory=dict)
    _suppressed_until_release: set[int] = field(default_factory=set)

    @classmethod
    def from_key_thresholds(
        cls, threshold_ms: float, key_thresholds_ms: dict[int, float] | None = None
    ) -> "ChatterFilter":
        return cls(threshold_ms=threshold_ms, key_thresholds_ms=key_thresholds_ms or {})

    def should_forward_key(self, key_code: int, key_value: int, timestamp: float) -> bool:
        threshold_ms = self.key_thresholds_ms.get(key_code, self.threshold_ms)
        if threshold_ms <= 0:
            return True

        if key_value == 1:
            last_press = self._last_press_ts.get(key_code)
            if last_press is not None:
                elapsed_ms = (timestamp - last_press) * 1000.0
                if elapsed_ms < threshold_ms:
                    self._suppressed_until_release.add(key_code)
                    return False

            self._last_press_ts[key_code] = timestamp
            return True

        if key_value == 0 and key_code in self._suppressed_until_release:
            self._suppressed_until_release.remove(key_code)
            return False

        return True

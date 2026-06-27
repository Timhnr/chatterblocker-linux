from __future__ import annotations

import contextlib
import sys
import termios
from dataclasses import dataclass, field
from typing import Iterator


@dataclass(frozen=True)
class ChatterHit:
    key_code: int
    elapsed_ms: float
    timestamp: float


@dataclass
class ChatterTestResult:
    total_presses: int = 0
    hits: list[ChatterHit] = field(default_factory=list)

    @property
    def has_chatter(self) -> bool:
        return bool(self.hits)

    def counts_by_key(self) -> dict[int, int]:
        counts: dict[int, int] = {}
        for hit in self.hits:
            counts[hit.key_code] = counts.get(hit.key_code, 0) + 1
        return counts


@dataclass
class ChatterTester:
    threshold_ms: float
    last_press_ts: dict[int, float] = field(default_factory=dict)
    result: ChatterTestResult = field(default_factory=ChatterTestResult)

    def record_key(self, key_code: int, key_value: int, timestamp: float) -> ChatterHit | None:
        if key_value != 1:
            return None

        self.result.total_presses += 1
        last_press = self.last_press_ts.get(key_code)
        self.last_press_ts[key_code] = timestamp

        if last_press is None:
            return None

        elapsed_ms = (timestamp - last_press) * 1000.0
        if elapsed_ms >= self.threshold_ms:
            return None

        hit = ChatterHit(key_code=key_code, elapsed_ms=elapsed_ms, timestamp=timestamp)
        self.result.hits.append(hit)
        return hit


@contextlib.contextmanager
def suppress_terminal_echo(enabled: bool = True) -> Iterator[None]:
    if not enabled or not sys.stdin.isatty():
        yield
        return

    fd = sys.stdin.fileno()
    old_attrs = termios.tcgetattr(fd)
    new_attrs = old_attrs[:]
    new_attrs[3] = new_attrs[3] & ~termios.ECHO

    try:
        termios.tcsetattr(fd, termios.TCSANOW, new_attrs)
        yield
    finally:
        termios.tcflush(fd, termios.TCIFLUSH)
        termios.tcsetattr(fd, termios.TCSANOW, old_attrs)

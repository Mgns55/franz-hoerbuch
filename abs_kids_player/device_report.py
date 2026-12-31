"""How the device itself is doing, for Home Assistant: temperature, memory, Wi-Fi, card, offline books.

Everything is read from files that exist anyway. Nothing here asks the network or writes to the card."""

from __future__ import annotations

import shutil
import time
from datetime import datetime, timezone
from pathlib import Path

from . import problems
from .audio_cache import AudioCache
from .config import AppConfig
from .library_cache import load_cached_books
from .listening_log import summarize
from .vitals import memory_mb, temperature_celsius

WIRELESS = Path("/proc/net/wireless")
SLOW_SECONDS = 600.0                # counting files and reading the library: not every minute


def wifi_dbm() -> int | None:
    """Signal strength; -50 is excellent, below -75 it gets shaky."""
    try:
        for line in WIRELESS.read_text().splitlines()[2:]:
            level = int(float(line.split()[3]))
            return level if -120 < level < 0 else None
    except (OSError, ValueError, IndexError):
        pass
    return None


def card_percent() -> int | None:
    try:
        usage = shutil.disk_usage("/")
        return round(100 * usage.used / max(usage.used + usage.free, 1))
    except OSError:
        return None


def week_minutes(profile: str) -> int:
    return round(sum(s.week_seconds for s in summarize() if not profile or s.name == profile) / 60)


class DeviceReport:
    def __init__(self) -> None:
        self._boot = 0.0
        self._slow: dict = {}
        self._slow_at = -1e9

    def last_boot(self) -> str | None:
        uptime = problems.uptime_seconds()
        if uptime <= 0:
            return None
        boot = time.time() - uptime
        if abs(boot - self._boot) > 60:                 # the clock is set over the network after the start
            self._boot = boot
        return datetime.fromtimestamp(int(self._boot), timezone.utc).isoformat()

    def slow_values(self, config: AppConfig) -> dict:
        now = time.monotonic()
        if now - self._slow_at >= SLOW_SECONDS:
            self._slow_at = now
            try:
                cache = AudioCache()
                self._slow = {
                    "offline_books": sum(1 for item in cache.cached_item_ids() if cache.is_complete(item)),
                    "offline_gb": round(cache.usage_bytes() / 1024**3, 1),
                    "library_books": len(load_cached_books(config)),
                }
            except OSError:
                self._slow = {}
        return self._slow

    def payload(self, config: AppConfig, profile: str = "") -> dict:
        memory = memory_mb()
        found = problems.current_problems()
        slow = self.slow_values(config)
        return {
            "temperature": temperature_celsius(),
            "memory": round(100 * memory[0] / memory[1]) if memory and memory[1] else None,
            "card": card_percent(),
            "wifi": wifi_dbm(),
            "last_boot": self.last_boot(),
            "offline_books": slow.get("offline_books"),
            "offline_gb": slow.get("offline_gb"),
            "library_books": slow.get("library_books"),
            "listened_week": week_minutes(profile),
            "problem": "ON" if found else "OFF",
            "problem_text": problems.text(found[0].code).title if found else "",
        }

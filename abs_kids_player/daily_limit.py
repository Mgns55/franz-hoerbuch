"""How long a child may listen to books each day (optional, set by the parents).

Every profile has the same limit and an account of its own. What was listened to comes from the
listening log, so it survives switching Franz off. More time for today is kept in a small file.

The end is gentle: a word five minutes before, and a chapter that ends within the next five
minutes is played to its end."""

from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from .listening_log import load_log, log_path, today_seconds

WARN_SECONDS = 5 * 60
GRACE_SECONDS = 5 * 60
CHECK_SECONDS = 2.0
MORE_MINUTES = (15, 30)
ALL_DAY = 24 * 60                   # "no limit today"
KEEP_FIVE_MINUTES = 10 * 60         # a day shorter than this gets no warning


def extra_path() -> Path:
    return log_path().with_name("daily-extra.json")


def load_extra(profile: str, today: str) -> int:
    try:
        data = json.loads(extra_path().read_text(encoding="utf-8"))
        return max(0, int(data["extra"].get(profile or "-", 0))) if data["date"] == today else 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return 0


def add_extra(profile: str, minutes: int, today: str) -> int:
    """More minutes for this child, today only. 0 or less: no limit for the rest of the day."""
    try:
        data = json.loads(extra_path().read_text(encoding="utf-8"))
        extra = dict(data["extra"]) if data["date"] == today else {}
    except (OSError, ValueError, KeyError, TypeError):
        extra = {}
    before = load_extra(profile, today)
    extra[profile or "-"] = ALL_DAY if minutes <= 0 else min(ALL_DAY, before + minutes)
    path = extra_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps({"date": today, "extra": extra}, ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, path)
    return extra[profile or "-"]


@dataclass
class DailyLimit:
    """Asked by the display loop. `update` answers "", "warn", "reached" or "blocked"."""

    minutes: int = 0
    profile: str = ""
    extra: int = 0
    left: float = -1.0              # seconds still allowed today; -1: no limit
    day: str = ""
    _checked: float = -1e9
    _key: tuple = ()
    _warned: bool = False
    _told: bool = False
    _grace: tuple | None = None     # (session id, place in the book) up to which may be listened
    _signature: tuple = ()
    _used: float = 0.0

    @property
    def active(self) -> bool:
        return self.minutes > 0 and self.extra < ALL_DAY

    @property
    def reached(self) -> bool:
        return self.active and self.left <= 0

    def give_more(self, minutes: int) -> None:
        """Added to what is left now: 15 minutes are 15 minutes, however long was listened already."""
        today = date.today().isoformat()
        over = math.ceil(-self.left / 60) if self.active and self.left < 0 else 0
        add_extra(self.profile, minutes + over if minutes > 0 else 0, today)
        self._checked = -1e9

    def _refresh(self, now: float, minutes: int, profile: str) -> None:
        today = date.today().isoformat()
        if now - self._checked < CHECK_SECONDS and (minutes, profile, today) == (self.minutes, self.profile, self.day):
            return
        self._checked = now
        self.minutes, self.profile, self.day = minutes, profile, today
        self.extra = load_extra(profile, today) if minutes else 0
        key = (today, profile, minutes, self.extra)
        if key != self._key:                         # another day, child or allowance: start afresh
            self._key = key
            self._warned = self._told = False
            self._grace = None
            self._signature = ()
        if not self.active:
            self.left = -1.0
            return
        try:
            stat = log_path().stat()
            signature = (stat.st_mtime_ns, stat.st_size, stat.st_ino)
        except OSError:
            signature = (0,)
        if signature != self._signature:
            self._signature = signature
            self._used = today_seconds(profile or "-", load_log())
        self.left = (self.minutes + self.extra) * 60 - self._used

    def update(self, now: float, minutes: int, profile: str, playback: Any) -> str:
        self._refresh(now, minutes, profile)
        session = getattr(playback, "session", None)
        if not self.active or session is None or not playback.is_playing:
            return ""
        if self.left > 0:
            if self.left <= WARN_SECONDS and not self._warned:
                self._warned = True
                return "warn" if (self.minutes + self.extra) * 60 > KEEP_FIVE_MINUTES else ""
            return ""
        name = session.library_item_id
        if self._grace is None:
            end = chapter_end(session, playback.current_time)
            near = 0 < end - playback.current_time <= GRACE_SECONDS
            self._grace = (name, end) if near else (name, -1.0)
        if self._grace[0] == name and playback.current_time < self._grace[1] - 0.3 \
                and self._grace[1] - playback.current_time <= GRACE_SECONDS + 30:
            return ""                                # this chapter may still end
        self._grace = (name, -1.0)
        event = "blocked" if self._told else "reached"
        self._told = True
        return event


def chapter_end(session: Any, place: float) -> float:
    for chapter in getattr(session, "chapters", None) or []:
        if chapter.start <= place < chapter.end:
            return float(chapter.end)
    return float(getattr(session, "duration", 0) or 0)

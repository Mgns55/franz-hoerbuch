from __future__ import annotations

import fcntl
import json
import os
import time
from contextlib import contextmanager
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .storage import ensure_storage_directory, finalize_storage_file


STATE_DIR = Path.home() / ".local" / "state" / "abs-kids-player"
STATUS_PATH = STATE_DIR / "web-player-status.json"
COMMANDS_PATH = STATE_DIR / "web-player-commands.json"
CHAPTERS_NAME = "web-player-chapters.json"
NEXT_BOOK_NAME = "next-book.json"


@dataclass(frozen=True)
class WebPlayerStatus:
    title: str = ""
    author: str = ""
    current_time: float = 0
    duration: float = 0
    is_playing: bool = False
    volume_percent: int = 50
    muted: bool = False
    updated_at: float = 0
    chapter: str = ""
    battery_percent: int = -1          # -1: no battery fitted
    charging: bool = False
    profile: str = ""
    profiles: tuple[str, ...] = ()
    output: str = "speaker"            # "speaker" or "headphones"
    headphones_available: bool = False
    item_id: str = ""                  # Audiobookshelf library item, for the cover picture
    sleep_timer: str = ""              # "", "15", "30" or "chapter"
    sleep_remaining: int = 0           # seconds left on a 15/30 minute timer
    chapter_end: float = 0             # where the present chapter ends in the book, in seconds
    chapter_count: int = 0             # the list itself is in a file of its own, written once per book
    music: str = "off"                 # what music_speaker.MusicState.phase says
    music_title: str = ""
    music_artist: str = ""
    music_volume: int = 0
    music_cover: str = ""
    limit_minutes: int = 0             # allowed today with what was added; 0: no limit
    limit_left: int = -1               # seconds left of it, -1: no limit
    asleep: bool = False               # deep sleep: display and sound are off
    next_id: str = ""                  # the book that starts when this one has ended
    next_title: str = ""

    @property
    def has_session(self) -> bool:
        return bool(self.title.strip())


@dataclass(frozen=True)
class WebPlayerCommand:
    action: str
    value: int | None = None
    id: str = ""
    created_at: float = 0
    text: str = ""


def save_web_player_status(status: WebPlayerStatus) -> None:
    path = status_path()
    ensure_storage_directory(path.parent)
    data = asdict(status)
    data["updated_at"] = time.time()
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    finalize_storage_file(path)


def load_web_player_status() -> WebPlayerStatus:
    try:
        data = json.loads(status_path().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return WebPlayerStatus()

    return WebPlayerStatus(
        title=str(data.get("title", "")),
        author=str(data.get("author", "")),
        current_time=float(data.get("current_time") or 0),
        duration=float(data.get("duration") or 0),
        is_playing=bool(data.get("is_playing")),
        volume_percent=clamp_int(data.get("volume_percent"), 0, 100, 50),
        muted=bool(data.get("muted")),
        updated_at=float(data.get("updated_at") or 0),
        chapter=str(data.get("chapter", "")),
        battery_percent=clamp_int(data.get("battery_percent"), -1, 100, -1),
        charging=bool(data.get("charging")),
        profile=str(data.get("profile", "")),
        profiles=tuple(str(p) for p in data.get("profiles", []) if isinstance(p, str)),
        output="headphones" if data.get("output") == "headphones" else "speaker",
        headphones_available=bool(data.get("headphones_available")),
        item_id=str(data.get("item_id", "")),
        sleep_timer=str(data.get("sleep_timer", "")) if data.get("sleep_timer") in ("15", "30", "chapter") else "",
        sleep_remaining=clamp_int(data.get("sleep_remaining"), 0, 24 * 3600, 0),
        limit_minutes=int(data.get("limit_minutes") or 0),
        limit_left=int(data.get("limit_left", -1)),
        chapter_end=float(data.get("chapter_end") or 0),
        chapter_count=clamp_int(data.get("chapter_count"), 0, 100_000, 0),
        music=str(data.get("music", "off")),
        music_title=str(data.get("music_title", "")),
        music_artist=str(data.get("music_artist", "")),
        music_volume=clamp_int(data.get("music_volume"), 0, 100, 0),
        music_cover=str(data.get("music_cover", "")),
        asleep=bool(data.get("asleep", False)),
        next_id=str(data.get("next_id", "")),
        next_title=str(data.get("next_title", "")),
    )


def save_web_player_chapters(item_id: str, chapters: list[Any]) -> None:
    path = status_path().with_name(CHAPTERS_NAME)
    ensure_storage_directory(path.parent)
    data = {
        "itemId": item_id,
        "chapters": [{"title": chapter.title, "start": chapter.start, "end": chapter.end} for chapter in chapters],
    }
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    finalize_storage_file(temporary)
    os.replace(temporary, path)


def load_web_player_chapters() -> dict[str, Any]:
    try:
        data = json.loads(status_path().with_name(CHAPTERS_NAME).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        data = None
    return data if isinstance(data, dict) and isinstance(data.get("chapters"), list) else {"itemId": "", "chapters": []}


def save_next_book(book_id: str, title: str = "") -> None:
    """On the SD card, so the choice survives switching Franz off."""
    path = status_path().with_name(NEXT_BOOK_NAME)
    try:
        if not book_id:
            path.unlink(missing_ok=True)
            return
        ensure_storage_directory(path.parent)
        path.write_text(json.dumps({"id": book_id, "title": title}, ensure_ascii=False), encoding="utf-8")
        finalize_storage_file(path)
    except OSError as error:
        print(f"Next book could not be saved: {error}")


def load_next_book() -> tuple[str, str]:
    try:
        data = json.loads(status_path().with_name(NEXT_BOOK_NAME).read_text(encoding="utf-8"))
        return str(data["id"]), str(data.get("title", ""))
    except (OSError, ValueError, KeyError, TypeError):
        return "", ""


def queue_web_player_command(action: str, value: int | None = None, text: str = "") -> WebPlayerCommand:
    command = WebPlayerCommand(
        action=action,
        value=value,
        id=uuid.uuid4().hex,
        created_at=time.time(),
        text=text,
    )
    with commands_lock():
        commands = read_command_data()
        commands.append(asdict(command))
        write_command_data(commands)
    return command


def web_player_command_waits() -> bool:
    try:
        return commands_path().stat().st_size > 2
    except OSError:
        return False


def consume_web_player_commands() -> list[WebPlayerCommand]:
    # Called ~7 times a second: only look at the file, never rewrite it when it is empty.
    try:
        if commands_path().stat().st_size <= 2:          # missing or "[]"
            return []
    except OSError:
        return []
    with commands_lock():
        items = read_command_data()
        if items:
            write_command_data([])
    commands = [
        WebPlayerCommand(
            action=str(item.get("action", "")),
            value=item.get("value") if isinstance(item.get("value"), int) else None,
            id=str(item.get("id", "")),
            created_at=float(item.get("created_at") or 0),
            text=str(item.get("text", "")),
        )
        for item in items
        if isinstance(item, dict)
    ]
    return [command for command in commands if command.action]


def read_command_data() -> list[dict[str, Any]]:
    try:
        data = json.loads(commands_path().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return data if isinstance(data, list) else []


def write_command_data(commands: list[dict[str, Any]]) -> None:
    """Replace the file in one step, so a reader never sees half a file."""
    path = commands_path()
    ensure_storage_directory(path.parent)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(commands, indent=2), encoding="utf-8")
    finalize_storage_file(temporary)
    os.replace(temporary, path)
    finalize_storage_file(path)


@contextmanager
def commands_lock():
    """Setup page, Home Assistant bridge and player all touch the command file."""
    handle = None
    try:
        path = commands_path()
        ensure_storage_directory(path.parent)
        lock_path = path.with_name(path.name + ".lock")
        handle = open(lock_path, "a")
        try:
            finalize_storage_file(lock_path)
        except OSError:
            pass
        fcntl.flock(handle, fcntl.LOCK_EX)
    except OSError:
        handle = None                  # no lock possible: carry on without one
    try:
        yield
    finally:
        if handle is not None:
            try:
                fcntl.flock(handle, fcntl.LOCK_UN)
            finally:
                handle.close()


def status_path() -> Path:
    configured_path = os.environ.get("ABS_KIDS_PLAYER_WEB_STATUS_PATH", "").strip()
    if configured_path:
        return Path(configured_path).expanduser()
    configured_dir = os.environ.get("ABS_KIDS_PLAYER_STATE_DIR", "").strip()
    if configured_dir:
        return Path(configured_dir).expanduser() / STATUS_PATH.name
    return STATUS_PATH


def commands_path() -> Path:
    configured_path = os.environ.get("ABS_KIDS_PLAYER_WEB_COMMANDS_PATH", "").strip()
    if configured_path:
        return Path(configured_path).expanduser()
    configured_dir = os.environ.get("ABS_KIDS_PLAYER_STATE_DIR", "").strip()
    if configured_dir:
        return Path(configured_dir).expanduser() / COMMANDS_PATH.name
    return COMMANDS_PATH


def clamp_int(value: object, minimum: int, maximum: int, fallback: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return fallback
    return min(max(parsed, minimum), maximum)

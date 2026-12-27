"""Where does the memory go? A report of this moment, and a log the player keeps on the way.

The report reads only /proc, so it also runs on its own, without the rest of the program:
    curl -fsSL <raw address of this file> | sudo python3 -
Lines are short: people send them as pictures from a phone."""

from __future__ import annotations

import collections
import ctypes
import math
import os
import re
import threading
import time
from pathlib import Path

LOG_NAME = "memory.log"
LOG_LINES = 300
LOG_EVERY_SECONDS = 15 * 60
SETTLE_SECONDS = 25                 # a book has settled: its index is read, the old one is gone
SHOW_PROCESS_MB = 8
MB = 1024 * 1024


# ---------------------------------------------------------------- reading /proc
def read(path: str | Path) -> str:
    try:
        return Path(path).read_text(errors="replace")
    except OSError:
        return ""


def fields(text: str) -> dict[str, int]:
    """'Name:   123 kB' lines as kB."""
    return {m[1]: int(m[2]) for m in re.finditer(r"^([\w()]+):\s+(\d+)", text, re.M)}


def process_name(pid: str) -> str:
    words = read(f"/proc/{pid}/cmdline").replace("\0", " ").strip()
    if not words:
        return read(f"/proc/{pid}/comm").strip()
    module = re.search(r"-m abs_kids_player\.(\w+)", words)
    if module:
        return {"oled_service": "Player", "setup_server": "Web-App", "mqtt_bridge": "Home Assistant"}.get(module[1], module[1])
    script = re.search(r"python3?\S* (?:-\S+ )*(\S+)", words)
    return os.path.basename(script[1] if script else words.split()[0])[:20]


def processes() -> list[tuple[int, int, str, str]]:
    """(own memory in kB, of that swapped out, pid, name), the biggest first."""
    found = []
    for entry in os.listdir("/proc"):
        if entry.isdigit():
            status = fields(read(f"/proc/{entry}/status"))
            swapped = status.get("VmSwap", 0)
            total = status.get("RssAnon", 0) + swapped
            if total:
                found.append((total, swapped, entry, process_name(entry)))
    return sorted(found, reverse=True)


def mappings(pid: str) -> list[tuple[int, int, int, str]]:
    """(own memory in kB, start, end, name) of every area of a process."""
    areas, head = [], None
    for line in read(f"/proc/{pid}/smaps").splitlines():
        match = re.match(r"([0-9a-f]+)-([0-9a-f]+) \S+ \S+ \S+ \S+\s*(.*)", line)
        if match:
            head = [0, int(match[1], 16), int(match[2], 16), match[3]]
            areas.append(head)
        elif head and (line.startswith("Anonymous:") or line.startswith("Swap:")):
            head[0] += int(line.split()[1])
    return sorted((tuple(area) for area in areas), reverse=True)


def look_inside(pid: str, start: int, end: int) -> str:
    """What kind of data is it? Only a measure of its disorder and what it begins with."""
    size, sample, first = end - start, b"", b""
    try:
        with open(f"/proc/{pid}/mem", "rb", 0) as memory:
            for part in range(8):
                memory.seek(start + (size * part // 8 & ~4095))
                data = memory.read(4096)
                first = first or data[:32]
                sample += data
    except (OSError, ValueError, OverflowError):
        return "?"
    count = collections.Counter(sample)
    disorder = -sum(n / len(sample) * math.log2(n / len(sample)) for n in count.values()) if sample else 0
    return f"{disorder:.1f}/8 {first[16:28].hex()}"


def environment_has(pid: str, name: str) -> bool:
    return f"{name}=" in read(f"/proc/{pid}/environ")


def report() -> str:
    memory = fields(read("/proc/meminfo"))
    mega = lambda key: memory.get(key, 0) // 1024     # noqa: E731
    lines = [
        time.strftime("Speicher-Bericht  %d.%m. %H:%M"),
        f"Franz {installed_version()}  {os.uname().machine}  an seit {uptime()}",
        "",
        f"RAM {mega('MemTotal')} MB, verfügbar {mega('MemAvailable')} MB",
        f"ausgelagert {mega('SwapTotal') - mega('SwapFree')} MB",
    ]
    packed = read("/sys/block/zram0/mm_stat").split()
    if len(packed) > 2:
        lines.append(f"  belegt gepackt {int(packed[2]) // MB} MB im RAM")
    lines += [
        f"Programme {mega('AnonPages')} MB, Dateien {mega('Cached')} MB",
        f"Kernel {mega('Slab') + mega('KernelStack') + mega('PageTables')} MB, tmp {mega('Shmem')} MB,"
        f" fest {mega('Unevictable')} MB",
        "",
        "Programme (gesamt / davon ausgelagert)",
    ]
    running = processes()
    for total, swapped, _pid, name in running:
        if total >= SHOW_PROCESS_MB * 1024:
            lines.append(f"{total // 1024:4} / {swapped // 1024:3} MB  {name}")
    rest = sum(total for total, *_ in running if total < SHOW_PROCESS_MB * 1024)
    lines.append(f"{rest // 1024:4} MB        alle anderen zusammen")
    wanted = running[:1] + [entry for entry in running[1:] if entry[3] == "Player"]
    for total, _swapped, pid, name in wanted:
        lines += ["", f"{name} im Detail"]
        threads = fields(read(f"/proc/{pid}/status")).get("Threads", 0)
        limit = "ja" if environment_has(pid, "MALLOC_MMAP_THRESHOLD_") else "NEIN"
        lines.append(f"Threads {threads}, Rückgabe aktiv: {limit}")
        areas = mappings(pid)
        if not areas:
            lines.append("(nur mit sudo lesbar)")
            continue
        heap = sum(size for size, _s, _e, label in areas if label == "[heap]")
        loose = [area for area in areas if not area[3] or area[3].startswith("[anon")]
        library = sum(size for size, _s, _e, label in areas if label.startswith("/"))
        lines.append(f"Heap {heap // 1024}, Blöcke {sum(a[0] for a in loose) // 1024}, Bibliotheken {library // 1024} MB")
        for low, high, text in ((0, 1, "unter 1"), (1, 8, "1-8"), (8, 32, "8-32"), (32, 1 << 20, "über 32")):
            group = [a[0] for a in loose if low * 1024 <= a[0] < high * 1024]
            if group:
                lines.append(f"  {text:>7} MB: {len(group):3} Stück, {sum(group) // 1024} MB")
        for size, start, end, label in [area for area in areas if area[0] >= 2048][:8]:
            kind = "Heap" if label == "[heap]" else os.path.basename(label) if label.startswith("/") else "Block"
            lines.append(f"  {size / 1024:5.1f} von {(end - start) / MB:.0f} MB {kind}")
            lines.append(f"      {look_inside(pid, start, end)}")
    return "\n".join(lines)


def uptime() -> str:
    try:
        minutes = int(float(read("/proc/uptime").split()[0]) // 60)
    except (IndexError, ValueError):
        return "?"
    return f"{minutes // 60}:{minutes % 60:02} h"


def installed_version() -> str:
    try:
        from abs_kids_player import __version__
        return __version__
    except ImportError:
        match = re.search(r'__version__ = "([^"]+)"', read("/home/chapter/audiobookshelf-player/abs_kids_player/__init__.py"))
        return match[1] if match else "?"


# ---------------------------------------------------------------- the player's own log
class MallInfo(ctypes.Structure):
    _fields_ = [(name, ctypes.c_size_t) for name in (
        "arena", "ordblks", "smblks", "hblks", "hblkhd", "usmblks", "fsmblks", "uordblks", "fordblks", "keepcost")]


def heap_numbers() -> str:
    """In use / free but not given back / big blocks, as the C library counts them."""
    try:
        ask = ctypes.CDLL(None).mallinfo2
        ask.restype = MallInfo
        info = ask()
    except (AttributeError, OSError):
        return ""
    return f"heap {info.uordblks // MB}+{info.fordblks // MB} big {info.hblks}={info.hblkhd // MB}"


def log_path() -> Path:
    from .software_update import update_state_path
    return update_state_path().with_name(LOG_NAME)


def log_line(event: str, open_books: int = 0) -> str:
    memory = fields(read("/proc/meminfo"))
    mine = fields(read("/proc/self/status"))
    own = str(os.getpid())
    others = [f"{name} {total // 1024}" for total, _swapped, pid, name in processes() if pid != own][:2]
    return (
        f"{time.strftime('%d.%m. %H:%M')} {event}\n"
        f"  frei {memory.get('MemAvailable', 0) // 1024} ausgel. {(memory.get('SwapTotal', 0) - memory.get('SwapFree', 0)) // 1024}"
        f" Player {(mine.get('RssAnon', 0) + mine.get('VmSwap', 0)) // 1024} MB\n"
        f"  offen {open_books} {heap_numbers()} thr {mine.get('Threads', 0)}; {', '.join(others)}"
    )


def append(text: str) -> None:
    path = log_path()
    try:
        old = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        old = []
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(LOG_NAME + ".tmp")
    temporary.write_text("\n".join((old + text.splitlines())[-LOG_LINES:]) + "\n", encoding="utf-8")
    os.replace(temporary, path)


class MemoryLog:
    """Writes one entry some seconds after every change of book, and now and then in between.
    On a thread of its own: reading /proc must never hold up the display."""

    def __init__(self, open_books=lambda: 0, settle: float = SETTLE_SECONDS, every: float = LOG_EVERY_SECONDS) -> None:
        self._open_books, self._settle, self._every = open_books, settle, every
        self._event = ""
        self._news = threading.Event()
        self._last = ""

    def start(self) -> None:
        threading.Thread(target=self._run, daemon=True, name="memory-log").start()

    def note(self, event: str) -> None:
        """Called by the display loop as often as it likes; only news count."""
        if event != self._last:
            self._last = self._event = event
            self._news.set()

    def _run(self) -> None:
        self._write("--- Player gestartet")
        while True:
            news = self._news.wait(self._every)
            if news:
                self._news.clear()
                time.sleep(self._settle)
            self._write(self._event if news else "…")

    def _write(self, event: str) -> None:
        try:
            append(log_line(event, self._open_books()))
        except Exception as error:      # a log must never disturb the player
            print(f"Memory log failed: {error}")


if __name__ == "__main__":
    print(report())

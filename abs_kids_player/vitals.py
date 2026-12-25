"""Memory and temperature of the Raspberry Pi for the status tiles of the web app."""

from __future__ import annotations

from pathlib import Path

MEMINFO = Path("/proc/meminfo")
TEMPERATURE = Path("/sys/class/thermal/thermal_zone0/temp")
WARM_CELSIUS, HOT_CELSIUS = 70, 80           # from 80 degrees on the Pi slows itself down


def memory_mb() -> tuple[int, int] | None:
    """(used, total). Memory Linux only borrows for its file cache counts as free."""
    values: dict[str, int] = {}
    try:
        for line in MEMINFO.read_text().splitlines():
            name, _, rest = line.partition(":")
            if name in ("MemTotal", "MemAvailable"):
                values[name] = int(rest.split()[0]) // 1024
        total = values["MemTotal"]
        return max(total - values["MemAvailable"], 0), total
    except (OSError, ValueError, IndexError, KeyError):
        return None


def swapped_mb() -> int | None:
    """What had to leave the memory. Much of it means: free memory looks better than it is."""
    values: dict[str, int] = {}
    try:
        for line in MEMINFO.read_text().splitlines():
            name, _, rest = line.partition(":")
            if name in ("SwapTotal", "SwapFree"):
                values[name] = int(rest.split()[0]) // 1024
        return max(values["SwapTotal"] - values["SwapFree"], 0)
    except (OSError, ValueError, IndexError, KeyError):
        return None


def temperature_celsius() -> int | None:
    try:
        return round(int(TEMPERATURE.read_text().strip()) / 1000)
    except (OSError, ValueError):
        return None


def vitals() -> dict:
    memory, temperature = memory_mb(), temperature_celsius()
    return {
        "memoryUsed": memory[0] if memory else None,
        "memoryTotal": memory[1] if memory else None,
        "swapped": swapped_mb() or 0,
        "temperature": temperature,
        "heat": "" if temperature is None else (
            "bad" if temperature >= HOT_CELSIUS else "warn" if temperature >= WARM_CELSIUS else "ok"),
    }

"""Keeps the Pi's config.txt in order, and repairs it by itself.

config.txt switches on the display (SPI) and the amplifier. If the power goes
while it is being written it can end up empty: the player then has neither
picture nor sound although nothing is broken.

* ``ensure`` (installer): adds what is missing, and writes only if something is.
* ``check`` (every boot, as root): keeps a copy of a config that works. If the
  entries are gone it brings that copy back and restarts the Pi once.

The file is written next to the original, flushed to the card and then renamed,
so a power cut leaves the old or the new file, not half of one.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Callable

BOOT_CONFIG_PATHS = (Path("/boot/firmware/config.txt"), Path("/boot/config.txt"))
STATE_DIR = Path("/var/lib/franz")                 # on the main partition, away from config.txt
GOOD_NAME = "config.txt.franz-good"                # also next to config.txt: readable on any computer
DISPLAY_DEVICE = Path("/dev/spidev0.0")
MAX_REPAIR_BOOTS = 2                               # never restart for ever
UNDER_VOLTAGE_NOW = 0x1

# (line, how it may already be written)
REQUIRED = (
    ("dtparam=audio=on", r"dtparam=(?:.*,)?audio=on(?:,.*)?"),
    ("dtparam=i2c_arm=on", r"dtparam=(?:.*,)?i2c(?:_arm)?=on(?:,.*)?"),
    ("dtparam=spi=on", r"dtparam=(?:.*,)?spi=on(?:,.*)?"),
    ("dtoverlay=max98357a", r"dtoverlay=max98357a(?:,.*)?"),
    ("dtoverlay=i2s-mmap", r"dtoverlay=i2s-mmap(?:,.*)?"),
)
# config.txt filters that apply to the boards Franz runs on
OWN_SECTIONS = {"all", "pi3", "pi3+", "pi02"}


def missing_lines(text: str) -> list[str]:
    found = set()
    section = "all"
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
        elif section in OWN_SECTIONS:
            found.update(wanted for wanted, pattern in REQUIRED if re.fullmatch(pattern, line))
    return [wanted for wanted, _pattern in REQUIRED if wanted not in found]


def completed(text: str) -> str:
    """The same config with everything Franz needs; unchanged if nothing is missing."""
    # HDMI audio would otherwise become sound card 0 and the amplifier card 1
    text = re.sub(r"(?m)^([ \t]*dtoverlay=vc4-kms-v3d)[ \t]*$", r"\1,noaudio", text)
    missing = missing_lines(text)
    if not missing:
        return text
    sections = re.findall(r"(?m)^[ \t]*\[([^\]]+)\]", text)
    if text and not text.endswith("\n"):
        text += "\n"
    if sections and sections[-1].strip().lower() != "all":
        text += "\n[all]\n"
    return text + "".join(line + "\n" for line in missing)


def read_text(path: Path) -> str | None:
    """The file as text; None if it is missing or damaged."""
    try:
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    return None if "\0" in text else text


def write_safely(path: Path, text: str) -> None:
    temporary = path.with_name(path.name + ".new")
    try:
        with open(temporary, "wb") as handle:
            handle.write(text.encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        temporary.unlink(missing_ok=True)


def find_boot_config() -> Path | None:
    for path in BOOT_CONFIG_PATHS:
        if path.exists():
            return path
    # the file itself may be gone: its folder still tells where it belongs
    return next((path for path in BOOT_CONFIG_PATHS if (path.parent / "cmdline.txt").exists()), None)


def good_copy(config: Path, state_dir: Path) -> str | None:
    """The newest saved config that has everything: our own copies, then the installer's backups."""
    def age(path: Path) -> float:
        try:
            return -path.stat().st_mtime
        except OSError:
            return 0.0

    backups = sorted(config.parent.glob("config.txt.chapter-installer-*.bak"), key=age)
    for path in (state_dir / GOOD_NAME, config.parent / GOOD_NAME, *backups):
        text = read_text(path)
        if text and not missing_lines(text):
            return text
    return None


def remember(config: Path, state_dir: Path = STATE_DIR, display_device: Path = DISPLAY_DEVICE) -> bool:
    """Keep a copy of a complete config, once the display interface proves that it works."""
    current = read_text(config)
    if current is None or missing_lines(current) or not display_device.exists():
        return False
    state_dir.mkdir(parents=True, exist_ok=True)
    for path in (state_dir / GOOD_NAME, config.parent / GOOD_NAME):
        if read_text(path) != current:
            write_safely(path, current)
    return True


def ensure(config: Path) -> bool:
    """Used by the installer. True if the file had to be changed."""
    current = read_text(config)
    text = completed(current or "")
    if text == current:
        return False
    if current:
        write_safely(config.with_name("config.txt.chapter-installer-previous.bak"), current)
    write_safely(config, text)
    return True


def under_voltage_now(runner: Callable[..., subprocess.CompletedProcess] = subprocess.run) -> bool:
    try:
        result = runner(["vcgencmd", "get_throttled"], capture_output=True, text=True, timeout=5)
        return bool(int(result.stdout.strip().partition("=")[2], 16) & UNDER_VOLTAGE_NOW)
    except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError):
        return False


def repair_count(state_dir: Path) -> int:
    try:
        return int(json.loads((state_dir / "repair.json").read_text(encoding="utf-8"))["boots"])
    except (OSError, ValueError, KeyError, TypeError):
        return 0


def check(
    config: Path,
    state_dir: Path = STATE_DIR,
    display_device: Path = DISPLAY_DEVICE,
    voltage_low: Callable[[], bool] = under_voltage_now,
    sleeper: Callable[[float], None] = time.sleep,
) -> str:
    """'ok', 'repaired' (a restart is needed) or 'given-up'."""
    state_dir.mkdir(parents=True, exist_ok=True)
    current = read_text(config)
    if current is not None and not missing_lines(current):
        for _attempt in range(10):                 # the device may appear a moment later
            if display_device.exists():
                break
            sleeper(1.0)
        if remember(config, state_dir, display_device):
            if repair_count(state_dir):
                write_safely(state_dir / "repair.json", json.dumps({"boots": 0}))
        return "ok"

    boots = repair_count(state_dir)
    if boots >= MAX_REPAIR_BOOTS:
        return "given-up"
    for _attempt in range(30):                     # better not write while the power is weak
        if not voltage_low():
            break
        sleeper(2.0)
    # The counter comes first: if it cannot be saved there is no restart either.
    write_safely(state_dir / "repair.json", json.dumps({"boots": boots + 1}))
    if config.exists():
        (state_dir / "config.txt.damaged").write_bytes(config.read_bytes())
    # One missing line is a changed config: keep the rest. More than that is a damaged one.
    text = None
    if current is None or len(missing_lines(current)) > 1:
        text = good_copy(config, state_dir)
    write_safely(config, text or completed(current or ""))
    return "repaired"


def main() -> None:
    parser = argparse.ArgumentParser(description="Check or complete the Raspberry Pi config.txt for Franz.")
    parser.add_argument("command", choices=("check", "ensure"))
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args()
    config = args.config or find_boot_config()
    if config is None:
        raise SystemExit("config.txt not found")
    if args.command == "ensure":
        changed = ensure(config)
        if not changed:
            remember(config)
        print("config.txt completed" if changed else "config.txt is already complete", flush=True)
        return
    result = check(config)
    print(f"Boot config: {result}", flush=True)
    if result == "repaired":
        subprocess.run(["systemctl", "reboot"], check=False)


if __name__ == "__main__":
    main()

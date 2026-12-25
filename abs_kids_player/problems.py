"""What is wrong right now: one friendly line for the display, a full explanation for the web page.

The player reports a problem by its code (``report``) and clears it once things
work again (``resolve``). The web page adds what it can see for itself
(``live_problems``): it is a separate service, so it can still explain why the
display or the sound is missing when the player cannot say anything any more.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import socket
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from . import i18n, web_ui
from .player_control import status_path
from .storage import ensure_storage_directory, finalize_storage_file

EXPIRE_SECONDS = 24 * 3600
EXPIRE_SOONER = {"internal": 3600, "playback": 6 * 3600}     # may be long over: nothing clears them for sure
REWRITE_SECONDS = 600                       # the same problem again: spare the SD card
DETAIL_LENGTH = 400


@dataclass(frozen=True)
class Text:
    headline: str                           # on the display: short, for children
    title: str
    explanation: str
    steps: tuple[str, ...]


@dataclass(frozen=True)
class Kind:
    mood: str
    serious: bool
    de: Text
    en: Text


KINDS: dict[str, Kind] = {
    "display": Kind("surprised", True, Text(
        "Ich sehe nichts!", "Das Display ist nicht erreichbar",
        "Der Raspberry Pi findet die Schnittstelle zum Display nicht. Fehlt auch der Ton, ist "
        "meist nichts kaputt, sondern nur die Startdatei config.txt beschädigt.",
        ("Franz unter System neu starten. Er repariert die Startdatei beim Einschalten selbst.",
         "Bleibt das Display dunkel: Update unter System installieren oder das Installationsskript noch einmal ausführen.",
         "Netzteil und Kabel prüfen. Zu schwacher Strom kann solche Schäden auslösen.")), Text(
        "I can't see!", "The display cannot be reached",
        "The Raspberry Pi does not find the display interface. If the sound is gone too, usually "
        "nothing is broken and only the boot file config.txt is damaged.",
        ("Restart Franz under System. He repairs the boot file himself when he starts.",
         "If the display stays dark: install the update under System or run the install script again.",
         "Check the power supply and cable. Weak power can cause this kind of damage."))),
    "sound": Kind("sad", True, Text(
        "Meine Stimme ist weg!", "Der Verstärker wurde nicht gefunden",
        "Der Raspberry Pi erkennt die Soundkarte des Verstärkers (MAX98357A) nicht. Deshalb bleibt Franz stumm.",
        ("Franz unter System neu starten.",
         "Bleibt er stumm: die Kabel zwischen Verstärker und Raspberry Pi prüfen (Stecker vorher ziehen).")), Text(
        "I lost my voice!", "The amplifier was not found",
        "The Raspberry Pi does not see the amplifier's sound card (MAX98357A), so Franz stays silent.",
        ("Restart Franz under System.",
         "If he stays silent: check the wires between amplifier and Raspberry Pi (unplug the power first)."))),
    "power": Kind("sleep", True, Text(
        "Mir fehlt Strom!", "Franz bekommt gerade zu wenig Strom",
        "Der Raspberry Pi meldet in diesem Moment Unterspannung. Das kann zu Abstürzen, Aussetzern und beschädigten "
        "Dateien führen.",
        ("Netzteil mit 5 V und mindestens 2,5 A verwenden.",
         "Ein kurzes, dickes Kabel nehmen und Adapter weglassen, wo es geht.",
         "Den Stecker nicht ziehen, während ein Update läuft.")), Text(
        "I need more power!", "Franz is not getting enough power right now",
        "The Raspberry Pi reports low voltage at this moment. This can cause crashes, dropouts and damaged files.",
        ("Use a power supply with 5 V and at least 2.5 A.",
         "Use a short, thick cable and avoid adapters where you can.",
         "Do not pull the plug while an update is running."))),
    "power_before": Kind("thinking", False, Text(
        "", "Der Strom war zwischendurch zu schwach",
        "Seit dem letzten Start gab es mindestens einmal Unterspannung. Gerade ist alles in Ordnung.",
        ("Kommt der Hinweis nach jedem Neustart wieder, Netzteil, Kabel und Adapter prüfen.",)), Text(
        "", "The power was too weak at some point",
        "There was low voltage at least once since the last start. Right now everything is fine.",
        ("If this note comes back after every restart, check the power supply, cable and adapters.",))),
    "player": Kind("confused", True, Text(
        "Ich bin verwirrt!", "Das Player-Programm antwortet nicht",
        "Die Web-App läuft, aber das Programm für Display, Knöpfe und Ton meldet sich nicht.",
        ("Eine Minute warten, Franz startet das Programm von selbst neu.",
         "Danach Franz unter System neu starten.",)), Text(
        "I'm confused!", "The player program does not answer",
        "The web app is running, but the program for display, knobs and sound is not reporting.",
        ("Wait a minute, Franz restarts the program by himself.",
         "Then restart Franz under System."))),
    "internal": Kind("confused", True, Text(
        "Ich bin verwirrt!", "Im Player ist ein Fehler aufgetreten",
        "Das Programm ist auf etwas Unerwartetes gestoßen. Franz macht von selbst weiter, wenn es geht.",
        ("Kommt der Fehler wieder, Franz unter System neu starten.",
         "Hilft das nicht, die technischen Angaben unten weitergeben.")), Text(
        "I'm confused!", "Something went wrong in the player",
        "The program met something unexpected. Franz carries on by himself if he can.",
        ("If it happens again, restart Franz under System.",
         "If that does not help, pass on the technical details below."))),
    "server": Kind("confused", True, Text(
        "Ich finde die Bücher nicht!", "Audiobookshelf ist nicht erreichbar",
        "Franz ist im WLAN, bekommt vom Hörbuch-Server aber keine Antwort. Schon gespeicherte Bücher laufen weiter.",
        ("Prüfen, ob der Server (zum Beispiel die Synology) eingeschaltet ist.",
         "Die Server-Adresse am Handy im Browser öffnen. Geht sie dort auch nicht, liegt es am Server.",
         "Sonst die Adresse unter Verbindung → Audiobookshelf prüfen.")), Text(
        "I can't find the books!", "Audiobookshelf cannot be reached",
        "Franz is on the Wi-Fi but gets no answer from the audiobook server. Books already stored keep playing.",
        ("Check that the server is switched on.",
         "Open the server address in your phone's browser. If it fails there too, the server is the cause.",
         "Otherwise check the address under Connect → Audiobookshelf."))),
    "login": Kind("ask", True, Text(
        "Wer bin ich nochmal?", "Die Anmeldung bei Audiobookshelf klappt nicht",
        "Der Server antwortet, nimmt die Anmeldung aber nicht mehr an. Vielleicht wurde das Passwort geändert.",
        ("Unter Verbindung → Audiobookshelf neu anmelden.",
         "Im Audiobookshelf prüfen, ob der Benutzer noch aktiv ist.")), Text(
        "Who am I again?", "Signing in to Audiobookshelf fails",
        "The server answers but no longer accepts the sign-in. The password may have been changed.",
        ("Sign in again under Connect → Audiobookshelf.",
         "Check in Audiobookshelf that the user is still active."))),
    "no_books": Kind("confused", True, Text(
        "Mein Regal ist leer!", "Es wurden keine Bücher gefunden",
        "Die Verbindung klappt, aber der Benutzer sieht keine Hörbücher.",
        ("Im Audiobookshelf prüfen, ob der Benutzer die Bibliothek sehen darf.",
         "Prüfen, ob in der Bibliothek Hörbücher liegen.",
         "Sind alle Bücher fertig gehört? Dann „Fertige Bücher ausblenden“ ausschalten.")), Text(
        "My shelf is empty!", "No books were found",
        "The connection works, but the user sees no audiobooks.",
        ("Check in Audiobookshelf that the user may see the library.",
         "Check that there are audiobooks in the library.",
         "All books finished? Then switch off hiding finished books."))),
    "playback": Kind("sad", True, Text(
        "Das Buch klemmt!", "Ein Hörbuch ließ sich nicht abspielen",
        "Franz konnte das Buch nicht starten oder musste es abbrechen.",
        ("Das Buch noch einmal starten.",
         "Ein anderes Buch probieren. Läuft das, liegt es an der Datei auf dem Server.",
         "Klemmen alle Bücher, Franz unter System neu starten.")), Text(
        "This book is stuck!", "An audiobook could not be played",
        "Franz could not start the book or had to stop it.",
        ("Start the book again.",
         "Try another book. If that one plays, the file on the server is the cause.",
         "If every book gets stuck, restart Franz under System."))),
    "card_full": Kind("surprised", True, Text(
        "Ich bin pappsatt!", "Die SD-Karte ist fast voll",
        "Es ist kaum noch Platz frei. Bücher können dann nicht mehr gespeichert werden und Updates schlagen fehl.",
        ("Unter System → Offline-Speicher auf „Leeren“ tippen.",)), Text(
        "I'm stuffed!", "The SD card is almost full",
        "There is hardly any space left. Books can no longer be stored and updates fail.",
        ("Tap Clear under System → Offline storage.",))),
    "card_locked": Kind("sad", True, Text(
        "Ich vergesse alles!", "Die SD-Karte lässt sich nicht beschreiben",
        "Das System hat die Karte nach einem Fehler gesperrt. Hörstände und Einstellungen werden nicht gespeichert.",
        ("Franz unter System neu starten.",
         "Kommt die Meldung wieder, ist die SD-Karte wahrscheinlich defekt und sollte ersetzt werden.")), Text(
        "I forget everything!", "The SD card cannot be written to",
        "The system locked the card after an error. Listening positions and settings are not saved.",
        ("Restart Franz under System.",
         "If the message returns, the SD card is probably failing and should be replaced."))),
}
BOOK_CODES = ("server", "login", "no_books")
PLAY_CODES = ("playback", "sound")


def text(code: str) -> Text:
    kind = KINDS.get(code, KINDS["internal"])
    return kind.de if i18n.language() == "de" else kind.en


def web_address() -> str:
    name = (socket.gethostname() or "franz").split(".")[0].lower()
    return f"{name}.local"


def classify(error: BaseException | str) -> str:
    """The code for an error from the audiobook server or the player."""
    message = str(error)
    if re.search(r"\b(?:returned|with|failed) (?:401|403)\b|user token|access token", message):
        return "login"
    if re.search(r"timed out|[Cc]ould not reach|returned 5\d\d|with 5\d\d", message):
        return "server"
    if "No accessible libraries" in message:
        return "no_books"
    return "playback"


# ------------------------------------------------------------------ reported by the player
_lock = threading.Lock()


def problems_path() -> Path:
    return status_path().with_name("problems.json")


def _load() -> dict[str, dict]:
    try:
        data = json.loads(problems_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {code: entry for code, entry in data.items() if code in KINDS and isinstance(entry, dict)}


def _save(entries: dict[str, dict]) -> None:
    path = problems_path()
    ensure_storage_directory(path.parent)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    finalize_storage_file(temporary)
    temporary.replace(path)


def clean_detail(detail: object) -> str:
    """One readable line without passwords, tokens or addresses with keys in them."""
    line = " ".join(re.sub(r"<[^>]*>", " ", str(detail)).split())
    line = re.sub(r"(?i)\b(token|password|apikey|api_key|authorization|bearer)\b([\"']?\s*[=:]\s*[\"']?|\s+)[^\s\"'&,}]+",
                  r"\1=***", line)
    line = re.sub(r"\beyJ[\w.-]+", "***", line)
    return line[:DETAIL_LENGTH]


def report(code: str, detail: object = "", now: float | None = None) -> None:
    """Never raises: a problem report must not cause the next problem."""
    now = time.time() if now is None else now
    detail = clean_detail(detail)
    try:
        with _lock:
            entries = _load()
            known = entries.get(code)
            if known and known.get("detail") == detail and now - float(known.get("last") or 0) < REWRITE_SECONDS:
                return
            entries[code] = {"since": (known or {}).get("since", now), "last": now, "detail": detail}
            _save(entries)
    except Exception as error:
        print(f"Problem {code} could not be saved: {error}")


def resolve(*codes: str) -> None:
    try:
        with _lock:
            entries = _load()
            if any(entries.pop(code, None) is not None for code in codes):
                _save(entries)
    except Exception as error:
        print(f"Problems could not be cleared: {error}")


# ------------------------------------------------------------------ seen by the web page
_live_cache: tuple[float, dict[str, str]] = (-1e9, {})
LIVE_SECONDS = 10.0


def on_raspberry_pi() -> bool:
    try:
        return "Raspberry Pi" in Path("/proc/device-tree/model").read_text(errors="ignore")
    except OSError:
        return False


def sound_card_missing() -> bool:
    if not on_raspberry_pi():
        return False
    try:
        return "MAX98357A" not in Path("/proc/asound/cards").read_text(errors="ignore")
    except OSError:
        return True


def throttled_bits() -> int:
    try:
        answer = subprocess.run(["vcgencmd", "get_throttled"], capture_output=True, text=True, timeout=3).stdout
        return int(answer.strip().partition("=")[2], 16)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0


def uptime_seconds() -> float:
    try:
        return float(Path("/proc/uptime").read_text().split()[0])
    except (OSError, ValueError, IndexError):
        return 0.0


def look_around() -> dict[str, str]:
    """{code: technical detail} of what is wrong with the device itself."""
    if not on_raspberry_pi():
        return {}
    found: dict[str, str] = {}
    if not Path("/dev/spidev0.0").exists():
        found["display"] = "/dev/spidev0.0 not found"
    if sound_card_missing():
        found["sound"] = "MAX98357A not in /proc/asound/cards"
    bits = throttled_bits()
    if bits & 0x1:
        found["power"] = f"get_throttled = {bits:#x}"
    elif bits & 0x10000:
        found["power_before"] = f"get_throttled = {bits:#x}"
    try:
        free = shutil.disk_usage("/").free // (1024 * 1024)
        if free < 300:
            found["card_full"] = f"{free} MB free"
    except OSError:
        pass
    try:
        for line in Path("/proc/mounts").read_text().splitlines():
            fields = line.split()
            if len(fields) > 3 and fields[1] == "/" and "ro" in fields[3].split(","):
                found["card_locked"] = line[:120]
    except OSError:
        pass
    try:                                    # the player writes its status every two seconds
        silent = time.time() - status_path().stat().st_mtime
    except OSError:
        silent = uptime_seconds()
    if silent > 60 and uptime_seconds() > 150 and "display" not in found:
        found["player"] = f"no sign of life for {int(silent)} s"
    return found


def live_problems() -> dict[str, str]:
    global _live_cache
    checked, found = _live_cache
    if time.monotonic() - checked > LIVE_SECONDS:
        found = look_around()
        _live_cache = (time.monotonic(), found)
    return found


@dataclass(frozen=True)
class Problem:
    code: str
    detail: str = ""
    last: float = 0.0


def current_problems(now: float | None = None) -> list[Problem]:
    now = time.time() if now is None else now
    found = {code: Problem(code, detail) for code, detail in live_problems().items()}
    for code, entry in _load().items():
        try:
            last = float(entry.get("last") or 0)
        except (TypeError, ValueError):
            continue
        if code not in found and now - last < EXPIRE_SOONER.get(code, EXPIRE_SECONDS):
            found[code] = Problem(code, str(entry.get("detail", "")), last)
    order = list(KINDS)
    return sorted(found.values(), key=lambda p: (not KINDS[p.code].serious, order.index(p.code)))


LABELS = {
    "de": ("Das hilft", "Technische Angaben", "zuletzt um {time} Uhr", "zuletzt am {day} um {time} Uhr"),
    "en": ("What helps", "Technical details", "last at {time}", "last on {day} at {time}"),
}


def _last_seen(last: float, today: str, other_day: str) -> str:
    if not last:
        return ""
    when = time.localtime(last)
    same_day = time.strftime("%Y%m%d", when) == time.strftime("%Y%m%d")
    return (today if same_day else other_day).format(
        time=time.strftime("%H:%M", when), day=time.strftime("%d.%m.", when))


def render_problems() -> str:
    """The cards at the top of the web page; empty when all is well."""
    helps, technical, today, other_day = LABELS["de" if i18n.language() == "de" else "en"]
    cards = []
    for index, problem in enumerate(current_problems()):
        kind, words = KINDS[problem.code], text(problem.code)
        seen = _last_seen(problem.last, today, other_day)
        steps = "".join(f"<li>{html.escape(step)}</li>" for step in words.steps)
        facts = html.escape(" · ".join(part for part in (problem.code, problem.detail) if part))
        cards.append(
            f'<details class="problem{"" if kind.serious else " mild"}" data-problem="{problem.code}"'
            f'{" open" if index == 0 and kind.serious else ""}>'
            f'<summary><img src="/assets/franz/{kind.mood}.png" alt="">'
            f'<span class="problem-title"><strong>{html.escape(words.title)}</strong>'
            f'{f"<small>{seen}</small>" if seen else ""}</span><span class="chev">{web_ui.icon("chevron")}</span></summary>'
            f'<div class="problem-body"><p>{html.escape(words.explanation)}</p>'
            f"<h4>{helps}</h4><ol>{steps}</ol>"
            f"<h4>{technical}</h4><code>{facts}</code></div></details>"
        )
    return "".join(cards)

"""Franz as a loudspeaker for Music Assistant.

The sound itself is played by ``squeezelite``, a small C program from Debian
(about 30 MB of memory, no CPU worth mentioning). Music Assistant
speaks its protocol with the "Squeezelite" player provider. This module

- looks for Music Assistant on the network (UDP port 3483, the usual question
  every Squeezebox asks) and starts squeezelite with the right address,
- asks Music Assistant what is playing, and passes on pause, play and volume
  (JSON-RPC; the answer to the search says on which port),
- offers all that as one ``MusicState`` the display loop can read at any time.

Everything that waits for the network happens on one thread of its own. The
display loop only sets wishes (``configure``, ``pause``, ``set_volume``).
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import threading
import time
import urllib.request
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable

SLIMPROTO_PORT = 3483
PREFERRED_SERVER = "Music Assistant"
SEARCH_SECONDS = 1.5                 # how long to wait for answers
SEARCH_EVERY_SECONDS = 10.0
LOOK_SECONDS = 0.5                   # is the sound device open? (no network needed)
ASK_ACTIVE_SECONDS = 1.0             # what is playing, while something plays
ASK_IDLE_SECONDS = 5.0
RPC_TIMEOUT_SECONDS = 2.5
RESTART_SECONDS = 3.0
LOST_AFTER_FAILURES = 6              # then search again: the server may have a new address
WISH_SECONDS = 4.0                   # a pause/play from Franz counts until the server agrees
PAUSED_FRONT_SECONDS = 120.0         # paused music stays on the display this long
ANNOUNCEMENT_SECONDS = 45.0          # shorter than this: the book goes on by itself afterwards

OFF, MISSING, SEARCHING, READY, PLAYING, PAUSED = "off", "missing", "searching", "ready", "playing", "paused"


@dataclass(frozen=True)
class Server:
    address: str
    name: str = ""
    json_port: int = 0               # 0: this server cannot be asked or controlled


@dataclass(frozen=True)
class MusicState:
    phase: str = OFF
    title: str = ""
    artist: str = ""
    volume: int = 0
    server: str = ""
    cover: str = ""                  # address of the album picture on the server

    @property
    def playing(self) -> bool:
        return self.phase == PLAYING

    @property
    def active(self) -> bool:
        return self.phase in (PLAYING, PAUSED)


# ------------------------------------------------------------------ network
def search_request() -> bytes:
    return b"e" + b"".join(key + b"\0" for key in (b"IPAD", b"NAME", b"JSON"))


def parse_search_answer(data: bytes, address: str) -> Server | None:
    """'E' and then blocks of 4 letters, a length byte and the value."""
    if not data.startswith(b"E"):
        return None
    fields: dict[str, str] = {}
    index = 1
    while index + 5 <= len(data):
        key, length = data[index:index + 4], data[index + 4]
        fields[key.decode("ascii", "ignore")] = data[index + 5:index + 5 + length].decode("utf-8", "ignore")
        index += 5 + length
    try:
        port = int(fields.get("JSON") or 0)
    except ValueError:
        port = 0
    return Server(address, fields.get("NAME", "").strip()[:60], port if 0 < port < 65536 else 0)


def find_server(
    seconds: float = SEARCH_SECONDS, target: str = "255.255.255.255", port: int = SLIMPROTO_PORT
) -> Server | None:
    """Ask the home network. Music Assistant wins if other such servers answer as well."""
    found: list[Server] = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.settimeout(0.3)
        sock.sendto(search_request(), (target, port))
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            try:
                data, sender = sock.recvfrom(1500)
            except socket.timeout:
                continue
            server = parse_search_answer(data, sender[0])
            if server is None:
                continue
            if server.name == PREFERRED_SERVER:
                return server
            found.append(server)
    return found[0] if found else None


def ask(server: Server, player_id: str, *words: Any) -> dict:
    """One command to the server; the answer's ``result``."""
    body = json.dumps({"id": 1, "method": "slim.request", "params": [player_id, list(words)]}).encode()
    request = urllib.request.Request(
        f"http://{server.address}:{server.json_port}/jsonrpc.js", data=body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=RPC_TIMEOUT_SECONDS) as response:
        answer = json.loads(response.read(512 * 1024))
    result = answer.get("result") if isinstance(answer, dict) else None
    if not isinstance(result, dict):
        raise ValueError("unknown player")
    return result


def network_address(root: Path = Path("/sys/class/net")) -> str:
    """The hardware address names the player towards the server; it must never change."""
    for name in ("wlan0", "eth0"):
        try:
            address = (root / name / "address").read_text().strip().lower()
        except OSError:
            continue
        if len(address) == 17 and address != "00:00:00:00:00:00":
            return address
    return "02:46:72:61:6e:7a"


def sound_is_open(pid: int, proc: Path = Path("/proc")) -> bool:
    """squeezelite lets go of the sound device two seconds after the last note."""
    try:
        for entry in os.scandir(proc / str(pid) / "fd"):
            try:
                target = os.readlink(entry.path)
            except OSError:
                continue
            if target.startswith("/dev/snd/pcm"):
                return True
    except OSError:
        pass
    return False


def speaker_command(binary: str, name: str, player_id: str, server: Server, device: str) -> list[str]:
    return [
        binary, "-n", name, "-m", player_id, "-s", server.address, "-o", device,
        "-a", "160:4::",             # a calm buffer for the shared sound device
        "-r", "44100",               # what the amplifier runs at; the server converts, not the Pi
        "-C", "2",                   # let go of the sound device when nothing plays
    ]


def state_from_status(status: dict, paused_here: bool, server: str) -> MusicState:
    mode = status.get("mode")
    # Radio cannot pause: the server stops it. If Franz asked for the pause it still counts as one.
    phase = {"play": PLAYING, "pause": PAUSED}.get(mode, PAUSED if paused_here else READY)
    items = status.get("playlist_loop")
    item = items[0] if isinstance(items, list) and items and isinstance(items[0], dict) else {}
    title, artist = str(item.get("title") or ""), str(item.get("artist") or "")
    if title.startswith(("http://", "https://")):
        title = ""
    try:
        volume = min(max(abs(int(status.get("mixer volume") or 0)), 0), 100)
    except (TypeError, ValueError):
        volume = 0
    cover = str(item.get("artwork_url") or "")
    if len(cover) > 1000 or not cover.startswith(("http://", "https://")):
        cover = ""
    if phase == READY:
        title = artist = cover = ""
    return MusicState(phase, title[:120], artist[:120], volume, server, cover)


# ------------------------------------------------------------------ the speaker
class MusicSpeaker:
    def __init__(
        self,
        name: str,
        find: Callable[[], Server | None] = find_server,
        rpc: Callable[..., dict] = ask,
        start_process: Callable[[list[str]], Any] | None = None,
        sound_open: Callable[[int], bool] = sound_is_open,
        binary: Callable[[], str | None] = lambda: shutil.which("squeezelite"),
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.name = name
        self.player_id = network_address()
        self._find, self._rpc, self._sound_open = find, rpc, sound_open
        self._start_process = start_process or start_quietly
        self._binary, self._clock = binary, clock
        self._lock = threading.Lock()
        self._wake = threading.Event()
        self._thread: threading.Thread | None = None
        self._closed = False
        self._state = MusicState()
        # wishes of the display loop
        self._enabled = False
        self._device = "default"
        self._volume_limit = 100
        self._wish: tuple[bool, float] | None = None       # (playing?, valid until)
        self._orders: list[tuple] = []
        self._wanted_volume: int | None = None
        self._volume_until = 0.0
        # the thread's own notes
        self._server: Server | None = None
        self._process: Any = None
        self._process_device = ""
        self._next_search = self._next_start = self._next_ask = 0.0
        self._failures = 0
        self._paused_here = False
        self._was_open = False

    # ---------------------------------------------------------------- display loop
    @property
    def state(self) -> MusicState:
        return self._state

    def configure(self, enabled: bool, device: str = "default", volume_limit: int = 100) -> None:
        with self._lock:
            changed = (enabled, device, volume_limit) != (self._enabled, self._device, self._volume_limit)
            self._enabled, self._device, self._volume_limit = enabled, device, volume_limit
        if not changed:
            return
        if enabled and self._thread is None:
            self._thread = threading.Thread(target=self._run, daemon=True, name="franz-music")
            self._thread.start()
        self._wake.set()

    def pause(self) -> None:
        self._order(False)

    def play(self) -> None:
        self._order(True)

    def toggle(self) -> None:
        self._order(not self._state.playing)

    def _order(self, playing: bool) -> None:
        with self._lock:
            if not self._state.active:
                return
            self._wish = (playing, self._clock() + WISH_SECONDS)
            self._paused_here = not playing
            self._orders = [("play",) if playing else ("pause", 1)]     # only the last one counts
            self._state = replace(self._state, phase=PLAYING if playing else PAUSED)
        self._wake.set()

    def change_volume(self, difference: int) -> int:
        with self._lock:
            volume = min(max(self._state.volume + difference, 0), self._volume_limit)
            self._wanted_volume, self._volume_until = volume, self._clock() + WISH_SECONDS
            self._state = replace(self._state, volume=volume)
        self._wake.set()
        return volume

    def close(self) -> None:
        self._closed = True
        self._wake.set()
        if self._thread is not None:
            self._thread.join(3)
        self._stop_process()

    # ---------------------------------------------------------------- own thread
    def _run(self) -> None:
        while not self._closed:
            try:
                self.step()
            except Exception as error:
                print(f"Music speaker: {error}")
            self._wake.wait(LOOK_SECONDS if self._enabled else 5.0)
            self._wake.clear()

    def step(self) -> None:
        now = self._clock()
        if not self._enabled:
            self._stop_process()
            self._server = None
            self._next_search = self._next_start = 0.0
            self._set(MusicState(OFF))
            return
        binary = self._binary()
        if not binary:
            self._set(MusicState(MISSING))
            return
        if self._server is None:
            if now < self._next_search:
                return
            self._set(MusicState(SEARCHING))
            try:
                self._server = self._find()
            except OSError:                              # no network yet
                self._server = None
            if self._server is None:
                self._next_search = self._clock() + SEARCH_EVERY_SECONDS
                return
            self._failures, self._next_ask = 0, 0.0
            print(f"Music speaker: found {self._server.name or 'server'} at {self._server.address}")
            now = self._clock()
        if self._process is not None and self._process_device != self._device:
            self._stop_process()                         # speaker <-> headphones
            self._next_start = 0.0
        if self._process is not None and self._process.poll() is not None:
            print(f"Music speaker: squeezelite ended ({self._process.returncode})")
            self._process = None
            self._next_start = now + RESTART_SECONDS
        if self._process is None:
            if now < self._next_start:
                return
            self._process_device = self._device
            self._process = self._start_process(
                speaker_command(binary, self.name, self.player_id, self._server, self._device)
            )
            self._next_ask = now + 1.0
            self._set(MusicState(READY, server=self._server.name))
        self._follow(now)

    def _follow(self, now: float) -> None:
        server = self._server
        is_open = self._sound_open(self._process.pid)
        if not server.json_port:                         # sound only: no titles, no control
            with self._lock:
                orders, self._orders = self._orders, []
            if ("pause", 1) in orders:
                self._cut_off(now)
            else:
                self._set(MusicState(PLAYING if is_open else READY, server=server.name))
            return
        with self._lock:
            orders, self._orders = self._orders, []
            volume, self._wanted_volume = self._wanted_volume, None
        for order in orders:
            try:
                self._rpc(server, self.player_id, *order)
            except (OSError, ValueError) as error:
                print(f"Music speaker: {order[0]} not accepted: {error}")
                if order[0] == "pause":                  # quiet means quiet
                    self._cut_off(now)
                    return
        if volume is not None:
            self._rpc(server, self.player_id, "mixer", "volume", volume)
        if is_open != self._was_open or orders:
            self._next_ask = 0.0
        self._was_open = is_open
        if now < self._next_ask:
            return
        self._next_ask = now + (ASK_ACTIVE_SECONDS if is_open or self._state.playing else ASK_IDLE_SECONDS)
        try:
            status = self._rpc(server, self.player_id, "status", "-", 1, "tags:al")
        except (OSError, ValueError):
            self._failures += 1
            if not is_open:
                self._set(MusicState(READY if self._failures < 3 else SEARCHING, server=server.name))
            if self._failures >= LOST_AFTER_FAILURES and not is_open:
                self._stop_process()
                self._server, self._next_search = None, now + 1.0
            return
        self._failures = 0
        state = state_from_status(status, self._paused_here, server.name)
        if state.playing:
            with self._lock:
                wish = self._wish
                if wish is None or wish[0] or now > wish[1]:
                    self._paused_here = False
        self._set(state)
        if state.volume > self._volume_limit:            # hearing protection on headphones
            self._rpc(server, self.player_id, "mixer", "volume", self._volume_limit)

    def _set(self, state: MusicState) -> None:
        """New state, unless Franz has just asked for something else."""
        with self._lock:
            now = self._clock()
            if self._wish is not None and state.active:
                playing, until = self._wish
                if state.playing == playing or now > until:
                    self._wish = None
                else:
                    state = replace(state, phase=PLAYING if playing else PAUSED)
            elif not state.active:
                if self._wish is not None and (now > self._wish[1] or state.phase in (OFF, SEARCHING, MISSING)):
                    self._wish = None
                if self._wish is not None and self._wish[0]:
                    state = replace(self._state, phase=PLAYING)      # still loading
            if now < self._volume_until and state.active:
                state = replace(state, volume=self._state.volume)
            if state != self._state:
                self._state = state

    def _cut_off(self, now: float) -> None:
        """No pause possible: end the player for a moment, the music stops at once."""
        self._stop_process()
        self._next_start = now + RESTART_SECONDS
        self._paused_here = False
        self._wish = None
        self._set(MusicState(READY, server=self._server.name if self._server else ""))

    def _stop_process(self) -> None:
        process, self._process = self._process, None
        self._was_open = False
        if process is None or process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(2)


def start_quietly(command: list[str]) -> subprocess.Popen:
    # squeezelite would pin itself and all its libraries (200 MB) into memory if it were
    # allowed to; without that it is about 30 MB. "exec" keeps the process number.
    return subprocess.Popen(["/bin/sh", "-c", 'ulimit -l 0; exec "$0" "$@"', *command], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ------------------------------------------------------------------ book and music
class MusicAndBook:
    """Only one of the two is heard: whoever starts last wins.

    ``update`` says what to do now: "pause_book", "pause_music", "resume_book" or "".
    """

    def __init__(self) -> None:
        self.music_was = self.book_was = False
        self.music_since = 0.0
        self.paused_at = -1e9
        self.browsing_until = 0.0
        self.book_waits = False                  # paused by the music, not by a person

    def update(self, now: float, music: MusicState, book_playing: bool, touched: bool = False) -> str:
        action = ""
        if touched:
            self.book_waits = False
        if music.playing and not self.music_was:
            self.music_since, self.browsing_until = now, 0.0
            if book_playing:
                action, self.book_waits = "pause_book", True
        elif book_playing and not self.book_was and music.playing:
            action, self.book_waits = "pause_music", False
        elif self.music_was and not music.playing:
            self.paused_at = now
            if self.book_waits and music.phase == READY and now - self.music_since <= ANNOUNCEMENT_SECONDS:
                action = "resume_book"           # it was only an announcement
            self.book_waits = False
        self.music_was = music.playing and action != "pause_music"
        self.book_was = (book_playing or action == "resume_book") and action != "pause_book"
        return action

    def in_front(self, now: float, music: MusicState, book_playing: bool) -> bool:
        """Does the display show the music (and do the knobs belong to it)?"""
        if book_playing or now < self.browsing_until or not music.active:
            return False
        return music.playing or now - self.paused_at < PAUSED_FRONT_SECONDS

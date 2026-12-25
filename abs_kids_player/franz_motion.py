"""Franz in motion for the dimmed screen saver.

The ready-made faces are dark features on a grey body. Dimmed to 15 % the grey
drops to black and eyes and mouth disappear in it: an empty face. Here Franz is
drawn the other way round, as bright lines on black, so his face stays visible
at every dim level.

``pose_at`` decides what he does at a given moment, ``picture`` draws it. A pose
holds only whole steps, so equal poses are equal frames: nothing is drawn or
sent to the panel while he keeps still.
"""

from __future__ import annotations

import math
from collections import OrderedDict
from dataclasses import dataclass

from .oled_art import PRIMARY, SECONDARY

WIDTH, HEIGHT = 100, 64
SCALE = 4
PLAYING, DROWSY, ASLEEP = "playing", "drowsy", "asleep"

EYE_LEFT, EYE_RIGHT, EYE_Y = 25, 45, 33
FACE_X, MOUTH_Y = 35, 45


@dataclass(frozen=True)
class Pose:
    eyes: tuple[str, str] = ("open", "open")     # open, half, happy, closed, wide, star
    mouth: str = "smile"                         # smile, flat, o, yawn, sing1, sing2, sing3
    gaze: tuple[int, int] = (0, 0)
    dx: int = 0
    dy: int = 0
    tilt: int = 0                                # degrees
    notes: tuple[tuple[int, int, int], ...] = () # x, y, kind
    sleep_marks: tuple[tuple[int, int, int], ...] = ()   # x, y, size


# What Franz does while a book is playing: (scene, seconds)
PLAYING_SCENES = (
    ("listen", 9.0), ("sing", 8.0), ("look", 6.0), ("wow", 3.5), ("listen", 7.0),
    ("star", 4.0), ("wink", 2.5), ("sing", 8.0), ("dream", 5.0),
)
FIRST_SONG_SECONDS = 9.2                          # start at the first "sing"
PLAYING_CYCLE = sum(seconds for _name, seconds in PLAYING_SCENES)


def _blinking(t: float, every: float = 3.4, seconds: float = 0.2) -> bool:
    return t % every > every - seconds


def _wave(t: float, period: float, size: float) -> int:
    return int(round(size * math.sin(2 * math.pi * t / period)))


def _rising_notes(t: float) -> tuple[tuple[int, int, int], ...]:
    notes = []
    for index in range(2):
        age = (t / 2.6 + index * 0.5) % 1.0
        if 0.05 < age < 0.9:
            x = 80 + index * 7 + _wave(t + index, 1.7, 2)
            notes.append((x, int(46 - 40 * age), index))
    return tuple(notes)


def _rising_z(t: float) -> tuple[tuple[int, int, int], ...]:
    marks = []
    for index in range(2):
        age = (t / 5.0 + index * 0.5) % 1.0
        if 0.08 < age < 0.92:
            marks.append((72 + int(14 * age), int(30 - 24 * age), 6 + int(5 * age)))
    return tuple(marks)


def _playing_pose(t: float) -> Pose:
    t %= PLAYING_CYCLE
    for scene, seconds in PLAYING_SCENES:
        if t < seconds:
            break
        t -= seconds
    if t < 0.15:                                 # a blink hides the change of face
        return Pose(eyes=("closed", "closed"), mouth="smile")
    if scene == "sing":
        return Pose(eyes=("happy", "happy"), mouth=("sing1", "sing3", "sing2", "sing3")[int(t * 5) % 4],
                    tilt=2 * _wave(t, 1.6, 3), dy=-abs(_wave(t, 1.6, 2)), notes=_rising_notes(t))
    if scene == "look":                          # up, over to the clock, back
        gaze = ((-2, -2), (3, 0), (0, 0))[min(2, int(t / 2.0))]
        return Pose(eyes=("closed",) * 2 if _blinking(t, 2.0) else ("open",) * 2, mouth="flat", gaze=gaze)
    if scene == "wow":                           # the story gets exciting: a little hop
        hop = -int(round(5 * math.sin(math.pi * (t - 0.15) / 0.4))) if t < 0.55 else 0
        return Pose(eyes=("wide", "wide"), mouth="o", dy=hop)
    if scene == "star":
        return Pose(eyes=("star", "star"), mouth="sing3" if int(t * 2) % 2 else "sing2", dy=-abs(_wave(t, 1.2, 2)))
    if scene == "wink":
        return Pose(eyes=("open", "happy") if 0.6 < t < 1.7 else ("open", "open"), mouth="smile",
                    tilt=4 if 0.6 < t < 1.7 else 0)
    if scene == "dream":
        return Pose(eyes=("happy", "happy"), mouth="smile", tilt=2 * _wave(t, 5.0, 2))
    return Pose(eyes=("closed",) * 2 if _blinking(t) else ("open",) * 2, mouth="smile",
                gaze=(3, 0) if 5.0 < t < 6.6 else (0, 0), dy=_wave(t, 3.0, 1))


def _drowsy_pose(t: float) -> Pose:
    """The sleep timer is running: calm, heavy eyes, now and then a yawn."""
    t %= 18.0
    breath = _wave(t, 6.0, 1)
    if 11.0 < t < 13.6:
        return Pose(eyes=("closed", "closed"), mouth="yawn" if 11.4 < t < 13.2 else "o", dy=breath)
    nodding = t > 14.5
    return Pose(eyes=("closed",) * 2 if nodding or t % 4.5 > 3.6 else ("half",) * 2,
                mouth="smile", dy=min(3, int((t - 14.5) * 1.2)) if nodding else breath)


def _asleep_pose(t: float) -> Pose:
    t_cycle = t % 45.0
    if t > 45.0 and 1.0 < t_cycle < 2.6:         # peeks with one eye
        return Pose(eyes=("half", "closed"), mouth="flat")
    return Pose(eyes=("closed", "closed"), mouth="smile", dy=_wave(t, 6.0, 1), sleep_marks=_rising_z(t))


def pose_at(activity: str, seconds: float) -> Pose:
    seconds = max(0.0, seconds)
    if activity == PLAYING:
        return _playing_pose(seconds)
    if activity == DROWSY:
        return _drowsy_pose(seconds)
    return _asleep_pose(seconds)


# ------------------------------------------------------------------ drawing
def _box(cx: float, cy: float, rx: float, ry: float) -> tuple[float, float, float, float]:
    s = SCALE
    return ((cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s)


def _draw_eye(draw, kind: str, cx: float, cy: float, gaze: tuple[int, int]) -> None:
    c, s = PRIMARY, SCALE
    line = int(2.4 * s)
    if kind == "happy":
        draw.arc(_box(cx, cy + 3, 5.5, 6), 200, 340, fill=c, width=line)
    elif kind == "closed":
        draw.arc(_box(cx, cy - 2, 5.5, 5), 20, 160, fill=c, width=line)
    elif kind == "star":
        points = []
        for index in range(8):
            radius = 7.5 if index % 2 == 0 else 2.6
            angle = math.pi * index / 4
            points.append(((cx + radius * math.sin(angle)) * s, (cy - radius * math.cos(angle)) * s))
        draw.polygon(points, fill=c)
    elif kind == "wide":
        draw.ellipse(_box(cx, cy, 7, 7), outline=c, width=int(2 * s))
        draw.ellipse(_box(cx, cy, 2.8, 2.8), fill=c)
    else:
        x, y = cx + gaze[0], cy + gaze[1]
        draw.ellipse(_box(x, y, 4.6, 6.4), fill=c)
        draw.ellipse(_box(x - 1.3, y - 2.6, 1.7, 2.1), fill=0)
        if kind == "half":
            draw.rectangle(_box(x, y - 4.6, 6, 4.4), fill=0)
            draw.line(((x - 5.5) * s, y * s, (x + 5.5) * s, y * s), fill=c, width=int(2 * s))


def _draw_mouth(draw, kind: str, cx: float, cy: float) -> None:
    c, s = PRIMARY, SCALE
    if kind == "smile":
        draw.arc(_box(cx, cy - 2, 4.5, 4.5), 15, 165, fill=c, width=int(2.2 * s))
    elif kind == "flat":
        draw.rounded_rectangle(_box(cx, cy + 1, 4, 1.1), radius=s, fill=c)
    elif kind == "o":
        draw.ellipse(_box(cx, cy + 2, 3, 4), fill=c)
    elif kind == "yawn":
        draw.ellipse(_box(cx, cy + 2, 5, 6), outline=c, width=int(2.2 * s))
    else:                                        # singing: a "D" lying on its back, three sizes
        depth = {"sing1": 4, "sing2": 7, "sing3": 10}[kind]
        draw.chord(_box(cx, cy - 1, 6, depth), 0, 180, fill=c)


def _draw_note(draw, x: int, y: int, kind: int) -> None:
    c, s = PRIMARY, SCALE
    draw.ellipse(_box(x, y + 8, 2.6, 2.1), fill=c)
    draw.rectangle(((x + 1.2) * s, (y - 1) * s, (x + 2.6) * s, (y + 8) * s), fill=c)
    if kind:
        draw.ellipse(_box(x + 7, y + 7, 2.6, 2.1), fill=c)
        draw.rectangle(((x + 8.2) * s, (y - 2) * s, (x + 9.6) * s, (y + 7) * s), fill=c)
        draw.polygon([((x + 1.2) * s, (y - 1) * s), ((x + 9.6) * s, (y - 2) * s),
                      ((x + 9.6) * s, (y + 0.6) * s), ((x + 1.2) * s, (y + 1.6) * s)], fill=c)
    else:
        draw.line(((x + 2) * s, (y - 0.4) * s, (x + 5.4) * s, (y + 3) * s), fill=c, width=int(1.8 * s))


def _draw(pose: Pose):
    from PIL import Image, ImageDraw

    s = SCALE
    big = Image.new("L", (WIDTH * s, HEIGHT * s), 0)
    draw = ImageDraw.Draw(big)
    x, y = pose.dx, pose.dy
    for left in (28, 39):                        # the two yellow knobs
        draw.rounded_rectangle(((left + x) * s, (7 + y) * s, (left + 11 + x) * s, (24 + y) * s),
                               radius=4 * s, fill=SECONDARY, outline=PRIMARY, width=int(1.8 * s))
    draw.rounded_rectangle(((6 + x) * s, (17 + y) * s, (64 + x) * s, (60 + y) * s),
                           radius=16 * s, fill=0, outline=PRIMARY, width=int(2.2 * s))
    for cheek in (15.5, 54.5):
        draw.ellipse(_box(cheek + x, 43 + y, 4.2, 2.8), fill=SECONDARY)
    _draw_eye(draw, pose.eyes[0], EYE_LEFT + x, EYE_Y + y, pose.gaze)
    _draw_eye(draw, pose.eyes[1], EYE_RIGHT + x, EYE_Y + y, pose.gaze)
    _draw_mouth(draw, pose.mouth, FACE_X + x, MOUTH_Y + y)
    if pose.tilt:
        big = big.rotate(-pose.tilt, resample=Image.NEAREST, center=(35 * s, 58 * s))
        draw = ImageDraw.Draw(big)
    for note_x, note_y, kind in pose.notes:
        _draw_note(draw, note_x, note_y, kind)
    for mark_x, mark_y, size in pose.sleep_marks:
        points = [(mark_x, mark_y), (mark_x + size, mark_y), (mark_x, mark_y + size), (mark_x + size, mark_y + size)]
        draw.line([(px * s, py * s) for px, py in points], fill=PRIMARY, width=int(1.8 * s), joint="curve")
    return big.reduce(s)


_pictures: OrderedDict[Pose, object] = OrderedDict()
MAX_PICTURES = 160                               # 6.4 kB each


def picture(pose: Pose):
    cached = _pictures.get(pose)
    if cached is None:
        cached = _pictures[pose] = _draw(pose)
        while len(_pictures) > MAX_PICTURES:
            _pictures.popitem(last=False)
    else:
        _pictures.move_to_end(pose)
    return cached

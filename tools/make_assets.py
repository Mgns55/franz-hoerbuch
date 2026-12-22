"""Build the pictures and fonts Franz ships with (run on a computer, not on the Pi).

    pip install opencv-python-headless fonttools pillow numpy
    python3 tools/make_assets.py [--fonts <folder with the source fonts>]

Artwork (in the repo, design/franz/): franz-stimmungen.png (12 mood cards),
franz-splash.png (logo on cream), franz-app-icon.png (full-bleed square),
franz-standby.webp (animation for the web page when nothing plays).
See tools/franz_art.py for how they are cut out and turned into OLED pictures.

Fonts (only needed with --fonts; from github.com/google/fonts, SIL Open Font License):
  Andika-Bold.ttf, Andika-Regular.ttf   ofl/andika        (copied unchanged: "Andika" is a reserved name)
  JetBrainsMono[wght].ttf               ofl/jetbrainsmono (instanced at 600, cut down to what the clock needs)
  OFL-andika.txt, OFL-jetbrainsmono.txt the licence files from the same folders

Made here:
  abs_kids_player/assets/franz/<mood>.png, <mood>-dark.png, logo.png, logo-dark.png,
                                standby.webp, splash-<w>x<h>.png              web
  abs_kids_player/assets/oled/franz-<mood>.png, logo.png, splash-*.bin                OLED
  abs_kids_player/assets/icon-*.png, apple-touch-icon.png, favicon-64.png              app icons
  docs/assets/franz/logo.png, logo-dark.png, <mood>.png, social-preview.png           README and guides
"""

from __future__ import annotations

import argparse
import shutil
import sys
import zlib
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from PIL import Image, ImageDraw  # noqa: E402

import franz_art  # noqa: E402

ASSETS = ROOT / "abs_kids_player" / "assets"
DESIGN = ROOT / "design" / "franz"


def build_fonts(source: Path) -> None:
    from fontTools.subset import Options, Subsetter
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    target = ASSETS / "fonts"
    target.mkdir(parents=True, exist_ok=True)
    for name in ("Andika-Bold.ttf", "Andika-Regular.ttf", "OFL-andika.txt", "OFL-jetbrainsmono.txt"):
        shutil.copyfile(source / name, target / name)
    mono = TTFont(source / "JetBrainsMono[wght].ttf")
    instantiateVariableFont(mono, {"wght": 600}, inplace=True)
    options = Options()
    options.name_IDs = ["*"]
    subsetter = Subsetter(options)
    subsetter.populate(text="0123456789:-–+%/ .,KkAaPpMm")
    subsetter.subset(mono)
    mono.save(target / "JetBrainsMono-SemiBold.ttf")


def save_web(picture: Image.Image, path: Path) -> None:
    """256 colours with transparency: a quarter of the size, no visible difference."""
    picture.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG).save(path, optimize=True)


def build_franz() -> None:
    web = ASSETS / "franz"
    oled = ASSETS / "oled"
    web.mkdir(parents=True, exist_ok=True)
    oled.mkdir(parents=True, exist_ok=True)
    for name, picture in franz_art.moods(DESIGN / "franz-stimmungen.png").items():
        save_web(picture, web / f"{name}.png")
        save_web(franz_art.dark_variant(picture), web / f"{name}-dark.png")
        franz_art.oled_face(picture).save(oled / f"franz-{name}.png")
    logo = franz_art.logo(DESIGN / "franz-splash.png")
    height = 132
    web_logo = logo.resize((round(logo.width * height / logo.height), height), Image.LANCZOS)
    save_web(web_logo, web / "logo.png")
    save_web(franz_art.dark_variant(logo).resize(web_logo.size, Image.LANCZOS), web / "logo-dark.png")
    oled_height = 56
    oled_width = round(logo.width * oled_height / logo.height)
    franz_art.to_oled(logo, oled_width, oled_height).save(oled / "logo.png")


def build_icons() -> None:
    rounded, bleed, maskable = franz_art.app_icon(DESIGN / "franz-app-icon.png")
    rounded.resize((512, 512), Image.LANCZOS).save(ASSETS / "icon-512.png", optimize=True)
    rounded.resize((192, 192), Image.LANCZOS).save(ASSETS / "icon-192.png", optimize=True)
    rounded.resize((64, 64), Image.LANCZOS).save(ASSETS / "favicon-64.png", optimize=True)
    bleed.resize((180, 180), Image.LANCZOS).save(ASSETS / "apple-touch-icon.png", optimize=True)
    maskable.resize((512, 512), Image.LANCZOS).save(ASSETS / "icon-maskable-512.png", optimize=True)


# iPhone start screens of the installed web app (portrait, device pixels)
SPLASH_SIZES = ((1170, 2532), (1179, 2556), (1290, 2796), (1206, 2622), (1320, 2868), (1125, 2436), (1242, 2688),
                (828, 1792), (750, 1334), (1242, 2208))


def build_web_extras() -> None:
    web = ASSETS / "franz"
    for width, height in SPLASH_SIZES:
        screen = franz_art.splash_screen(DESIGN / "franz-splash.png", width, height)
        screen.quantize(256, method=Image.Quantize.MEDIANCUT).save(web / f"splash-{width}x{height}.png", optimize=True)
    shutil.copyfile(DESIGN / "franz-standby.webp", web / "standby.webp")


def build_splash() -> None:
    """The boot splash is drawn by the same code as the running player, then packed for the panel."""
    from abs_kids_player import appliance_io, oled_art
    from abs_kids_player.rotary_ui import SplashFrame

    display = object.__new__(appliance_io.Sh1122Display)
    display.image = Image.new("L", (256, 64), 0)
    display.draw = ImageDraw.Draw(display.image)
    display.battery = None
    display.flush = lambda: None
    oled_art._faces.clear()
    for name, badge in (("franz", ""), ("franzpro", "PRO")):
        with patch.object(oled_art, "product_badge", return_value=badge):
            display._last_frame = None
            display.show(SplashFrame("chapter"))
        packed = appliance_io.pack_sh1122(display.image)
        (ASSETS / "oled" / f"splash-{name}.bin").write_bytes(zlib.compress(bytes(packed), 9))
        display.image.save(ASSETS / "oled" / f"splash-{name}.png")


DOCS = ROOT / "docs" / "assets" / "franz"
CREAM = (252, 247, 241)
AUBERGINE = (65, 13, 80)


def build_docs() -> None:
    """Logo (light and dark mode), the 12 moods and the GitHub social preview for the README and guides."""
    from PIL import ImageFont

    DOCS.mkdir(parents=True, exist_ok=True)
    logo = franz_art.logo(DESIGN / "franz-splash.png")
    height = 264
    big = logo.resize((round(logo.width * height / logo.height), height), Image.LANCZOS)
    save_web(big, DOCS / "logo.png")
    save_web(franz_art.dark_variant(logo).resize(big.size, Image.LANCZOS), DOCS / "logo-dark.png")
    moods = franz_art.moods(DESIGN / "franz-stimmungen.png")
    for name, picture in moods.items():
        save_web(picture, DOCS / f"{name}.png")

    # 1280 x 640, what GitHub shows when the repository link is shared
    card = Image.new("RGBA", (1280, 640), CREAM + (255,))
    width = 760
    hero = logo.resize((width, round(logo.height * width / logo.width)), Image.LANCZOS)
    card.alpha_composite(hero, ((1280 - width) // 2, 120))
    font = ImageFont.truetype(str(ASSETS / "fonts" / "Andika-Bold.ttf"), 40)
    line = "Der Hörbuch-Player für Kinder · Audiobookshelf"
    draw = ImageDraw.Draw(card)
    draw.text((640, 120 + hero.height + 52), line, font=font, fill=AUBERGINE, anchor="mm")
    row = ["play", "listen", "excited", "sleep", "surprised"]
    size = 120
    gap = 36
    left = (1280 - len(row) * size - (len(row) - 1) * gap) // 2
    for index, name in enumerate(row):
        face = moods[name].resize((size, round(moods[name].height * size / moods[name].width)), Image.LANCZOS)
        card.alpha_composite(face, (left + index * (size + gap), 640 - face.height - 40))
    card.convert("RGB").save(DOCS / "social-preview.png", optimize=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fonts", type=Path, help="folder with the source fonts (skip to keep the shipped ones)")
    arguments = parser.parse_args()
    if arguments.fonts:
        build_fonts(arguments.fonts)
    build_franz()
    build_icons()
    build_web_extras()
    build_splash()
    build_docs()
    print("assets written to", ASSETS, "and", DOCS)


if __name__ == "__main__":
    main()

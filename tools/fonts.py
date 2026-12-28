"""Build the self-hosted web fonts (woff2) and static TTFs used for image rendering.

Sources (SIL Open Font License 1.1) live in media/src/fonts/ and come from the
@fontsource-variable/fraunces and @fontsource-variable/inter npm packages.

Run once (or whenever the subset changes):
    .venv/Scripts/python.exe tools/fonts.py
"""
from pathlib import Path
import io
import shutil

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "media" / "src" / "fonts"
OUT = ROOT / "assets" / "fonts"
TTF = ROOT / "media" / "build" / "ttf"

# Latin + the typographic punctuation the site actually uses.
UNICODES = (
    list(range(0x20, 0x7F)) + list(range(0xA0, 0x100)) +
    [0x131, 0x152, 0x153, 0x2C6, 0x2DA, 0x2DC, 0x2009, 0x200A, 0x2013, 0x2014,
     0x2018, 0x2019, 0x201A, 0x201C, 0x201D, 0x201E, 0x2020, 0x2021, 0x2022,
     0x2026, 0x2030, 0x2032, 0x2033, 0x2039, 0x203A, 0x2044, 0x20AC, 0x2122,
     0x2190, 0x2191, 0x2192, 0x2193, 0x2197, 0x2212, 0x2715]
)
FEATURES = ["kern", "liga", "calt", "ccmp", "locl", "mark", "mkmk", "case", "lnum", "pnum", "tnum", "onum"]


def do_subset(font: TTFont) -> TTFont:
    opts = subset.Options()
    opts.layout_features = FEATURES
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    opts.notdef_outline = True
    opts.hinting = False
    opts.desubroutinize = True
    s = subset.Subsetter(options=opts)
    s.populate(unicodes=UNICODES)
    s.subset(font)
    return font


def web(src_name: str, out_name: str, limits: dict) -> None:
    font = TTFont(SRC / src_name)
    font = instancer.instantiateVariableFont(font, limits)
    buf = io.BytesIO()
    font.flavor = None
    font.save(buf)
    buf.seek(0)
    font = do_subset(TTFont(buf))
    font.flavor = "woff2"
    out = OUT / out_name
    font.save(out)
    print(f"{out_name:34s} {out.stat().st_size/1024:6.1f} KB")


def static(src_name: str, out_name: str, location: dict) -> None:
    font = TTFont(SRC / src_name)
    font = instancer.instantiateVariableFont(font, location)
    font.flavor = None
    TTF.mkdir(parents=True, exist_ok=True)
    font.save(TTF / out_name)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    # Headings: Fraunces with a fixed "soft" look, no wonky letters.
    web("fraunces-latin-full-normal.woff2", "fraunces-var.woff2",
        {"wght": (350, 500, 650), "opsz": 48, "SOFT": 50, "WONK": 0})
    web("fraunces-latin-full-italic.woff2", "fraunces-italic.woff2",
        {"wght": 400, "opsz": 48, "SOFT": 50, "WONK": 0})
    # Body: Inter.
    web("inter-latin-wght-normal.woff2", "inter-var.woff2", {"wght": (350, 400, 700)})
    web("inter-latin-wght-italic.woff2", "inter-italic-var.woff2", {"wght": (350, 400, 600)})
    for lic in ("OFL-Fraunces.txt", "OFL-Inter.txt"):
        shutil.copy(SRC / lic, OUT / lic)
    # Static TTFs for Pillow (Pinterest / social images).
    static("fraunces-latin-full-normal.woff2", "Fraunces-Display.ttf",
           {"wght": 480, "opsz": 144, "SOFT": 50, "WONK": 0})
    static("fraunces-latin-full-italic.woff2", "Fraunces-DisplayItalic.ttf",
           {"wght": 400, "opsz": 144, "SOFT": 50, "WONK": 0})
    static("inter-latin-wght-normal.woff2", "Inter-Medium.ttf", {"wght": 500})
    static("inter-latin-wght-normal.woff2", "Inter-SemiBold.ttf", {"wght": 620})
    print("static TTFs ->", TTF)


if __name__ == "__main__":
    main()

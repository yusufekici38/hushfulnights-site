"""Media pipeline for hushfulnights.com.

Images are frames from our own Hushful renders, plus a few free-licence stock photos
(Pexels) for rooms our renders do not show: bedrooms, reading corners, gifts, tea.
Stock originals live in media/src/stock/; sources and licence are in media/CREDITS.md.

    .venv/Scripts/python.exe tools/media.py            # everything (cached)
    .venv/Scripts/python.exe tools/media.py stills     # only stills
    .venv/Scripts/python.exe tools/media.py pins       # only Pinterest images
    .venv/Scripts/python.exe tools/media.py hero       # only the hero loop
    .venv/Scripts/python.exe tools/media.py icons      # favicons + grain

Outputs go to assets/ (copied into dist/ by build.py) and a manifest at
data/images.json that the templates use for width/height/srcset.
Requires ffmpeg on PATH and Pillow with AVIF + WebP support.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT.parent                         # "ek işler"
ASSETS = ROOT / "assets"
IMG_OUT = ASSETS / "img"
PIN_OUT = ASSETS / "pins"
VID_OUT = ASSETS / "video"
STATIC = ASSETS / "static"                 # copied to the site root
BUILD = ROOT / "media" / "build"
TTF = BUILD / "ttf"
MANIFEST = ROOT / "data" / "images.json"

U = WORK / "uyku_kanali" / "videolar"
CLIP = Path("C:/Users/yusuf/clip_is")
KARE = WORK / "amazon_affiliate" / "kareler"
STOCK = ROOT / "media" / "src" / "stock"
PIN_KIT = ROOT / "pins"                    # all pin variants, outside dist/ (uploaded by hand)

# Free-licence stock photos (Pexels licence: free for commercial use, modification
# allowed, attribution not required). Never product photos, never Amazon images.
#   file: (title, photographer, page url)
CREDITS = {
    "pexels-11165819.jpg": ("Box with Red Ribbon", "hasan kurt", "https://www.pexels.com/photo/box-with-red-ribbon-11165819/"),
    "pexels-10648964.jpg": ("Gift with a Red Ribbon", "hasan kurt", "https://www.pexels.com/photo/gift-with-a-red-ribbon-10648964/"),
    "pexels-20065927.jpg": ("A Gift Box with a Red Ribbon and Burning Heart Shaped Candles", "Yana Leonenko", "https://www.pexels.com/photo/a-gift-box-with-a-red-ribbon-and-burning-heart-shaped-candles-20065927/"),
    "pexels-6798340.jpg": ("Rose Petals and Candle with a Card with a Heart Drawn on it", "Roman Odintsov", "https://www.pexels.com/photo/rose-petals-and-candle-with-a-card-with-a-heart-drawn-on-it-6798340/"),
    "pexels-37607963.jpg": ("Cozy Reading Corner with Vintage Armchair in Lviv", "Denys Novikov", "https://www.pexels.com/photo/cozy-reading-corner-with-vintage-armchair-in-lviv-37607963/"),
    "pexels-38171249.jpg": ("Cozy Armchair in Sunlit Living Room Corner", "M. Omar", "https://www.pexels.com/photo/cozy-armchair-in-sunlit-living-room-corner-38171249/"),
    "pexels-31567419.jpg": ("Minimalist Bedroom with Adjustable Lamp", "Markus Winkler", "https://www.pexels.com/photo/minimalist-bedroom-with-adjustable-lamp-31567419/"),
    "pexels-28500445.jpg": ("Cozy Bedroom Night Scene with Table Lamp", "Hoài Nam", "https://www.pexels.com/photo/cozy-bedroom-night-scene-with-table-lamp-28500445/"),
    "pexels-34036477.jpg": ("Cozy Bedroom Lamp Casting Warm Glow", "ZBA Banner", "https://www.pexels.com/photo/cozy-bedroom-lamp-casting-warm-glow-34036477/"),
    "pexels-36419031.jpg": ("Cozy Tea and Candlelit Evening Reading Setup", "şule", "https://www.pexels.com/photo/cozy-tea-and-candlelit-evening-reading-setup-36419031/"),
    "pexels-29677266.jpg": ("Cozy Tea Setting with Candlelight and Rainy Window", "blogrosse", "https://www.pexels.com/photo/cozy-tea-setting-with-candlelight-and-rainy-window-29677266/"),
    "pexels-6862113.jpg": ("A Book and a Lamp on a Bedside Table", "cottonbro studio", "https://www.pexels.com/photo/a-book-and-a-lamp-on-a-bedside-table-6862113/"),
    "pexels-5968800.jpg": ("Black Lamp Beside a Bed", "LZ Jian", "https://www.pexels.com/photo/black-lamp-beside-a-bed-5968800/"),
    # added 29.12.2026 for the hotel bedroom, Galentine's and always-cold guides
    "pexels-2736388.jpg": ("White Bed Sheet Set", "Engin Akyurt", "https://www.pexels.com/photo/white-bed-sheet-set-2736388/"),
    "pexels-14690432.jpg": ("Delicious Breakfast on Bed", "Consuelo Borroni", "https://www.pexels.com/photo/delicious-breakfast-on-bed-14690432/"),
    "pexels-13316618.jpg": ("White Bed in the Bedroom", "Claudia Schmalz", "https://www.pexels.com/photo/white-bed-in-the-bedroom-13316618/"),
    "pexels-18071824.jpg": ("Breakfast on Bed", "Jaycee300s", "https://www.pexels.com/photo/breakfast-on-bed-18071824/"),
    "pexels-4231477.jpg": ("Person Wearing Gray and White Socks Near Brown Fireplace", "Taryn Elliott", "https://www.pexels.com/photo/person-wearing-gray-and-white-socks-near-brown-fireplace-4231477/"),
    "pexels-1866761.jpg": ("Person Holding Coffee Filled Mug", "Lisa Fotios", "https://www.pexels.com/photo/person-holding-coffee-filled-mug-1866761/"),
    "pexels-36077575.jpg": ("Cozy Winter Gathering with Hot Chocolate", "Nada Mohamed", "https://www.pexels.com/photo/cozy-winter-gathering-with-hot-chocolate-36077575/"),
    "pexels-36126001.jpg": ("Festive Craft Night Table Decor with Pink Roses", "Jilly Noble", "https://www.pexels.com/photo/festive-craft-night-table-decor-with-pink-roses-36126001/"),
    "pexels-36126007.jpg": ("Creative Galentine's Craft Night with Pink Roses", "Jilly Noble", "https://www.pexels.com/photo/creative-galentine-s-craft-night-with-pink-roses-36126007/"),
    "pexels-6668297.jpg": ("Pillows and Blankets in Indoor Tent", "cottonbro studio", "https://www.pexels.com/photo/pillows-and-blankets-in-indoor-tent-6668297/"),
}

# Site images cut from stock photos (16:9). key: (file, focal x, focal y, zoom)
STOCK_STILLS = {
    "gift-red-ribbon":   ("pexels-11165819.jpg", 0.40, 0.50, 1.0),
    "nook-armchair":     ("pexels-38171249.jpg", 0.50, 0.42, 1.0),
    "bedroom-lamp":      ("pexels-31567419.jpg", 0.55, 0.55, 1.0),
    "bedroom-night":     ("pexels-28500445.jpg", 0.55, 0.45, 1.0),
    "tea-candles":       ("pexels-36419031.jpg", 0.50, 0.62, 1.0),
    "hotel-bed":         ("pexels-2736388.jpg", 0.42, 0.50, 1.0),
    "galentine-table":   ("pexels-36126001.jpg", 0.55, 0.40, 1.0),
    "socks-fire":        ("pexels-4231477.jpg", 0.50, 0.57, 1.0),
}

SOURCES = {
    "fire": U / "01_somine" / "somine_master_10dk.mp4",
    "train": U / "02_yagmurlu_tren" / "tren_master_10dk.mp4",
    "cabin": CLIP / "hushful_kulube" / "onizleme_1dk.mp4",
    "bus": CLIP / "hushful_otobus" / "otobus_master_10dk.mp4",
    "flight": CLIP / "hushful_ucak" / "ucak_master_10dk.mp4",
}

# key: (source, second, crop as fractions x0, y0, x1, y1 or None for full frame)
STILLS = {
    "train-wide":       ("train", 40, None),
    "train-lamp":       ("train", 40, (0.30, 0.38, 0.92, 1.00)),
    "cabin-wide":       ("cabin", 20, None),
    "cabin-sill":       ("cabin", 20, (0.18, 0.30, 0.86, 0.98)),
    "fireplace-wide":   ("fire", 40, None),
    "fireplace-flames": ("fire", 40, (0.28, 0.40, 0.72, 0.84)),
    "bus-wide":         ("bus", 40, None),
    "bus-bokeh":        ("bus", 40, (0.00, 0.08, 0.64, 0.72)),
    "flight-wide":      ("flight", 20, None),
    "flight-glow":      ("flight", 20, (0.20, 0.12, 0.90, 0.82)),
}
WIDTHS = [480, 800, 1200, 1600]

INK = (236, 230, 218)
AMBER = (242, 183, 102)
NIGHT = (8, 11, 22)


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def frame(src_key: str, second: float) -> Image.Image:
    out = BUILD / "frames" / f"{src_key}_{second}.png"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        run(["ffmpeg", "-v", "error", "-y", "-ss", str(second), "-i", str(SOURCES[src_key]),
             "-frames:v", "1", str(out)])
    return Image.open(out).convert("RGB")


def save_variants(im: Image.Image, key: str, widths=WIDTHS, folder: Path = IMG_OUT) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    w0, h0 = im.size
    made = []
    for w in widths:
        # never upscale beyond 1200 px; small crops are upscaled to 1200 at most
        if w > max(w0 * 1.02, 1200) and made:
            continue
        w = min(w, max(w0, 1200))
        h = round(h0 * w / w0)
        r = im.resize((w, h), Image.LANCZOS)
        r.save(folder / f"{key}-{w}.avif", "AVIF", quality=58, speed=4)
        r.save(folder / f"{key}-{w}.webp", "WEBP", quality=80, method=6)
        r.save(folder / f"{key}-{w}.jpg", "JPEG", quality=84, optimize=True, progressive=True)
        made.append(w)
    return {"widths": made, "width": w0, "height": h0, "ratio": round(h0 / w0, 5)}


def triptych() -> Image.Image:
    W, H, gap = 1920, 1080, 10
    sw = (W - 2 * gap) // 3
    out = Image.new("RGB", (W, H), NIGHT)
    parts = [("fire", 40, 0.50), ("train", 40, 0.74), ("cabin", 20, 0.70)]
    for i, (k, t, cx) in enumerate(parts):
        f = frame(k, t)
        fw = sw  # same scale, 1080 tall source
        x0 = int(min(max(cx * f.width - fw / 2, 0), f.width - fw))
        out.paste(f.crop((x0, 0, x0 + fw, H)), (i * (sw + gap), 0))
    return out


def cover(im: Image.Image, W: int, H: int, cx=0.5, cy=0.5, zoom=1.0, resize=True) -> Image.Image:
    """Largest W:H crop around the focal point (cx, cy), optionally zoomed in, then resized."""
    iw, ih = im.size
    ar = W / H
    if iw / ih > ar:
        ch, cw = ih, ih * ar
    else:
        cw, ch = iw, iw / ar
    cw, ch = cw / zoom, ch / zoom
    x0 = min(max(cx * iw - cw / 2, 0), iw - cw)
    y0 = min(max(cy * ih - ch / 2, 0), ih - ch)
    out = im.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch)))
    return out.resize((W, H), Image.LANCZOS) if resize else out


def do_stills(manifest: dict) -> None:
    for key, (src, t, crop) in STILLS.items():
        f = frame(src, t)
        if crop:
            x0, y0, x1, y1 = crop
            f = f.crop((round(x0 * f.width), round(y0 * f.height), round(x1 * f.width), round(y1 * f.height)))
            # force exact 16:9
            w = f.width
            f = f.crop((0, 0, w, round(w * 9 / 16)))
        manifest[key] = save_variants(f, key)
        print("still", key, f.size, manifest[key]["widths"])
    manifest["triptych"] = save_variants(triptych(), "triptych")
    print("still triptych")
    for key, (fname, cx, cy, zoom) in STOCK_STILLS.items():
        im = Image.open(STOCK / fname).convert("RGB")
        w = min(im.width, round(im.height * 16 / 9))
        f = cover(im, w, round(w * 9 / 16), cx, cy, zoom, resize=False)
        manifest[key] = save_variants(f, key)
        title, by, url = CREDITS[fname]
        manifest[key]["credit"] = {"by": by, "source": "Pexels", "url": url, "title": title}
        print("stock", key, f.size, manifest[key]["widths"])


# ---------------------------------------------------------------- pins
def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(TTF / name), size)


def balanced(draw, text, fnt, max_w):
    """Wrap into the fewest lines that fit, then balance line widths (no orphans)."""
    words = text.split()
    greedy = wrap(draw, text, fnt, max_w)
    n = len(greedy)
    if n <= 1:
        return greedy
    best, best_score = greedy, None
    import itertools
    for cuts in itertools.combinations(range(1, len(words)), n - 1):
        parts = [" ".join(words[a:b]) for a, b in zip((0,) + cuts, cuts + (len(words),))]
        widths = [draw.textlength(x, font=fnt) for x in parts]
        if max(widths) > max_w:
            continue
        score = max(widths) - min(widths)
        if best_score is None or score < best_score:
            best, best_score = parts, score
    return best


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def crescent(size: int, color=AMBER) -> Image.Image:
    s = size * 4
    m = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((0, 0, s - 1, s - 1), fill=255)
    off = s * 0.30
    d.ellipse((off, -s * 0.12, off + s * 0.92, s * 0.80), fill=0)
    m = m.resize((size, size), Image.LANCZOS)
    im = Image.new("RGBA", (size, size), color + (0,))
    im.putalpha(m)
    return im


FRAME_T = {"fire": 40, "train": 40, "cabin": 20, "bus": 40, "flight": 20}
ROSE = (222, 96, 112)
CREAM = (245, 238, 226)
NAVY_INK = (17, 23, 46)
PANEL = (12, 17, 34)


def stack_image(W=1000, H=1500) -> Image.Image:
    """Three of our own scenes stacked (fire, train, cabin) for the sleep-sounds guide."""
    im = Image.new("RGB", (W, H), NIGHT)
    bands = [("fire", 40, 0.5), ("train", 40, 0.62), ("cabin", 20, 0.55)]
    gap = 8
    bh = (H - 2 * gap) // 3
    for i, (k, t, cx) in enumerate(bands):
        im.paste(cover(frame(k, t), W, bh, cx, 0.5), (0, i * (bh + gap)))
    return im


def pin_source(spec: str):
    """'stock:FILE@cx,cy,zoom' | 'frame:fire@cx,cy' | 'kare:trenV_a.jpg@cx,cy' | 'stack'."""
    head, _, focal = spec.partition("@")
    kind, _, name = head.partition(":")
    nums = [float(x) for x in focal.split(",")] if focal else []
    cx, cy, zoom = (nums + [0.5, 0.5, 1.0][len(nums):])[:3]
    if kind == "stock":
        im = Image.open(STOCK / name).convert("RGB")
    elif kind == "frame":
        im = frame(name, FRAME_T[name])
    elif kind == "kare":
        im = Image.open(KARE / name).convert("RGB")
    elif kind == "stack":
        im = stack_image()
    else:
        raise ValueError(f"unknown pin image spec {spec}")
    return im, cx, cy, zoom


def fit_title(d, text, max_w, start, min_size, max_lines):
    size = start
    while True:
        f = font("Fraunces-Display.ttf", size)
        lines = balanced(d, text, f, max_w)          # "~" ties two words together
        if len(lines) <= max_lines or size <= min_size:
            return f, [ln.replace("~", " ") for ln in lines]
        size -= 4


def brand_line(im, d, x, y, color, sub_color, url_color, center=False, W=1000):
    mark = crescent(30, url_color)
    bf = font("Inter-SemiBold.ttf", 23)
    brand, spacing = "HUSHFUL NIGHTS", 5
    bw = sum(d.textlength(c, font=bf) for c in brand) + spacing * (len(brand) - 1)
    if center:
        x = (W - (bw + 30 + 14)) / 2
    im.alpha_composite(mark, (int(x), int(y) - 2))
    cx = x + 30 + 14
    for c in brand:
        d.text((cx, y), c, font=bf, fill=color)
        cx += d.textlength(c, font=bf) + spacing
    uf = font("Inter-Medium.ttf", 24)
    line = "hushfulnights.com"
    note = "  \u00b7  guide with paid links"
    lw = d.textlength(line, font=uf) + d.textlength(note, font=uf)
    ux = (W - lw) / 2 if center else x
    d.text((ux, y + 42), line, font=uf, fill=url_color)
    d.text((ux + d.textlength(line, font=uf), y + 42), note, font=uf, fill=sub_color)


def render_pin(v: dict, title: str, sub: str, accent) -> Image.Image:
    W, H = 1000, 1500
    layout = v.get("layout", "panel-dark")
    src, cx, cy, zoom = pin_source(v["image"])
    canvas = Image.new("RGBA", (W, H), PANEL + (255,))
    d = ImageDraw.Draw(canvas)
    light = layout in ("panel-light", "top-light")
    fg = NAVY_INK if light else INK
    muted = (70, 74, 92) if light else (206, 199, 186)
    url_c = (150, 82, 22) if light else AMBER
    acc = accent
    M = 72
    tw = W - 2 * M
    tf, tlines = fit_title(d, title, tw, 104, 76, 3)
    sf = font("Inter-Medium.ttf", 38)
    slines = [ln.replace("~", " ") for ln in balanced(d, sub, sf, tw)] if sub else []
    lh, slh = int(tf.size * 1.06), 52
    text_h = 6 + 34 + len(tlines) * lh + (24 + len(slines) * slh if slines else 0)
    foot_h = 110
    if layout in ("panel-dark", "panel-light"):
        panel_h = 64 + text_h + 40 + foot_h
        ph = H - panel_h
        canvas.paste(cover(src, W, ph, cx, cy, zoom), (0, 0))
        d.rectangle((0, ph, W, H), fill=(CREAM if light else PANEL))
        y = ph + 64
    elif layout == "top-light":
        panel_h = 70 + text_h + 40 + foot_h
        d.rectangle((0, 0, W, panel_h), fill=CREAM)
        canvas.paste(cover(src, W, H - panel_h, cx, cy, zoom), (0, panel_h))
        y = 70
    else:  # full: photo full bleed, solid scrim behind the text block
        canvas.paste(cover(src, W, H, cx, cy, zoom), (0, 0))
        top = H - (text_h + 70 + foot_h + 40)
        scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(scrim)
        for yy in range(H):
            if yy < top - 320:
                a = 0.0
            elif yy < top:
                a = ((yy - (top - 320)) / 320) ** 1.4 * 0.9
            else:
                a = 0.9
            sd.line([(0, yy), (W, yy)], fill=PANEL + (int(255 * a),))
        canvas.alpha_composite(scrim)
        y = top + 30
    d = ImageDraw.Draw(canvas)
    d.rectangle((M, y, M + 84, y + 6), fill=acc)
    y += 6 + 34
    for ln in tlines:
        d.text((M, y), ln, font=tf, fill=fg)
        y += lh
    if slines:
        y += 24
        for ln in slines:
            d.text((M, y), ln, font=sf, fill=muted)
            y += slh
    fy = (panel_h - foot_h + 8) if layout == "top-light" else (H - foot_h + 8)
    brand_line(canvas, d, M, fy, fg, muted, url_c)
    return canvas.convert("RGB")


def pin_variants(slug: str, fm: dict) -> list[dict]:
    vs = fm.get("pins") or []
    if not vs:
        print("  (no pins: list in", slug, ")")
    return vs


def make_pins(slug: str, fm: dict) -> None:
    folder = PIN_KIT / (fm.get("pin_folder") or slug)
    accent = ROSE if fm.get("pin_accent") == "rose" else AMBER
    for i, v in enumerate(pin_variants(slug, fm)):
        letter = "abcdefgh"[i]
        title = v.get("title") or fm.get("pin_title") or fm["title"]
        sub = v.get("subtitle", fm.get("pin_subtitle", ""))
        sig = hashlib.sha1(json.dumps([v, title, sub, accent, 7]).encode()).hexdigest()[:10]
        out_kit = folder / f"{slug}-{letter}.jpg"
        stamp = BUILD / "pins" / f"{slug}-{letter}.sig"
        main = i == 0
        if out_kit.exists() and stamp.exists() and stamp.read_text() == sig and (
                not main or (PIN_OUT / f"{slug}.jpg").exists()):
            continue
        rgb = render_pin(v, title, sub, accent)
        folder.mkdir(parents=True, exist_ok=True)
        rgb.save(out_kit, "JPEG", quality=88, optimize=True, progressive=True)
        if main:  # the first variant is the guide's own Pinterest image
            PIN_OUT.mkdir(parents=True, exist_ok=True)
            rgb.save(PIN_OUT / f"{slug}.jpg", "JPEG", quality=86, optimize=True, progressive=True)
            for w in (500, 1000):
                r = rgb.resize((w, w * 3 // 2), Image.LANCZOS)
                r.save(PIN_OUT / f"{slug}-{w}.avif", "AVIF", quality=60, speed=4)
                r.save(PIN_OUT / f"{slug}-{w}.webp", "WEBP", quality=80, method=6)
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(sig)
        print("pin", slug, letter, v.get("layout"))


def read_front_matter(p: Path) -> dict:
    t = p.read_text(encoding="utf-8")
    if not t.startswith("---"):
        return {}
    return yaml.safe_load(t.split("---", 2)[1]) or {}


def do_pins() -> None:
    for p in sorted((ROOT / "content" / "guides").glob("*.md")):
        fm = read_front_matter(p)
        make_pins(fm.get("slug", p.stem), fm)


# ---------------------------------------------------------------- hero loop
def do_hero(manifest: dict) -> None:
    VID_OUT.mkdir(parents=True, exist_ok=True)
    src = SOURCES["train"]
    start, L, F = 62.0, 9.0, 1.5
    # seamless loop: last F seconds cross-fade into the first F seconds
    fc = (
        f"[0:v]trim=start={start}:duration={L + F},setpts=PTS-STARTPTS,scale=1280:720:flags=lanczos,"
        f"fps=24,format=yuva420p,split[a][b];"
        f"[a]trim=start=0:duration={L},setpts=PTS-STARTPTS[main];"
        f"[b]trim=start={L}:duration={F},setpts=PTS-STARTPTS,fade=t=out:st=0:d={F}:alpha=1[tail];"
        f"[main][tail]overlay=0:0:eof_action=pass,format=yuv420p[v]"
    )
    master = BUILD / "hero_loop.mkv"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-filter_complex", fc, "-map", "[v]", "-an",
         "-c:v", "ffv1", str(master)])
    run(["ffmpeg", "-v", "error", "-y", "-i", str(master), "-an", "-c:v", "libvpx-vp9", "-b:v", "0",
         "-crf", "40", "-row-mt", "1", "-deadline", "good", "-cpu-used", "2", "-pix_fmt", "yuv420p",
         str(VID_OUT / "hero-train.webm")])
    run(["ffmpeg", "-v", "error", "-y", "-i", str(master), "-an", "-c:v", "libx264", "-preset", "slow",
         "-crf", "27", "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
         str(VID_OUT / "hero-train.mp4")])
    # lighter loop for phones (chosen by site.js on small screens)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(master), "-an", "-vf", "scale=854:480:flags=lanczos",
         "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "42", "-row-mt", "1", "-deadline", "good", "-cpu-used", "2",
         "-pix_fmt", "yuv420p", str(VID_OUT / "hero-train-sm.webm")])
    run(["ffmpeg", "-v", "error", "-y", "-i", str(master), "-an", "-vf", "scale=854:480:flags=lanczos",
         "-c:v", "libx264", "-preset", "slow", "-crf", "28", "-profile:v", "high", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(VID_OUT / "hero-train-sm.mp4")])
    run(["ffmpeg", "-v", "error", "-y", "-i", str(master), "-frames:v", "1", str(BUILD / "hero_poster.png")])
    poster = Image.open(BUILD / "hero_poster.png").convert("RGB")
    manifest["hero-train"] = save_variants(poster, "hero-train", widths=[640, 960, 1280])
    # vertical version for phones (our POV render of the same sleeper cabin)
    vsrc = U.parent / "uretim" / "tren_dikey" / "video.mp4"
    vstart, vL = 6.0, 9.0
    fcv = (
        f"[0:v]trim=start={vstart}:duration={vL + F},setpts=PTS-STARTPTS,scale=540:960:flags=lanczos,"
        f"fps=24,format=yuva420p,split[a][b];"
        f"[a]trim=start=0:duration={vL},setpts=PTS-STARTPTS[main];"
        f"[b]trim=start={vL}:duration={F},setpts=PTS-STARTPTS,fade=t=out:st=0:d={F}:alpha=1[tail];"
        f"[main][tail]overlay=0:0:eof_action=pass,format=yuv420p[v]"
    )
    vmaster = BUILD / "hero_loop_v.mkv"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(vsrc), "-filter_complex", fcv, "-map", "[v]", "-an",
         "-c:v", "ffv1", str(vmaster)])
    run(["ffmpeg", "-v", "error", "-y", "-i", str(vmaster), "-an", "-c:v", "libvpx-vp9", "-b:v", "0",
         "-crf", "40", "-row-mt", "1", "-deadline", "good", "-cpu-used", "2", "-pix_fmt", "yuv420p",
         str(VID_OUT / "hero-train-v.webm")])
    run(["ffmpeg", "-v", "error", "-y", "-i", str(vmaster), "-an", "-c:v", "libx264", "-preset", "slow",
         "-crf", "27", "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
         str(VID_OUT / "hero-train-v.mp4")])
    # poster from the full-resolution source frame at the loop start
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(vstart), "-i", str(vsrc), "-frames:v", "1",
         str(BUILD / "hero_poster_v.png")])
    pv = Image.open(BUILD / "hero_poster_v.png").convert("RGB")
    manifest["hero-train-v"] = save_variants(pv, "hero-train-v", widths=[540, 720, 1080])
    for f in ("hero-train.webm", "hero-train.mp4", "hero-train-sm.webm", "hero-train-sm.mp4",
              "hero-train-v.webm", "hero-train-v.mp4"):
        print(f, round((VID_OUT / f).stat().st_size / 1024), "KB")


# ---------------------------------------------------------------- icons
def icon(size: int, maskable=False) -> Image.Image:
    S = size * 4
    bg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(bg)
    if maskable:
        d.rectangle((0, 0, S, S), fill=(11, 17, 36, 255))
        inner = 0.50
    else:
        d.rounded_rectangle((0, 0, S - 1, S - 1), radius=int(S * 0.22), fill=(11, 17, 36, 255))
        inner = 0.62
    cs = int(S * inner)
    m = crescent(cs)
    bg.alpha_composite(m, ((S - cs) // 2 - int(S * 0.02), (S - cs) // 2 + int(S * 0.02)))
    # small star
    r = S * 0.035
    cx, cy = S * (0.70 if not maskable else 0.66), S * (0.27 if not maskable else 0.31)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(247, 217, 164, 255))
    return bg.resize((size, size), Image.LANCZOS)


def do_icons() -> None:
    STATIC.mkdir(parents=True, exist_ok=True)
    icon(180).convert("RGB").save(STATIC / "apple-touch-icon.png")
    icon(192).save(STATIC / "icon-192.png")
    icon(512).save(STATIC / "icon-512.png")
    icon(512, maskable=True).save(STATIC / "icon-maskable-512.png")
    icon(48).save(STATIC / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    print("icons")


def main() -> None:
    what = set(sys.argv[1:]) or {"stills", "hero", "pins", "icons"}
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    if "stills" in what:
        do_stills(manifest)
    if "hero" in what:
        do_hero(manifest)
    if "icons" in what:
        do_icons()
    MANIFEST.write_text(json.dumps(manifest, indent=1))
    if "pins" in what:
        do_pins()


if __name__ == "__main__":
    main()

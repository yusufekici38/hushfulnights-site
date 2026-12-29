"""Inline SVG icons (original line drawings, 64x64 grid, stroke = currentColor).

Product "art" icons are drawn in a calm line style so product cards look
designed without using any product photos.
"""

# viewBox 0 0 64 64, stroke-width set by CSS (vector-effect keeps it even)
ART = {
    "mask": (
        '<path d="M6 31c0-8 7-12 15-12 4.5 0 7.5 2 11 2s6.5-2 11-2c8 0 15 4 15 12 0 7.5-5.5 12-13 12-5.5 0-9-4-13-4s-7.5 4-13 4C11.5 43 6 38.5 6 31Z"/>'
        '<ellipse cx="20.5" cy="30.5" rx="7.5" ry="5"/><ellipse cx="43.5" cy="30.5" rx="7.5" ry="5"/>'
        '<path d="M6 29H2M58 29h4" class="soft"/>'
        '<path d="M15 26.5c2-1.6 7-1.8 10 0M38 26.5c3-1.8 8-1.6 10 0" class="soft"/>'
    ),
    "earplugs": (
        '<rect x="13" y="17" width="14" height="30" rx="7" transform="rotate(-14 20 32)"/>'
        '<rect x="36" y="19" width="14" height="30" rx="7" transform="rotate(12 43 34)"/>'
        '<path d="M15.5 25.5l9-2.2M39.5 27.5l8.8 1.9" class="soft"/>'
        '<path d="M8 52h48" class="soft"/>'
    ),
    "fan": (
        '<ellipse cx="32" cy="26" rx="19" ry="7"/>'
        '<path d="M13 26v13c0 4.4 8.5 8 19 8s19-3.6 19-8V26"/>'
        '<ellipse cx="32" cy="26" rx="6" ry="2" class="soft"/>'
        '<path d="M19 33.5v6M25 35v6.5M32 35.5v7M39 35v6.5M45 33.5v6" class="soft"/>'
        '<path d="M55.5 30c2 2.6 2 6.4 0 9M59.5 27.5c3.3 4 3.3 10 0 14" class="soft"/>'
    ),
    "sunrise": (
        '<circle cx="32" cy="29" r="18"/>'
        '<path d="M22 50h20M27 47l-2 3M37 47l2 3"/>'
        '<path d="M22.5 33h19"/>'
        '<path d="M25.5 33a6.5 6.5 0 0 1 13 0" />'
        '<path d="M32 20.5v3M24.6 23.7l2 2M39.4 23.7l-2 2" class="soft"/>'
    ),
    "blanket": (
        '<rect x="8" y="17" width="44" height="30" rx="4.5"/>'
        '<path d="M22.7 17v30M37.3 17v30M8 27h44M8 37h44" class="soft"/>'
        '<path d="M52 21.5c4.5 0 6 3 6 7.5s-1.5 7.5-6 7.5"/>'
        '<path d="M12 51h40" class="soft"/>'
    ),
    "throw": (
        '<path d="M11 15h33a8 8 0 0 1 0 16H11Z"/>'
        '<path d="M15 31h29a8 8 0 0 1 0 16H15Z"/>'
        '<path d="M11 19H6M11 23H6M11 27H6M15 35h-5M15 39h-5M15 43h-5" class="soft"/>'
        '<path d="M44 21a2 2 0 0 1 0 4M44 37a2 2 0 0 1 0 4" class="soft"/>'
    ),
    "saltlamp": (
        '<path d="M22.5 45c-4.5-6-4-16.5 1.5-23.5C27 17.6 30 15 33 15c3.8 0 7.6 3.4 9.8 8.3 3 6.9 2.3 15.2-2.3 21.7Z"/>'
        '<path d="M19 45h26v5.5a1.5 1.5 0 0 1-1.5 1.5h-23a1.5 1.5 0 0 1-1.5-1.5Z"/>'
        '<path d="M28 26l3 5-2.5 6M36.5 23.5l-1.5 6 3 4" class="soft"/>'
        '<path d="M12 22l-4-2M10.5 31H6M52 22l4-2M53.5 31H58" class="soft"/>'
    ),
    "diffuser": (
        '<path d="M21.5 50h21l-2.6-15.5C38.8 27.6 35.6 23 32 23s-6.8 4.6-7.9 11.5Z"/>'
        '<path d="M18 50h28" />'
        '<path d="M26.5 40h11" class="soft"/>'
        '<path d="M31 19c-3.6-2.6-1.4-6.4.8-7.6M36 17c3-3.6.4-7.6-2.2-8.6M27 15.5c-2.6-1.4-2.8-4.4-.8-6" class="soft"/>'
    ),
    "necklight": (
        '<path d="M14 17c0 15.5 7.8 25 18 25s18-9.5 18-25"/>'
        '<circle cx="14" cy="14" r="3.2"/><circle cx="50" cy="14" r="3.2"/>'
        '<path d="M14 10.8C14 6 22 4 26 8M50 10.8C50 6 42 4 38 8" class="soft"/>'
        '<path d="M22 50h20M22 50c3.5-2.4 6.6-2.6 10 0 3.4-2.6 6.5-2.4 10 0" />'
        '<path d="M17 19l6 25M47 19l-6 25" class="beam"/>'
    ),
    "candles": (
        '<path d="M8 40h22v8.5a2.5 2.5 0 0 1-2.5 2.5h-17A2.5 2.5 0 0 1 8 48.5Z"/>'
        '<ellipse cx="19" cy="40" rx="11" ry="2.6" class="soft"/>'
        '<path d="M19 28.5c-3.2 3.6-3.6 7 0 8.6 3.6-1.6 3.2-5 0-8.6Z"/>'
        '<path d="M34 36h22v12.5a2.5 2.5 0 0 1-2.5 2.5h-17a2.5 2.5 0 0 1-2.5-2.5Z"/>'
        '<ellipse cx="45" cy="36" rx="11" ry="2.6" class="soft"/>'
        '<path d="M45 23.5c-3.4 3.8-3.8 7.4 0 9.1 3.8-1.7 3.4-5.3 0-9.1Z"/>'
        '<path d="M12 22l-2.5-2.5M26 22l2.5-2.5M45 16v-3.5" class="soft"/>'
    ),
    "sleepphones": (
        '<path d="M6 31c0-7.5 11.6-12.5 26-12.5S58 23.5 58 31s-11.6 12.5-26 12.5S6 38.5 6 31Z"/>'
        '<path d="M12 31c0-4.6 9-8 20-8s20 3.4 20 8-9 8-20 8-20-3.4-20-8Z" class="soft"/>'
        '<rect x="13.5" y="27" width="9" height="8" rx="3"/><rect x="41.5" y="27" width="9" height="8" rx="3"/>'
        '<path d="M60.5 25.5c1.6 3.6 1.6 7.4 0 11" class="soft"/>'
        '<path d="M27 52c1.7-2 3.3-2 5 0s3.3 2 5 0" class="soft"/>'
    ),
    "book": (
        '<path d="M32 19c-6.5-4.4-14.5-5.4-23-4.3v32.6c8.5-1.1 16.5-.1 23 4.3 6.5-4.4 14.5-5.4 23-4.3V14.7C46.5 13.6 38.5 14.6 32 19Z"/>'
        '<path d="M32 19v32.6"/>'
        '<path d="M15 22.5c4-.5 8 0 11.5 1.6M15 29c4-.5 8 0 11.5 1.6M15 35.5c4-.5 8 0 11.5 1.6M37.5 24.1C41 22.5 45 22 49 22.5M37.5 30.6C41 29 45 28.5 49 29" class="soft"/>'
    ),
    "popcorn": (
        '<path d="M17 27h30l-3.6 25.2a2.5 2.5 0 0 1-2.5 2.1H23.1a2.5 2.5 0 0 1-2.5-2.1Z"/>'
        '<path d="M27 27l1.2 27.3M37 27l-1.2 27.3" class="soft"/>'
        '<path d="M17 27c-2.6-2.2-1.4-6.6 2.2-6.6.4-4 5.6-5.6 8.4-2.6 1.6-4.2 7.6-4.8 9.6-.6 2.6-3.4 8.4-1.8 8.4 2.6 3.6.4 4.6 4.6 1.4 7.2"/>'
        '<path d="M23.5 22.5c1.2-1.4 3.2-1.6 4.6-.6M35 20.5c1.4-1 3.4-.8 4.4.6" class="soft"/>'
    ),
    "cards": (
        '<path d="M26 16h-8.5a3.5 3.5 0 0 0-3.5 3.5v31a3.5 3.5 0 0 0 3.5 3.5h19a3.5 3.5 0 0 0 3.5-3.5V50"/>'
        '<rect x="26" y="12" width="26" height="38" rx="3.5"/>'
        '<path d="M39 37c-5-3.4-7.5-6.2-7.5-9.1a3.9 3.9 0 0 1 7.5-1.5 3.9 3.9 0 0 1 7.5 1.5c0 2.9-2.5 5.7-7.5 9.1Z"/>'
        '<path d="M18.5 22v24" class="soft"/>'
    ),
    "journal": (
        '<rect x="15" y="9" width="34" height="44" rx="3.5"/>'
        '<path d="M21.5 9v44" class="soft"/>'
        '<path d="M35 38c-4.6-3-6.8-5.6-6.8-8.2a3.5 3.5 0 0 1 6.8-1.3 3.5 3.5 0 0 1 6.8 1.3c0 2.6-2.2 5.2-6.8 8.2Z"/>'
        '<path d="M28 45.5h14" class="soft"/>'
        '<path d="M42 53v5.5l2.5-2 2.5 2V53" class="soft"/>'
    ),
    # added 29.12.2026: hotel bedroom, Galentine's and always-cold guides
    "robe": (
        '<path d="M24 9 13 14 7 34l7 2.5 4-9V54h28V27.5l4 9 7-2.5-6-20-11-5-8 9Z"/>'
        '<path d="M24 9c0 9 2 18 7 26M40 9c0 9-2 18-7 26" class="soft"/>'
        '<path d="M18 34h28v4H18Z"/>'
        '<path d="M31 38l-3 16" class="soft"/>'
        '<path d="M33 38l-3.5 9M35 38l3 8.5"/>'
    ),
    "pillow": (
        '<path d="M9 14c7 2.4 9-1.5 23-1.5S48 16.4 55 14c-1.8 4.6-1.8 9.4 0 14-7-2.4-9 1.5-23 1.5S16 25.6 9 28c1.8-4.6 1.8-9.4 0-14Z"/>'
        '<path d="M9 34c7 2.4 9-1.5 23-1.5S48 36.4 55 34c-1.8 4.6-1.8 9.4 0 14-7-2.4-9 1.5-23 1.5S16 45.6 9 48c1.8-4.6 1.8-9.4 0-14Z"/>'
        '<path d="M18 21c4-1.6 9-2 14-2M18 41c4-1.6 9-2 14-2" class="soft"/>'
        '<path d="M12 55h40" class="soft"/>'
    ),
    "readingpillow": (
        '<path d="M19 37V21c0-7 6-11 13-11s13 4 13 11v16"/>'
        '<path d="M19 33c-7 0-11 4-11 9v6a4 4 0 0 0 4 4h40a4 4 0 0 0 4-4v-6c0-5-4-9-11-9"/>'
        '<path d="M19 37c3 3 7 4 13 4s10-1 13-4" class="soft"/>'
        '<path d="M8 44h11M45 44h11" class="soft"/>'
        '<path d="M25 19c1.6-2.6 4-3.8 7-3.8" class="soft"/>'
    ),
    "tray": (
        '<path d="M7 31h50"/>'
        '<path d="M9 31v-4M55 31v-4" />'
        '<path d="M13 31l5 21M51 31l-5 21M15.5 42h33" class="soft"/>'
        '<path d="M20 20h11v8a3 3 0 0 1-3 3h-5a3 3 0 0 1-3-3Z"/>'
        '<path d="M31 22.5h1.5a2.5 2.5 0 0 1 0 5H31" class="soft"/>'
        '<path d="M37 31c.5-4 4-6 8-6s7.5 2 8 6" />'
        '<path d="M24 16c-1.4-1.6 1.4-3 0-5M28 16c-1.4-1.6 1.4-3 0-5" class="soft"/>'
    ),
    "carafe": (
        '<path d="M28 22v8c-7.5 2.2-12 7.4-12 14.5C16 50.5 19.5 54 24 54h16c4.5 0 8-3.5 8-9.5 0-7.1-4.5-12.3-12-14.5v-8"/>'
        '<path d="M23 7h18l-2 15H25Z"/>'
        '<path d="M24.5 12h15" class="soft"/>'
        '<path d="M17.5 42h29" class="soft"/>'
        '<path d="M12 58h40" class="soft"/>'
    ),
    "mug": (
        '<path d="M15 24h27v19a9 9 0 0 1-9 9h-9a9 9 0 0 1-9-9Z"/>'
        '<path d="M42 28.5h3.5a5.5 5.5 0 0 1 0 11H42"/>'
        '<path d="M15 29.5h27" class="soft"/>'
        '<path d="M22 19c-2-2.6 2-4.6 0-8M28.5 19c-2-2.6 2-4.6 0-8M35 19c-2-2.6 2-4.6 0-8" class="soft"/>'
        '<path d="M11 57h35" class="soft"/>'
    ),
    "neckpillow": (
        '<path d="M14 28c0-10 8-17 18-17s18 7 18 17v12a7 7 0 0 1-14 0V29a4 4 0 0 0-8 0v11a7 7 0 0 1-14 0Z"/>'
        '<path d="M20 22c3-4.2 7.2-6 12-6" class="soft"/>'
        '<path d="M18 45v4M46 45v4" class="soft"/>'
        '<path d="M28 55h8" class="soft"/>'
    ),
    "smores": (
        '<path d="M15 43h34l-3 9H18Z"/>'
        '<ellipse cx="32" cy="43" rx="9" ry="2.2" class="soft"/>'
        '<path d="M32 39.5c-3-2.8-3-6 0-9 3 3 3 6.2 0 9Z"/>'
        '<path d="M14 19l14 14M50 19 36 33" class="soft"/>'
        '<rect x="7" y="11" width="9" height="9" rx="3"/>'
        '<rect x="48" y="11" width="9" height="9" rx="3"/>'
        '<path d="M10 57h44" class="soft"/>'
    ),
    "heatedthrow": (
        '<path d="M8 24h32a8 8 0 0 1 0 16H8Z"/>'
        '<path d="M12 40h28a8 8 0 0 1 0 16H12Z"/>'
        '<path d="M40 28a2 2 0 0 1 0 4M40 44a2 2 0 0 1 0 4" class="soft"/>'
        '<path d="M48 48c6 0 8-4 8-9v-5"/>'
        '<rect x="51" y="24" width="10" height="10" rx="2.5"/>'
        '<path d="M15 18c-1.6-2 1.6-3.6 0-6M24 18c-1.6-2 1.6-3.6 0-6M33 18c-1.6-2 1.6-3.6 0-6" class="soft"/>'
    ),
    "wearable": (
        '<path d="M23 17c-1-6 3.6-10 9-10s10 4 9 10"/>'
        '<path d="M23 17c-6 2-12 6-14 15l-3 14 8 2.5 4-13V56h28V35.5l4 13 8-2.5-3-14c-2-9-8-13-14-15"/>'
        '<path d="M23 17c1 5 4 7 9 7s8-2 9-7" class="soft"/>'
        '<path d="M24 41h16v8H24Z" class="soft"/>'
        '<path d="M29 24v7M35 24v7" class="soft"/>'
    ),
    "heatedpad": (
        '<path d="M6 36l9-11h43l-9 11Z"/>'
        '<path d="M6 36v6h43v-6M49 42l9-11v-6"/>'
        '<path d="M12.5 28.5h43M9.5 32h43" class="soft"/>'
        '<path d="M24 25l-7 11M36 25l-7 11M48 25l-7 11" class="soft"/>'
        '<path d="M22 19c-1.6-2 1.6-3.6 0-6M32 19c-1.6-2 1.6-3.6 0-6M42 19c-1.6-2 1.6-3.6 0-6" class="soft"/>'
        '<path d="M14 42c0 6-4 8-6 8"/>'
        '<rect x="2" y="48" width="10" height="9" rx="2.5"/>'
    ),
    # category icons
    "moon": (
        '<path d="M41 12.5A21 21 0 1 0 51.5 45 17.5 17.5 0 0 1 41 12.5Z"/>'
        '<path d="M50 14v6M47 17h6" class="soft"/><path d="M56.5 27v3.6M54.7 28.8h3.6" class="soft"/>'
    ),
    "home": (
        '<path d="M10 30 32 12l22 18"/><path d="M15.5 26v24h33V26"/>'
        '<rect x="27" y="35" width="10" height="15" rx="1.5"/>'
        '<path d="M42 21v-7h5v11" class="soft"/>'
        '<circle cx="32" cy="27.5" r="2.6" class="soft"/>'
    ),
    "train": (
        '<rect x="16" y="9" width="32" height="38" rx="9"/>'
        '<path d="M16 29h32" class="soft"/><rect x="21.5" y="15" width="21" height="10" rx="2.5" class="soft"/>'
        '<circle cx="24" cy="38" r="2.4"/><circle cx="40" cy="38" r="2.4"/>'
        '<path d="M22 47l-6 8M42 47l6 8M19 53h26" />'
    ),
    "gift": (
        '<rect x="11" y="25" width="42" height="9" rx="2"/>'
        '<path d="M14.5 34v17.5a2 2 0 0 0 2 2h31a2 2 0 0 0 2-2V34"/>'
        '<path d="M32 25v28.5" class="soft"/>'
        '<path d="M32 25c-3-6.5-12-10-13.5-5.5S25.5 25 32 25ZM32 25c3-6.5 12-10 13.5-5.5S38.5 25 32 25Z"/>'
    ),
}

# small UI icons, viewBox 0 0 24 24
UI = {
    "play": '<path d="M9 6.8v10.4a.8.8 0 0 0 1.2.7l8.3-5.2a.8.8 0 0 0 0-1.4l-8.3-5.2a.8.8 0 0 0-1.2.7Z" fill="currentColor" stroke="none"/>',
    "pause": '<path d="M8.5 6v12M15.5 6v12"/>',
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "arrow": '<path d="M5 12h13M13 7l5 5-5 5"/>',
    "external": '<path d="M9 7h8v8M17 7 7.5 16.5"/>',
    "info": '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5M12 7.6v.2"/>',
    "rss": '<path d="M6 11a7 7 0 0 1 7 7M6 5.5A12.5 12.5 0 0 1 18.5 18"/><circle cx="6.8" cy="17.2" r="1.3" fill="currentColor" stroke="none"/>',
    "youtube": '<rect x="3" y="6" width="18" height="12.5" rx="4"/><path d="M10.5 9.6v5.2l4.4-2.6Z" fill="currentColor" stroke="none"/>',
    "pin": '<path d="M7 4.5h10v15.5l-5-3.6-5 3.6Z"/>',
    "mail": '<rect x="3.5" y="6" width="17" height="12.5" rx="2.5"/><path d="m4.5 7.5 7.5 6 7.5-6"/>',
    "check": '<path d="m5.5 12.5 4 4 9-9"/>',
    "list": '<path d="M9 7h10M9 12h10M9 17h10"/><circle cx="5" cy="7" r=".9" fill="currentColor"/><circle cx="5" cy="12" r=".9" fill="currentColor"/><circle cx="5" cy="17" r=".9" fill="currentColor"/>',
}

# Brand crescent (computed outer circle c(15,17) r12 minus inner circle c(21.5,11) r10)
BRAND = (
    '<svg class="brand-mark" viewBox="0 0 32 32" width="30" height="30" aria-hidden="true" focusable="false">'
    '<path fill="currentColor" d="{d}"/>'
    '<circle cx="26.2" cy="5.6" r="1.35" fill="currentColor" opacity=".9"/>'
    '</svg>'
)


def crescent_path(c1=(15.0, 17.0), r1=12.0, c2=(21.5, 11.0), r2=10.0) -> str:
    import math
    (x1, y1), (x2, y2) = c1, c2
    dx, dy = x2 - x1, y2 - y1
    d = math.hypot(dx, dy)
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(r1 * r1 - a * a, 0))
    xm, ym = x1 + a * dx / d, y1 + a * dy / d
    p1 = (xm + h * dy / d, ym - h * dx / d)
    p2 = (xm - h * dy / d, ym + h * dx / d)
    f = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")
    # outer arc the long way (away from inner circle), inner arc back
    return (f"M{f(p1[0])} {f(p1[1])}A{f(r1)} {f(r1)} 0 1 0 {f(p2[0])} {f(p2[1])}"
            f"A{f(r2)} {f(r2)} 0 0 1 {f(p1[0])} {f(p1[1])}Z")


def brand_svg() -> str:
    return BRAND.format(d=crescent_path())


def art(name: str, cls: str = "art-icon") -> str:
    return (f'<svg class="{cls}" viewBox="0 0 64 64" aria-hidden="true" focusable="false" fill="none" '
            f'stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">{ART[name]}</svg>')


def ui(name: str, cls: str = "ui-icon") -> str:
    return (f'<svg class="{cls}" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false" '
            f'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-linejoin="round">{UI[name]}</svg>')

#!/usr/bin/env python3
"""Render one grayscale PNG per quote for the Kindle 4 (600x800 screen).

Layout (like a bedside literary clock): the time centred at the top, the quote
in the middle with the time phrase in bold, then author and title right-aligned
at the bottom.

Reads public/quotes.json (built by scripts/build_quotes.py) and writes
kindle/build/literaryclock/images/HHMM_N.png, N = 0, 1, 2... for each minute.
Quotes marked mature are skipped unless --mature is given. Minutes with no
quote get a short note under the time.

    python3 kindle/render.py                          # everything
    python3 kindle/render.py --only 0000 1502 --out /tmp/preview --no-rotate
"""
import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FONT_ROMAN = HERE / "fonts" / "Literata[opsz,wght].ttf"
FONT_ITALIC = HERE / "fonts" / "Literata-Italic[opsz,wght].ttf"

SCREEN_W, SCREEN_H = 600, 800   # Kindle 4, as the panel is addressed (portrait)
INK, SOFT, MUTED, PAPER = 0, 34, 85, 255

# Layout constants for the landscape (800x600) design.
L = dict(
    w=800, h=600,
    margin_x=56, top=34, bottom=40,
    time_size=27, time_gap=30,
    attr_size=25, attr_gap=30,
    min_size=17, max_size=40,
    line_height=1.28,
)
# Same design in portrait, for a Kindle standing upright.
P = dict(
    w=600, h=800,
    margin_x=44, top=36, bottom=44,
    time_size=27, time_gap=34,
    attr_size=23, attr_gap=30,
    min_size=16, max_size=44,
    line_height=1.28,
)

_font_cache: dict = {}


def font(size: int, weight=400, italic=False) -> ImageFont.FreeTypeFont:
    key = (size, weight, italic)
    if key not in _font_cache:
        f = ImageFont.truetype(str(FONT_ITALIC if italic else FONT_ROMAN), size)
        f.set_variation_by_axes([max(7, min(72, size * 0.75)), weight])
        _font_cache[key] = f
    return _font_cache[key]


def words_of(text: str, phrase: str):
    """Split text into words; each word is a list of (piece, bold) pieces.
    "\n" entries mark forced line breaks."""
    i = text.lower().find(phrase.lower()) if phrase else -1
    if i >= 0:
        runs = [(text[:i], False), (text[i:i + len(phrase)], True), (text[i + len(phrase):], False)]
    else:
        runs = [(text, False)]
    words, cur = [], []
    for piece, bold in runs:
        buf = ""
        for ch in piece:
            if ch in " \t\n":
                if buf:
                    cur.append((buf, bold)); buf = ""
                if cur:
                    words.append(cur); cur = []
                if ch == "\n":
                    words.append("\n")
            else:
                buf += ch
        if buf:
            cur.append((buf, bold))
    if cur:
        words.append(cur)
    return words


def layout(words, size, max_w, italic=False):
    """Greedy wrap. Returns lines, each a list of (x, piece, bold), or None if a word won't fit."""
    reg, bld = font(size, 400, italic), font(size, 700, italic)
    space = reg.getlength(" ")
    lines, line, x = [], [], 0.0
    for w in words:
        if w == "\n":
            lines.append(line); line, x = [], 0.0
            continue
        ww = sum((bld if b else reg).getlength(p) for p, b in w)
        if ww > max_w:
            return None
        start = x + (space if line else 0)
        if line and start + ww > max_w:
            lines.append(line); line, start = [], 0.0
        px = start
        for p, b in w:
            line.append((px, p, b))
            px += (bld if b else reg).getlength(p)
        x = px
    if line:
        lines.append(line)
    return lines


def clock_label(key):
    h, m = int(key[:2]), int(key[2:])
    return f"{h % 12 or 12}:{m:02d} {'a.m.' if h < 12 else 'p.m.'}"


def fit_line(text, size, weight, max_w, italic=False):
    """Largest size <= size at which text fits on one line."""
    while size > 10 and font(size, weight, italic).getlength(text) > max_w:
        size -= 1
    return font(size, weight, italic)


def render(key, text, phrase, author, title, path, c, rotate, note=False):
    img = Image.new("L", (c["w"], c["h"]), PAPER)
    d = ImageDraw.Draw(img)
    W, H, mx = c["w"], c["h"], c["margin_x"]
    max_w = W - 2 * mx

    # Time, centred at the top.
    tf = font(c["time_size"], 650)
    label = clock_label(key)
    d.text((W / 2, c["top"]), label, font=tf, fill=INK, anchor="mt")
    body_top = c["top"] + c["time_size"] + c["time_gap"]

    # Author, then title, right-aligned at the bottom.
    attr_lines = [a for a in (author, title) if a]
    ah = c["attr_size"] * 1.3
    body_bottom = H - c["bottom"] - (len(attr_lines) * ah + c["attr_gap"] if attr_lines else 0)
    y = H - c["bottom"] - len(attr_lines) * ah
    for a in attr_lines:
        f = fit_line(a, c["attr_size"], 400, max_w)
        d.text((W - mx, y + ah), a, font=f, fill=SOFT, anchor="rs")
        y += ah

    # Quote: largest size up to max_size that fits between the time and the attribution.
    words = words_of(text, phrase)
    avail = body_bottom - body_top
    best = None
    lo, hi = c["min_size"], c["max_size"]
    while lo <= hi:
        mid = (lo + hi) // 2
        lines = layout(words, mid, max_w, italic=note)
        if lines is not None and len(lines) * mid * c["line_height"] <= avail:
            best, lo = (mid, lines), mid + 1
        else:
            hi = mid - 1
    if best is None:  # very long quote: go below min_size rather than overflow
        size = c["min_size"]
        while size > 10:
            size -= 1
            lines = layout(words, size, max_w)
            if lines is not None and len(lines) * size * c["line_height"] <= avail:
                break
        best = (size, lines or [])
    size, lines = best
    lh = size * c["line_height"]
    y = body_top + (avail - len(lines) * lh) / 2
    for line in lines:
        for x, piece, bold in line:
            d.text((mx + x, y + lh * 0.8), piece, font=font(size, 700 if bold else 400, note),
                   fill=MUTED if note else INK, anchor="ls")
        y += lh

    # The Kindle 4 shows 16 gray levels; snap to them so text edges stay crisp.
    img = img.point(lambda v: round(v / 17) * 17)
    if rotate and (img.width, img.height) != (SCREEN_W, SCREEN_H):
        img = img.rotate(90 if rotate == "ccw" else -90, expand=True)
    img.save(path, optimize=True)


def render_minute(args):
    key, quotes, out, c, rotate = args
    if not quotes:
        render(key, "No book in the collection mentions this minute — yet.", "", "", "",
               out / f"{key}_0.png", c, rotate, note=True)
        return 1
    for n, (text, phrase, title, author, _nsfw) in enumerate(quotes):
        render(key, text, phrase, author, title, out / f"{key}_{n}.png", c, rotate)
    return len(quotes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "build" / "literaryclock" / "images"))
    ap.add_argument("--data", default=str(ROOT / "public" / "quotes.json"), help="quotes file to draw")
    ap.add_argument("--only", nargs="*", help="HHMM minutes to render")
    ap.add_argument("--first", action="store_true", help="only the first quote of each minute")
    ap.add_argument("--mature", action="store_true", help="include quotes marked mature")
    ap.add_argument("--portrait", action="store_true", help="upright design instead of landscape")
    ap.add_argument("--rotate", choices=["cw", "ccw"], default="cw",
                    help="which way to turn landscape images to fit the panel (default cw: Kindle on its side with the 5-way pad on the right)")
    ap.add_argument("--no-rotate", action="store_true", help="leave landscape images unrotated (for previews)")
    a = ap.parse_args()

    c = P if a.portrait else L
    rotate = None if (a.no_rotate or a.portrait) else a.rotate
    data = json.loads(Path(a.data).read_text(encoding="utf-8"))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    keys = a.only or [f"{h:02d}{m:02d}" for h in range(24) for m in range(60)]
    jobs = []
    for key in keys:
        qs = data.get(f"{key[:2]}:{key[2:]}", [])
        clean = [q for q in qs if a.mature or not q[4]] or qs
        jobs.append((key, clean[:1] if a.first else clean, out, c, rotate))
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        total = sum(ex.map(render_minute, jobs, chunksize=8))
    size = sum(p.stat().st_size for p in out.glob("*.png"))
    print(f"{total} images for {len(keys)} minutes, {size / 1e6:.1f} MB -> {out}")


if __name__ == "__main__":
    main()

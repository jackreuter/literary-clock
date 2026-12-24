#!/usr/bin/env python3
"""Render a photo-style mockup of the Kindle clock in a matted shadow-box frame.

    python3 kindle/mockup.py kindle/build/literaryclock/images/1500_0.png out.png

Everything is drawn procedurally: a painted wall lit from the upper left, a walnut
frame with a rounded profile and mitred corners, an ivory mat with a bevelled
window, and the e-ink page sitting a few millimetres behind the mat.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 160  # pixels per inch while drawing; downsampled at the end
rng = np.random.default_rng(7)
LIGHT = np.array([-0.55, -0.75, 1.0])
LIGHT /= np.linalg.norm(LIGHT)


def inch(v):
    return int(round(v * S))


def blur(a, r):
    """Gaussian-blur a float array (H, W) with radius r pixels."""
    lo, hi = float(a.min()), float(a.max())
    span = (hi - lo) or 1.0
    im = Image.fromarray(np.round((a - lo) / span * 255).astype(np.uint8), "L")
    im = im.filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im, dtype=np.float32) / 255 * span + lo


def streaks(h, w, along_x, stretch=60):
    """Noise smeared along one axis: looks like wood grain or paper fibres."""
    if along_x:
        small = rng.normal(size=(h, max(2, w // stretch)))
    else:
        small = rng.normal(size=(max(2, h // stretch), w))
    im = Image.fromarray(small.astype(np.float32), "F").resize((w, h), Image.BICUBIC)
    return np.asarray(im, dtype=np.float32)


def shift(a, dy, dx):
    out = np.zeros_like(a)
    h, w = a.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)]
    return out


def smooth_noise(h, w, cell):
    small = rng.normal(size=(max(2, h // cell), max(2, w // cell))).astype(np.float32)
    return np.asarray(Image.fromarray(small, "F").resize((w, h), Image.BICUBIC), dtype=np.float32)


def wood(h, w, along_x):
    """Walnut-ish grain as an (h, w, 3) float image in 0..255."""
    u = np.arange(w if along_x else h, dtype=np.float32)[None, :] if along_x else np.arange(h, dtype=np.float32)[:, None]
    v = np.arange(h if along_x else w, dtype=np.float32)[:, None] if along_x else np.arange(w, dtype=np.float32)[None, :]
    if along_x:
        warp = streaks(h, w, True, inch(2.5)) * 2.2
    else:
        warp = streaks(h, w, False, inch(2.5)) * 2.2
    rings = np.sin(v / inch(0.11) * 2 * np.pi + warp) * 0.5 + 0.5
    rings = rings ** 4
    fibre = streaks(h, w, along_x, stretch=140) * 0.6 + streaks(h, w, along_x, stretch=25) * 0.4
    figure = smooth_noise(h, w, inch(2))
    base = np.array([104, 70, 46], np.float32)
    dark = np.array([60, 38, 24], np.float32)
    t = np.clip(0.18 * rings + 0.22 * fibre + 0.12 * figure + 0.3, 0, 1)[..., None]
    return base * (1 - t) + dark * t


def main(src, out):
    W, H = inch(17), inch(14.5)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    # Wall: warm off-white paint, brighter towards the light, a little roller texture.
    wall = np.array([222, 216, 205], np.float32)
    falloff = 1.04 - 0.16 * (((xx / W) - 0.2) ** 2 + ((yy / H) - 0.1) ** 2)
    tex = smooth_noise(H, W, 6) * 1.6 + rng.normal(size=(H, W)).astype(np.float32) * 1.2
    img = wall * falloff[..., None] + tex[..., None]

    # Geometry (inches): 10x8 mat, 1.1" moulding, 4.7x3.5" window, 4.8x3.6" screen.
    m = inch(1.1)
    FW, FH = inch(10) + 2 * m, inch(8) + 2 * m
    fx0, fy0 = (W - FW) // 2, inch(1.35)
    fx1, fy1 = fx0 + FW, fy0 + FH
    cx, cy = (fx0 + fx1) / 2, (fy0 + fy1) / 2

    frame_mask = np.zeros((H, W), np.float32)
    frame_mask[fy0:fy1, fx0:fx1] = 1

    # Drop shadows on the wall: a soft one from the room light and a tight contact one.
    def shadow(dx, dy, r, strength):
        s = shift(frame_mask, dy, dx)
        return blur(s, r) * strength

    sh = shadow(inch(0.32), inch(0.5), inch(0.5), 0.5) + shadow(inch(0.05), inch(0.08), inch(0.06), 0.35)

    # USB cable: leaves the back of the frame near the lower right and drops out of view.
    cable = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(cable)
    p0 = (fx1 - inch(1.6), fy1 - inch(0.5))
    p1 = (fx1 - inch(1.45), fy1 + inch(1.2))
    p2 = (fx1 - inch(0.9), fy1 + inch(1.9))
    p3 = (fx1 - inch(0.75), H + inch(0.5))
    pts = []
    for t in np.linspace(0, 1, 400):
        a = (1 - t) ** 3
        b = 3 * (1 - t) ** 2 * t
        c = 3 * (1 - t) * t ** 2
        e = t ** 3
        pts.append((a * p0[0] + b * p1[0] + c * p2[0] + e * p3[0],
                    a * p0[1] + b * p1[1] + c * p2[1] + e * p3[1]))
    d.line(pts, fill=255, width=inch(0.13), joint="curve")
    cmask = np.asarray(cable, np.float32) / 255
    cshadow = blur(shift(cmask, inch(0.12), inch(0.09)), inch(0.07)) * 0.35
    sh = np.clip(sh + cshadow, 0, 0.75)
    img *= (1 - sh)[..., None]
    # Cable shading: rounded, lit from the left.
    hl = ImageDraw.Draw(Image.new("L", (1, 1)))
    hi = Image.new("L", (W, H), 0)
    ImageDraw.Draw(hi).line([(x - inch(0.03), y) for x, y in pts], fill=255, width=inch(0.035), joint="curve")
    himask = blur(np.asarray(hi, np.float32) / 255, 2) * cmask
    cable_col = np.array([46, 45, 44], np.float32) + himask[..., None] * 55
    img = img * (1 - cmask[..., None]) + cable_col * cmask[..., None]

    # Frame moulding: mitred sides, rounded profile shaded by the light.
    region = (slice(fy0, fy1), slice(fx0, fx1))
    ly, lx = yy[region] - fy0, xx[region] - fx0
    dists = np.stack([ly, FW - 1 - lx, FH - 1 - ly, lx])  # top, right, bottom, left
    side = dists.argmin(0)
    dmin = dists.min(0)
    in_frame = dmin < m
    v = np.clip(dmin / m, 0, 1)  # 0 at the outer edge, 1 at the inner lip
    outward = np.array([[0, -1], [1, 0], [0, 1], [-1, 0]], np.float32)[side]
    # Profile: rounded outer bead, a flat, then a small step down to the lip.
    slope = np.where(v < 0.55, np.cos(v / 0.55 * np.pi) * 1.3,
                     np.where(v < 0.85, 0.0, -0.9))
    slope = np.where(v < 0.06, 2.2, slope)  # crisp outer edge
    # Height rises inward where slope > 0, so the surface tilts to face outward.
    nx, ny = outward[..., 0] * slope, outward[..., 1] * slope
    nz = np.ones_like(nx)
    n = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    diffuse = np.clip((nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]) / n, 0, 1)
    shade = 0.42 + 0.85 * diffuse
    # Specular sheen on the satin finish.
    spec = np.clip((nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]) / n, 0, 1) ** 24 * 60

    grain_h = wood(FH, FW, True)
    grain_v = wood(FH, FW, False)
    horiz = (side == 0) | (side == 2)
    grain = np.where(horiz[..., None], grain_h, grain_v)
    # Darken the mitre seams a touch.
    srt = np.sort(dists, axis=0)
    seam = np.clip(1 - (srt[1] - srt[0]) / 1.5, 0, 1) * (dmin < m)
    wood_rgb = grain * shade[..., None] + spec[..., None] - seam[..., None] * 25

    # Mat: ivory paper, inside the moulding.
    mat_col = np.array([240, 235, 223], np.float32)
    paper = streaks(FH, FW, True, 5) * 1.4 + rng.normal(size=(FH, FW)).astype(np.float32) * 1.3
    mat = mat_col + paper[..., None]
    # The moulding's lip shades the mat (mostly the top and left edges).
    lip = blur(shift(in_frame.astype(np.float32), inch(0.1), inch(0.07)), inch(0.1))
    ao = blur(in_frame.astype(np.float32), inch(0.05))
    mat *= (1 - 0.38 * lip - 0.12 * ao)[..., None]

    # Window and bevel.
    ww, wh = inch(4.7), inch(3.5)
    bev = inch(0.075)
    wx0, wy0 = int(cx - ww / 2) - fx0, int(cy - wh / 2) - fy0
    wx1, wy1 = wx0 + ww, wy0 + wh
    bd = np.stack([ly - (wy0 - bev), (wx1 + bev) - lx, (wy1 + bev) - ly, lx - (wx0 - bev)])
    inner = np.stack([ly - wy0, wx1 - lx, wy1 - ly, lx - wx0])
    in_outer = (bd > 0).all(0)
    in_window = (inner > 0).all(0)
    in_bevel = in_outer & ~in_window
    bside = bd.argmin(0)
    inward = -np.array([[0, -1], [1, 0], [0, 1], [-1, 0]], np.float32)[bside]
    bn = np.stack([inward[..., 0], inward[..., 1], np.ones_like(lx)], -1)
    bn /= np.linalg.norm(bn, axis=-1, keepdims=True)
    bshade = 0.62 + 0.5 * np.clip(bn @ LIGHT, 0, 1)
    bevel_rgb = np.array([250, 248, 242], np.float32) * bshade[..., None]
    bsrt = np.sort(bd, axis=0)
    bseam = np.clip(1 - (bsrt[1] - bsrt[0]) / 1.2, 0, 1)
    bevel_rgb -= (bseam * 14)[..., None]

    # E-ink page, sitting behind the mat.
    page = Image.open(src).convert("L")
    if page.width < page.height:  # stored rotated for the Kindle; turn it back
        page = page.rotate(90, expand=True)
    sw, shh = inch(4.8), inch(3.6)
    page = page.resize((sw, shh), Image.LANCZOS)
    g = np.asarray(page, np.float32) / 255
    ink = np.array([36, 35, 33], np.float32)
    pap = np.array([213, 211, 203], np.float32)
    eink = ink * (1 - g[..., None]) + pap * g[..., None]
    eink += rng.normal(size=g.shape).astype(np.float32)[..., None] * 1.6
    screen = np.zeros((FH, FW, 3), np.float32) + np.array([120, 120, 118], np.float32)
    sx0, sy0 = int(cx - sw / 2) - fx0, int(cy - shh / 2) - fy0
    screen[sy0:sy0 + shh, sx0:sx0 + sw] = eink
    # Mat casts a shadow into the recess.
    cover = (~in_window).astype(np.float32)
    rshadow = blur(shift(cover, inch(0.06), inch(0.045)), inch(0.05))
    screen *= (1 - 0.45 * rshadow * in_window)[..., None]

    inside = np.where(in_window[..., None], screen, np.where(in_bevel[..., None], bevel_rgb, mat))
    frame_rgb = np.where(in_frame[..., None], wood_rgb, inside)
    img[region] = frame_rgb

    out_img = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")
    out_img = out_img.resize((W * 1600 // W, H * 1600 // W), Image.LANCZOS)
    out_img = out_img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=40, threshold=2))
    out_img.save(out)
    print(out, out_img.size)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

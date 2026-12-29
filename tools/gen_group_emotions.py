#!/usr/bin/env python3
"""
gen_group_emotions.py - Agent 4 (Emotions 24 FPS Polishing Artist)
Generates 18 distinct multi-frame 128x64 1-bit PROGMEM C headers under
/tmp/esp32_eyes/esp32-eyes/src/animations/frames/
and preview GIFs under
/tmp/esp32_eyes/esp32-eyes/previews/
using /tmp/esp32_eyes/esp32-eyes/tools/oled_kit.py (unmodified).

All 18 animations run at 24 FPS with 24-36 frames, smooth ease-in-out timing,
and crisp solid high-contrast 1-bit rendering (use_dither=False).
"""

import math
import os
import sys
from typing import List

from PIL import Image, ImageDraw

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import oled_kit as ok

BASE_DIR = "/tmp/esp32_eyes/esp32-eyes"
FRAMES_DIR = os.path.join(BASE_DIR, "src", "animations", "frames")
PREVIEWS_DIR = os.path.join(BASE_DIR, "previews")

S = ok.SCALE
L_CX = 38.0
R_CX = 90.0
MID_CY = 32.0


def _to_crisp(img: Image.Image, threshold: int = 128) -> bytes:
    """Convert 4x supersampled canvas to razor-sharp solid 1-bit XBMP (no dither)."""
    return ok.to_1bit_xbmp(img, threshold=threshold, use_dither=False)


def _draw_arch_eye(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    w: float,
    h: float,
    thickness: float,
    shade: int = 255,
    angle_deg: float = 0.0,
):
    """Draw a smooth upward-curved smiling arch (filled crescent) with optional tilt."""
    if w < 1.0 or h < 1.0 or thickness < 0.5:
        return
    pts_outer = []
    pts_inner = []
    steps = 32
    rx = w * 0.5
    ry = h
    ca = math.cos(math.radians(angle_deg))
    sa = math.sin(math.radians(angle_deg))

    for i in range(steps + 1):
        u = i / steps
        ang = math.pi * (1.0 - u)  # pi -> 0 (left to right over top)
        ox = rx * math.cos(ang)
        oy = -ry * math.sin(ang) + ry * 0.35
        taper = math.sin(u * math.pi) ** 0.72
        ix = ox * (1.0 - 0.14 * taper)
        iy = oy + thickness * taper
        pts_outer.append(((cx + ox * ca - oy * sa) * S, (cy + ox * sa + oy * ca) * S))
        pts_inner.append(((cx + ix * ca - iy * sa) * S, (cy + ix * sa + iy * ca) * S))

    draw.polygon(pts_outer + list(reversed(pts_inner)), fill=shade)


def _draw_chevron_happy_eye(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    w: float,
    h: float,
    thickness: float,
    shade: int = 255,
):
    """Tight bouncy `^` happy crescent with rounded joints."""
    lw = max(2, int(round(thickness * S)))
    hw = w * 0.5
    p_left = ((cx - hw) * S, (cy + h * 0.45) * S)
    p_mid = (cx * S, (cy - h * 0.55) * S)
    p_right = ((cx + hw) * S, (cy + h * 0.45) * S)
    draw.line([p_left, p_mid, p_right], fill=shade, width=lw, joint="curve")
    r = lw * 0.5
    for px, py in (p_left, p_mid, p_right):
        draw.ellipse([px - r, py - r, px + r, py + r], fill=shade)


def _draw_crisp_blush(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    w: float,
    h: float,
    progress: float = 1.0,
    count: int = 3,
    thickness: float = 1.7,
):
    """Crisp solid diagonal blush streaks (zero dither backing)."""
    if progress <= 0.08:
        return
    step = w / max(1, count - 1)
    lw = max(2, int(round(thickness * S)))
    hh = h * 0.5 * min(1.0, progress)
    for i in range(count):
        sx = cx - w * 0.5 + i * step
        p0 = ((sx + 1.4 * progress) * S, (cy - hh) * S)
        p1 = ((sx - 1.4 * progress) * S, (cy + hh) * S)
        draw.line([p0, p1], fill=255, width=lw)
        r = lw * 0.42
        draw.ellipse([p0[0] - r, p0[1] - r, p0[0] + r, p0[1] + r], fill=255)
        draw.ellipse([p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r], fill=255)


def _draw_crisp_anger_vein(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    size: float,
    shade: int = 255,
):
    """Bold razor-sharp anime 4-corner pulsing anger vein symbol."""
    s = size * S
    x = cx * S
    y = cy * S
    # Black halo backing so the vein pops cleanly over brows or edges
    halo_lw = max(4, int(round(3.6 * S)))
    lw = max(3, int(round(2.1 * S)))
    gap = s * 0.24
    arcs = [
        ([x - s, y - s, x - gap * 0.15, y - gap * 0.15], 0, 90),
        ([x + gap * 0.15, y - s, x + s, y - gap * 0.15], 90, 180),
        ([x + gap * 0.15, y + gap * 0.15, x + s, y + s], 180, 270),
        ([x - s, y + gap * 0.15, x - gap * 0.15, y + s], 270, 360),
    ]
    for box, a0, a1 in arcs:
        draw.arc(box, a0, a1, fill=0, width=halo_lw)
    for box, a0, a1 in arcs:
        draw.arc(box, a0, a1, fill=shade, width=lw)


def _draw_rotating_star(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    outer_r: float,
    inner_r: float,
    angle_rad: float,
    points: int = 4,
    shade: int = 255,
):
    """Rotated N-point star flash."""
    if outer_r < 0.6:
        return
    pts = []
    total = points * 2
    for i in range(total):
        a = angle_rad + i * math.pi / points
        r = outer_r if (i % 2 == 0) else inner_r
        pts.append(((cx + math.cos(a) * r) * S, (cy + math.sin(a) * r) * S))
    draw.polygon(pts, fill=shade)


def _draw_rotated_question(
    img: Image.Image,
    cx: float,
    cy: float,
    h: float,
    angle_deg: float,
    shade: int = 255,
):
    """Render a tilted crisp question mark composited onto the supersampled canvas."""
    pad = int(round(h * 1.6 * S))
    dim = max(16, pad * 2)
    tmp = Image.new("L", (dim, dim), 0)
    td = ImageDraw.Draw(tmp)
    ok.draw_question(td, (dim / 2.0) / S, (dim / 2.0) / S, h, shade=shade)
    rot = tmp.rotate(angle_deg, resample=Image.Resampling.BILINEAR, expand=False)
    px = int(round(cx * S - dim / 2.0))
    py = int(round(cy * S - dim / 2.0))
    base_crop = img.crop((px, py, px + dim, py + dim))
    merged = Image.new("L", (dim, dim), 0)
    bpx = base_crop.load()
    rpx = rot.load()
    mpx = merged.load()
    for y in range(dim):
        for x in range(dim):
            mpx[x, y] = bpx[x, y] if bpx[x, y] >= rpx[x, y] else rpx[x, y]
    img.paste(merged, (px, py))


def _draw_x_mark(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    size: float,
    thickness: float = 3.0,
    shade: int = 255,
):
    """Bold razor-sharp X mark with rounded caps."""
    lw = max(2, int(round(thickness * S)))
    d = size * 0.5
    p1 = ((cx - d) * S, (cy - d) * S)
    p2 = ((cx + d) * S, (cy + d) * S)
    p3 = ((cx + d) * S, (cy - d) * S)
    p4 = ((cx - d) * S, (cy + d) * S)
    draw.line([p1, p2], fill=shade, width=lw)
    draw.line([p3, p4], fill=shade, width=lw)
    r = lw * 0.45
    for px, py in (p1, p2, p3, p4):
        draw.ellipse([px - r, py - r, px + r, py + r], fill=shade)


def _draw_steam_puff(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    r: float,
    hollow: bool = False,
):
    """Clean solid white comic smoke/steam puff cluster (optional hollow cutout as it expands)."""
    if r < 1.1:
        return
    offsets = [
        (0.0, 0.0, 1.0),
        (-0.56, 0.20, 0.72),
        (0.56, 0.22, 0.68),
        (0.05, -0.44, 0.62),
    ]
    for ox, oy, rf in offsets:
        rr = r * rf * S
        x = (cx + ox * r) * S
        y = (cy + oy * r) * S
        draw.ellipse([x - rr, y - rr, x + rr, y + rr], fill=255)
    if hollow and r >= 3.2:
        inner_r = r * 0.58
        for ox, oy, rf in offsets:
            rr = inner_r * rf * S
            x = (cx + ox * inner_r) * S
            y = (cy + oy * inner_r) * S
            draw.ellipse([x - rr, y - rr, x + rr, y + rr], fill=0)


def _draw_diagonal_sheen(
    img: Image.Image,
    band_x: float,
    band_w: float,
    slope: float = 0.55,
):
    """Apply a crisp solid diagonal reflection cutout clipped strictly to lit eye pixels."""
    sheen = Image.new("L", (ok.HI_W, ok.HI_H), 0)
    sd = ImageDraw.Draw(sheen)
    bx = band_x * S
    bw = band_w * S
    dx = slope * ok.HI_H
    sd.polygon([
        (bx - bw * 0.5 + dx * 0.4, 0),
        (bx + bw * 0.5 + dx * 0.4, 0),
        (bx + bw * 0.5 - dx * 0.6, ok.HI_H),
        (bx - bw * 0.5 - dx * 0.6, ok.HI_H),
    ], fill=255)
    px_i = img.load()
    px_s = sheen.load()
    for y in range(ok.HI_H):
        for x in range(ok.HI_W):
            if px_s[x, y] > 128 and px_i[x, y] > 180:
                px_i[x, y] = 0


def _draw_tilted_rounded_eye(
    img: Image.Image,
    cx: float,
    cy: float,
    w: float,
    h: float,
    r: float = 11.0,
    angle_deg: float = 0.0,
    pupil=None,
    highlight: bool = True,
    double_glint: bool = False,
):
    """Draw a rounded eye rotated around its center and max-composited onto canvas."""
    dim = int(round((max(w, h) + 16.0) * S))
    if dim % 2 == 1:
        dim += 1
    tmp = Image.new("L", (dim, dim), 0)
    td = ImageDraw.Draw(tmp)
    tcx = (dim * 0.5) / S
    tcy = (dim * 0.5) / S
    ok.draw_rounded_eye(td, tcx, tcy, w, h, r=r, pupil=pupil, highlight=highlight)
    if double_glint and pupil is not None:
        px, py, pr = pupil
        gr = max(1.1, pr * 0.24) * S
        gx = (tcx + px + pr * 0.34) * S
        gy = (tcy + py + pr * 0.34) * S
        td.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=255)
        arc_box = [
            (tcx - w * 0.36) * S, (tcy + h * 0.14) * S,
            (tcx + w * 0.36) * S, (tcy + h * 0.42) * S,
        ]
        td.arc(arc_box, 18, 162, fill=0, width=max(2, int(round(1.5 * S))))
    rot = tmp.rotate(angle_deg, resample=Image.Resampling.BILINEAR, expand=False)
    ox = int(round(cx * S - dim * 0.5))
    oy = int(round(cy * S - dim * 0.5))
    base = img.crop((ox, oy, ox + dim, oy + dim))
    merged = Image.new("L", (dim, dim), 0)
    bpx = base.load()
    rpx = rot.load()
    mpx = merged.load()
    for y in range(dim):
        for x in range(dim):
            bv = bpx[x, y]
            rv = rpx[x, y]
            mpx[x, y] = bv if bv >= rv else rv
    img.paste(merged, (ox, oy))


def _save_anim(name: str, frames: List[bytes], fps: int, loop: bool = False):
    h_path = os.path.join(FRAMES_DIR, f"{name}.h")
    g_path = os.path.join(PREVIEWS_DIR, f"{name}.gif")
    raw_b, rle_b = ok.emit_anim_header(h_path, name, frames, fps=fps, loop=loop)
    ok.save_preview_gif(frames, g_path, fps=fps, scale=2)
    pct = 100.0 * rle_b / max(1, raw_b)
    print(f"OK {name:24s} frames={len(frames):2d} fps={fps:2d} loop={str(loop):5s} raw={raw_b:6d}B rle={rle_b:5d}B ({pct:4.1f}%)")
    return name, len(frames), fps, raw_b, rle_b


# 1. anim_happy (28 frames, 24 fps, loop=False)
def gen_happy() -> List[bytes]:
    n = 28
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()
        rise = ok.ease_out_back(min(1.0, t / 0.42)) if t < 0.42 else 1.0
        breathe = math.sin(max(0.0, t - 0.42) / 0.58 * math.pi * 2.0) * 1.6 if t >= 0.42 else 0.0
        cy = 48.0 - 16.5 * rise + breathe
        arch_h = 11.8 * rise + 0.9 * math.sin(t * math.pi)
        arch_w = 34.0 + 2.0 * (1.0 - rise)
        thick = 7.6 + 0.8 * math.sin(t * math.pi)

        _draw_arch_eye(d, L_CX, cy, arch_w, arch_h, thick, shade=255, angle_deg=-3.0)
        _draw_arch_eye(d, R_CX, cy, arch_w, arch_h, thick, shade=255, angle_deg=3.0)

        # Crisp solid diagonal blush streaks growing in smoothly
        blush_p = ok.ease_in_out(max(0.0, (t - 0.18) / 0.30))
        _draw_crisp_blush(d, 20.0, 46.5 + breathe * 0.4, 13.0, 6.0, progress=blush_p, count=3, thickness=1.8)
        _draw_crisp_blush(d, 108.0, 46.5 + breathe * 0.4, 13.0, 6.0, progress=blush_p, count=3, thickness=1.8)

        frames.append(_to_crisp(img))
    return frames


# 2. anim_glee (32 frames, 24 fps, loop=False)
def gen_glee() -> List[bytes]:
    n = 32
    frames = []
    sparkles = [
        (16, 26, -7, -11, 0.06, 0.46, 5.4),
        (112, 26, 7, -11, 0.10, 0.46, 5.4),
        (11, 40, -5, 4, 0.24, 0.42, 4.2),
        (117, 40, 5, 4, 0.28, 0.42, 4.2),
        (64, 14, 0, -6, 0.16, 0.45, 5.8),
        (22, 16, -6, -6, 0.44, 0.48, 5.2),
        (106, 16, 6, -6, 0.48, 0.48, 5.2),
        (64, 52, 0, 5, 0.54, 0.40, 4.4),
    ]
    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()
        hop_phase = t * 2.0 * math.pi
        hop = abs(math.sin(hop_phase))
        squash = math.cos(hop_phase * 2.0) * 0.12
        cy = 37.0 - hop * 11.5
        w = 30.5 * (1.0 - squash * 0.7)
        h = 14.5 * (1.0 + squash * 0.8)
        thick = 6.6 + hop * 0.7

        _draw_chevron_happy_eye(d, L_CX - 1.5, cy, w, h, thick, shade=255)
        _draw_chevron_happy_eye(d, R_CX + 1.5, cy, w, h, thick, shade=255)

        for bx, by, dx, dy, st, life, msz in sparkles:
            u = (t - st) / life
            if 0.0 <= u <= 1.0:
                pop = math.sin(u * math.pi)
                if pop > 0.20:
                    sx = bx + dx * ok.ease_out_cubic(u)
                    sy = by + dy * ok.ease_out_cubic(u)
                    ok.draw_sparkle(d, sx, sy, msz * pop, shade=255)

        _draw_crisp_blush(d, 21.0, cy + 16.0, 11.0, 4.8, progress=0.75 + 0.25 * hop, count=3, thickness=1.6)
        _draw_crisp_blush(d, 107.0, cy + 16.0, 11.0, 4.8, progress=0.75 + 0.25 * hop, count=3, thickness=1.6)

        frames.append(_to_crisp(img))
    return frames


# 3. anim_excited (32 frames, 24 fps, loop=False)
def gen_excited() -> List[bytes]:
    n = 32
    frames = []
    ray_angles = [i * (360.0 / 12.0) + 15.0 for i in range(12)]
    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()
        bounce = abs(math.sin(t * math.pi * 2.0))
        cy = 34.5 - bounce * 8.0
        scale = 1.0 + 0.13 * bounce
        ew = 35.0 * scale
        eh = 37.0 * scale

        # Crisp solid radiating speed-lines (pulse length, never fade to gray dither)
        for idx, deg in enumerate(ray_angles):
            ang = math.radians(deg)
            pulse = 0.5 + 0.5 * math.sin(t * math.pi * 4.0 + idx * 0.9)
            r0 = 56.0 - pulse * 9.0
            r1 = 76.0
            x0 = 64.0 + math.cos(ang) * r0
            y0 = 32.0 + math.sin(ang) * r0 * 0.62
            x1 = 64.0 + math.cos(ang) * r1
            y1 = 32.0 + math.sin(ang) * r1 * 0.62
            lw = max(2, int(round((1.5 + 0.7 * pulse) * S)))
            d.line([(x0 * S, y0 * S), (x1 * S, y1 * S)], fill=255, width=lw)

        ok.draw_rounded_eye(d, L_CX - 1.0, cy, ew, eh, r=12.0, pupil=(0.0, 0.0, 8.2 * scale), highlight=True)
        ok.draw_rounded_eye(d, R_CX + 1.0, cy, ew, eh, r=12.0, pupil=(0.0, 0.0, 8.2 * scale), highlight=True)

        sp_sz = 4.2 + 1.6 * bounce
        ok.draw_sparkle(d, L_CX - 3.5, cy - 3.5, sp_sz, shade=255)
        ok.draw_sparkle(d, R_CX - 1.5, cy - 3.5, sp_sz, shade=255)
        d.ellipse([(L_CX + 2.2) * S, (cy + 3.0) * S, (L_CX + 5.6) * S, (cy + 6.4) * S], fill=255)
        d.ellipse([(R_CX + 4.2) * S, (cy + 3.0) * S, (R_CX + 7.6) * S, (cy + 6.4) * S], fill=255)

        p1 = math.sin(max(0.0, min(1.0, (t - 0.05) / 0.45)) * math.pi)
        p2 = math.sin(max(0.0, min(1.0, (t - 0.35) / 0.45)) * math.pi)
        if p1 > 0.22:
            ok.draw_sparkle(d, 10, 14, 5.6 * p1, shade=255)
            ok.draw_sparkle(d, 118, 50, 5.0 * p1, shade=255)
        if p2 > 0.22:
            ok.draw_sparkle(d, 118, 14, 5.8 * p2, shade=255)
            ok.draw_sparkle(d, 10, 50, 4.8 * p2, shade=255)

        frames.append(_to_crisp(img))
    return frames


# 4. anim_playful (28 frames, 24 fps, loop=False)
def gen_playful() -> List[bytes]:
    n = 28
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()
        glance = math.sin(t * math.pi) * 6.5
        bob = math.sin(t * math.pi * 2.0) * 2.6

        ok.draw_rounded_eye(
            d, L_CX - 1.0, 32.0 + bob,
            w=32.0, h=33.0, r=10.0,
            slope_top=-0.10, slope_bot=0.14, bot_cut=0.10,
            pupil=(glance, -1.5, 6.8), highlight=True
        )
        ok.draw_rounded_eye(
            d, R_CX + 1.0, 34.5 - bob * 0.7,
            w=31.0, h=25.0, r=9.0,
            slope_top=0.14, slope_bot=-0.16, bot_cut=0.22,
            pupil=(glance * 0.85, -1.0, 5.6), highlight=True
        )

        # Crisp bouncing double music note
        note_y = 14.0 - abs(math.sin(t * math.pi * 2.0)) * 5.5
        note_x = 114.0 + math.sin(t * math.pi) * 3.0
        ok.draw_music_note(d, note_x, note_y, 10.2, double=True, shade=255)

        # Crisp zigzag spark bolt near upper left
        z_pop = math.sin(min(1.0, max(0.0, (t - 0.08) / 0.84)) * math.pi)
        if z_pop > 0.22:
            z_off = math.sin(t * math.pi * 4.0) * 1.4
            ok.draw_bolt(d, 13.0 + z_off, 16.0 - z_pop * 2.5, 9.6 * (0.65 + 0.35 * z_pop), shade=255)

        frames.append(_to_crisp(img))
    return frames


def _gen_wink(wink_left: bool) -> List[bytes]:
    n = 24
    frames = []
    side = -1.0 if wink_left else 1.0
    wink_cx = L_CX if wink_left else R_CX
    open_cx = R_CX if wink_left else L_CX

    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()

        # Quick crisp snap shut, long unmistakable wink hold, tiny playful bounce out
        if t < 0.14:
            w_amt = 0.55 + 0.45 * ok.ease_in_out(t / 0.14)
        elif t <= 0.86:
            w_amt = 1.0
        else:
            u = (t - 0.86) / 0.14
            w_amt = 1.0 - 0.16 * ok.ease_in_out(u)

        hold_bounce = 0.0
        if 0.14 <= t <= 0.86:
            hu = (t - 0.14) / 0.72
            hold_bounce = math.sin(hu * math.pi) * 1.8

        # Crisp thick curved smiling wink arc
        arch_p = min(1.0, max(0.0, (w_amt - 0.45) / 0.55))
        wink_cy = 34.5 - 2.0 * arch_p - hold_bounce * 0.5
        wink_w = 35.5 + 3.0 * arch_p
        wink_h = 13.8 * arch_p + 2.0
        wink_thick = 8.6 + 0.8 * arch_p
        wink_ang = side * 6.5

        _draw_arch_eye(
            d, wink_cx, wink_cy,
            w=wink_w, h=wink_h, thickness=wink_thick,
            shade=255, angle_deg=wink_ang
        )

        # Crisp outer-corner lash flicks
        tip_x = wink_cx + side * (wink_w * 0.47)
        tip_y = wink_cy + wink_h * 0.22
        lash_len = 5.8 + 1.5 * arch_p
        d.line(
            [(tip_x * S, tip_y * S),
             ((tip_x + side * lash_len * 0.85) * S, (tip_y - lash_len * 0.95) * S)],
            fill=255, width=max(2, int(round(3.1 * S)))
        )
        d.line(
            [((tip_x - side * 1.0) * S, (tip_y + 1.2) * S),
             ((tip_x + side * lash_len * 0.65) * S, (tip_y - lash_len * 0.25) * S)],
            fill=255, width=max(2, int(round(2.2 * S)))
        )

        # Wide glossy open eye with cheerful tilt
        lift = math.sin(t * math.pi) * 1.8
        open_tilt = -side * 5.5
        _draw_tilted_rounded_eye(
            img, open_cx, 32.0 - lift * 0.6,
            w=35.0, h=38.5 + lift * 0.4, r=12.0,
            angle_deg=open_tilt,
            pupil=(side * 1.6, -1.2, 7.6),
            highlight=True,
            double_glint=True,
        )

        # Rotating 4-point star flash at outer winking corner
        star_x = 13.0 if wink_left else 115.0
        star_y = 16.5
        pop = 0.58 + 0.42 * math.sin(t * math.pi)
        sz = 11.4 * pop
        ang = (-1.0 if wink_left else 1.0) * (t * math.pi * 1.5)
        _draw_rotating_star(d, star_x, star_y, sz, sz * 0.26, ang, points=4, shade=255)

        tw_p = math.sin(max(0.0, min(1.0, (t - 0.10) / 0.80)) * math.pi)
        if tw_p > 0.25:
            tw_x = 22.0 if wink_left else 106.0
            ok.draw_sparkle(d, tw_x, 9.5, 4.6 * tw_p, shade=255)

        frames.append(_to_crisp(img))
    return frames


# 5. anim_wink_left (24 frames, 24 fps, loop=False)
def gen_wink_left() -> List[bytes]:
    return _gen_wink(wink_left=True)


# 6. anim_wink_right (24 frames, 24 fps, loop=False)
def gen_wink_right() -> List[bytes]:
    return _gen_wink(wink_left=False)


# 7. anim_surprise_to_happy (32 frames, 24 fps, loop=False)
def gen_surprise_to_happy() -> List[bytes]:
    n = 32
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()

        if t < 0.34:
            # Phase 1: shocked wide O-eyes + crisp popping `!`
            u = t / 0.34
            pop = ok.ease_out_back(min(1.0, u / 0.55))
            ew = 27.0 + 5.0 * pop
            eh = 34.0 + 11.0 * pop
            ok.draw_rounded_eye(d, L_CX - 2.0, 32.0, ew, eh, r=14.0, pupil=(0.0, 0.0, 4.4), highlight=True)
            ok.draw_rounded_eye(d, R_CX - 2.0, 32.0, ew, eh, r=14.0, pupil=(0.0, 0.0, 4.4), highlight=True)
            ex_y = 20.0 - 4.5 * math.sin(u * math.pi)
            ok.draw_exclamation(d, 114.5, ex_y, 17.0 * max(0.28, pop), shade=255)
        elif t < 0.60:
            # Phase 2: smooth morph into smiling arches
            u = ok.ease_in_out((t - 0.34) / 0.26)
            if u < 0.5:
                m = u * 2.0
                ew = 32.0 + 3.0 * m
                eh = 45.0 * (1.0 - 0.55 * m)
                ok.draw_rounded_eye(d, L_CX, 32.0 + 3.0 * m, ew, eh, r=12.0, bot_cut=0.45 * m, pupil=(0.0, -2.0 * m, 4.4 * (1.0 - m * 0.6)))
                ok.draw_rounded_eye(d, R_CX, 32.0 + 3.0 * m, ew, eh, r=12.0, bot_cut=0.45 * m, pupil=(0.0, -2.0 * m, 4.4 * (1.0 - m * 0.6)))
            else:
                m = (u - 0.5) * 2.0
                _draw_arch_eye(d, L_CX, 35.0 - 3.5 * m, 34.5, 4.8 + 7.4 * m, 7.6, shade=255, angle_deg=-3.0)
                _draw_arch_eye(d, R_CX, 35.0 - 3.5 * m, 34.5, 4.8 + 7.4 * m, 7.6, shade=255, angle_deg=3.0)
            if u < 0.40:
                ok.draw_exclamation(d, 114.5, 18.0, 14.5 * (1.0 - u / 0.40), shade=255)
        else:
            # Phase 3: bright smiling arches + crisp blush streaks + twin sparkles
            u = (t - 0.60) / 0.40
            bounce = math.sin(u * math.pi * 1.5) * 2.1
            _draw_arch_eye(d, L_CX, 31.5 - bounce, 35.5, 12.4, 7.8, shade=255, angle_deg=-3.5)
            _draw_arch_eye(d, R_CX, 31.5 - bounce, 35.5, 12.4, 7.8, shade=255, angle_deg=3.5)

            ba = ok.ease_in_out(min(1.0, u / 0.35))
            _draw_crisp_blush(d, 20.0, 46.0, 12.5, 5.5, progress=ba, count=3, thickness=1.7)
            _draw_crisp_blush(d, 108.0, 46.0, 12.5, 5.5, progress=ba, count=3, thickness=1.7)

            sp = math.sin(u * math.pi)
            if sp > 0.22:
                ok.draw_sparkle(d, 13.0, 18.0, 6.4 * sp, shade=255)
                ok.draw_sparkle(d, 115.0, 18.0, 6.4 * sp, shade=255)

        frames.append(_to_crisp(img))
    return frames


# 8. anim_nod_yes (24 frames, 24 fps, loop=False)
def gen_nod_yes() -> List[bytes]:
    n = 24
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()
        # 3-beat vertical perspective yes-nod
        beat = math.sin(t * math.pi * 3.0)
        dip = max(0.0, beat)
        rebound = max(0.0, -beat) * 0.55

        cy = 31.0 + dip * 12.0 - rebound * 4.8
        persp_scale_y = 1.0 - dip * 0.32 + rebound * 0.08
        persp_scale_x = 1.0 - dip * 0.10
        ew = 33.5 * persp_scale_x
        eh = 35.0 * persp_scale_y

        ok.draw_rounded_eye(
            d, L_CX, cy, ew, eh, r=10.0,
            bot_cut=dip * 0.14,
            pupil=(0.0, dip * 3.4, 6.5 * persp_scale_x),
            highlight=True
        )
        ok.draw_rounded_eye(
            d, R_CX, cy, ew, eh, r=10.0,
            bot_cut=dip * 0.14,
            pupil=(0.0, dip * 3.4, 6.5 * persp_scale_x),
            highlight=True
        )

        # Crisp bright confirmation glint on the final nod
        if t > 0.68:
            gu = (t - 0.68) / 0.32
            gsz = 7.6 * math.sin(gu * math.pi)
            if gsz > 1.5:
                ok.draw_sparkle(d, 114.0, 16.5, gsz, shade=255)
                ok.draw_sparkle(d, 105.0, 11.5, gsz * 0.52, shade=255)

        frames.append(_to_crisp(img))
    return frames


# 9. anim_surprised (24 frames, 24 fps, loop=False)
def gen_surprised() -> List[bytes]:
    n = 24
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()
        if t < 0.22:
            u = ok.ease_in_out(t / 0.22)
            ew = 32.0 + 7.0 * u
            eh = 32.0 - 11.0 * u
            pr = 6.2
            cy = 34.0 + 3.0 * u
            jitter = 0.0
        elif t < 0.46:
            u = ok.ease_out_back((t - 0.22) / 0.24)
            ew = 30.0
            eh = 21.0 + 26.5 * u
            pr = 6.2 - 2.2 * min(1.0, u)
            cy = 37.0 - 5.0 * u
            jitter = 0.0
        else:
            ew = 30.0
            eh = 47.5
            pr = 4.0
            cy = 32.0
            jitter = (1.0 if (i % 2 == 0) else -1.0) * 0.9

        ok.draw_rounded_eye(d, L_CX - 3.5 + jitter, cy, ew, eh, r=15.0, pupil=(0.0, 0.0, pr), highlight=True)
        ok.draw_rounded_eye(d, R_CX - 3.5 + jitter, cy, ew, eh, r=15.0, pupil=(0.0, 0.0, pr), highlight=True)

        # Single crisp bouncing `!` pop above right
        if t >= 0.24:
            eu = (t - 0.24) / 0.76
            ebounce = abs(math.sin(eu * math.pi * 2.5)) * (1.0 - eu * 0.45) * 6.5
            escale = ok.ease_out_back(min(1.0, eu / 0.26))
            ok.draw_exclamation(d, 115.0, 21.0 - ebounce, 18.5 * escale, shade=255)

        frames.append(_to_crisp(img))
    return frames


# 10. anim_confused (32 frames, 24 fps, loop=False)
def gen_confused() -> List[bytes]:
    n = 32
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()
        sway = math.sin(t * math.pi * 2.0) * 2.1

        ok.draw_rounded_eye(
            d, L_CX - 2.0, 36.0 + sway * 0.35, 31.0, 33.0, r=10.0,
            pupil=(sway * 0.8 + 1.5, -2.0, 5.8), highlight=True
        )
        ok.draw_rounded_eye(
            d, R_CX + 2.0, 39.0 - sway * 0.35, 30.0, 19.0, r=6.5,
            top_cut=0.18, bot_cut=0.10,
            pupil=(sway * 0.8 - 1.5, 0.0, 4.6), highlight=True
        )

        # Crisp opposite slanted brows
        lw = int(round(3.8 * S))
        d.line([(20 * S, (15 - sway * 0.4) * S), (50 * S, (11 + sway * 0.2) * S)], fill=255, width=lw)
        d.line([(76 * S, (25 + sway * 0.3) * S), (107 * S, (18 - sway * 0.3) * S)], fill=255, width=lw)

        # Two crisp tilted/bobbing `?` symbols overhead
        bob1 = math.sin(t * math.pi * 2.0) * 3.0
        bob2 = math.sin(t * math.pi * 2.0 + 1.6) * 2.8
        _draw_rotated_question(img, 63.0, 14.0 + bob1, 15.5, -14.0 + math.sin(t * math.pi * 2.0) * 8.0, shade=255)
        _draw_rotated_question(img, 114.0, 16.0 + bob2, 12.8, 18.0 - math.sin(t * math.pi * 2.0) * 7.0, shade=255)

        frames.append(_to_crisp(img))
    return frames


# 11. anim_suspicious (32 frames, 24 fps, loop=False)
def gen_suspicious() -> List[bytes]:
    n = 32
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()
        # Smooth slide: center -> far left -> pause -> far right
        if t < 0.24:
            gx = -9.5 * ok.ease_in_out(t / 0.24)
        elif t < 0.46:
            gx = -9.5
        elif t < 0.76:
            gx = -9.5 + 19.0 * ok.ease_in_out((t - 0.46) / 0.30)
        else:
            gx = 9.5

        # Crisp solid corner framing lines expanding cleanly (no fuzzy gray fade)
        va = ok.ease_in_out(min(1.0, t / 0.32))
        vlw = max(2, int(round(1.6 * S)))
        for k in range(3):
            off = k * 5.0
            span = (14.0 - off * 0.7) * (0.35 + 0.65 * va)
            # Top-left & top-right
            d.line([(0, (span + 2.0) * S), (span * S, 0)], fill=255, width=vlw)
            d.line([(128 * S, (span + 2.0) * S), ((128 - span) * S, 0)], fill=255, width=vlw)
            # Bottom-left & bottom-right
            d.line([(0, (64 - span - 2.0) * S), (span * S, 64 * S)], fill=255, width=vlw)
            d.line([(128 * S, (64 - span - 2.0) * S), ((128 - span) * S, 64 * S)], fill=255, width=vlw)

        # Distinct narrow razor-slit eyes with sharp flat tops
        ok.draw_rounded_eye(
            d, L_CX, 33.0, 35.5, 22.0, r=5.5,
            top_cut=0.44, bot_cut=0.08,
            pupil=(gx, 2.0, 4.8), highlight=True
        )
        ok.draw_rounded_eye(
            d, R_CX, 33.0, 35.5, 22.0, r=5.5,
            top_cut=0.44, bot_cut=0.08,
            pupil=(gx, 2.0, 4.8), highlight=True
        )

        frames.append(_to_crisp(img))
    return frames


# 12. anim_frustrated (32 frames, 24 fps, loop=False)
def gen_frustrated() -> List[bytes]:
    n = 32
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()
        trem_x = (1.2 if i % 2 == 0 else -1.2)
        trem_y = (0.7 if (i // 2) % 2 == 0 else -0.7)

        ok.draw_rounded_eye(
            d, L_CX + trem_x, 36.0 + trem_y, 33.0, 25.0, r=7.0,
            slope_top=-0.36, top_cut=0.14, bot_cut=0.14,
            pupil=(1.6, 2.2, 5.2), highlight=False
        )
        ok.draw_rounded_eye(
            d, R_CX + trem_x, 36.0 + trem_y, 33.0, 25.0, r=7.0,
            slope_top=0.36, top_cut=0.14, bot_cut=0.14,
            pupil=(-1.6, 2.2, 5.2), highlight=False
        )

        # Squeezed heavy trembling brows
        blw = int(round(4.0 * S))
        d.line([(18 * S, (20 + trem_y) * S), (52 * S, (29 - trem_y) * S)], fill=255, width=blw)
        d.line([(110 * S, (20 + trem_y) * S), (76 * S, (29 - trem_y) * S)], fill=255, width=blw)

        # Clean expanding solid comic smoke puffs from both upper corners
        for cycle in (0.0, 0.5):
            u = (t + cycle) % 1.0
            # Size smoothly grows and shrinks out to zero instead of turning gray
            pop = math.sin(u * math.pi)
            r = 2.2 + 6.8 * pop
            hollow = u > 0.58
            lx = 18.0 - u * 11.5
            ly = 21.5 - u * 13.5
            _draw_steam_puff(d, lx, ly, r, hollow=hollow)
            rx = 110.0 + u * 11.5
            ry = 21.5 - u * 13.5
            _draw_steam_puff(d, rx, ry, r, hollow=hollow)

        frames.append(_to_crisp(img))
    return frames


# 13. anim_furious (32 frames, 24 fps, loop=False)
def gen_furious() -> List[bytes]:
    n = 32
    frames = []
    shake_pat = [(-2, 1), (2, -1), (-1, -2), (2, 1), (-2, 0), (1, 2), (-1, -1), (2, -2)]
    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()
        sx, sy = shake_pat[i % len(shake_pat)]

        ok.draw_rounded_eye(
            d, L_CX + sx, 35.5 + sy, 36.0, 31.0, r=7.0,
            slope_top=-0.48, top_cut=0.14,
            pupil=(2.5, 2.5, 5.2), highlight=True
        )
        ok.draw_rounded_eye(
            d, R_CX + sx, 35.5 + sy, 36.0, 31.0, r=7.0,
            slope_top=0.48, top_cut=0.14,
            pupil=(-2.5, 2.5, 5.2), highlight=True
        )

        # Extra fierce thick brow ridges
        blw = int(round(4.6 * S))
        d.line([((15 + sx) * S, (16 + sy) * S), ((54 + sx) * S, (30 + sy) * S)], fill=255, width=blw)
        d.line([((113 + sx) * S, (16 + sy) * S), ((74 + sx) * S, (30 + sy) * S)], fill=255, width=blw)

        # Sharp pulsing anime anger vein (💢) at upper-right with black halo
        vein_pulse = 0.82 + 0.34 * abs(math.sin(t * math.pi * 4.0))
        _draw_crisp_anger_vein(d, 111.0 + sx * 0.5, 13.0 + sy * 0.5, 8.6 * vein_pulse, shade=255)

        # Crisp diagonal glint flash sweeping mid-animation
        if 0.34 <= t <= 0.64:
            gu = (t - 0.34) / 0.30
            gx = 14.0 + gu * 100.0
            _draw_diagonal_sheen(img, gx, 7.2, slope=0.55)

        frames.append(_to_crisp(img))
    return frames


# 14. anim_squint (24 frames, 24 fps, loop=False)
def gen_squint() -> List[bytes]:
    n = 24
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()
        pinch = ok.ease_in_out(min(1.0, t / 0.28))
        ew = 35.5 + 2.0 * pinch
        eh = 30.0 - 17.5 * pinch

        ok.draw_rounded_eye(
            d, L_CX + 1.5 * pinch, 32.5, ew, max(9.0, eh), r=4.0,
            top_cut=0.14 * pinch, bot_cut=0.14 * pinch,
            pupil=(0.0, 0.0, 4.0 * (1.0 - 0.35 * pinch)), highlight=False
        )
        ok.draw_rounded_eye(
            d, R_CX - 1.5 * pinch, 32.5, ew, max(9.0, eh), r=4.0,
            top_cut=0.14 * pinch, bot_cut=0.14 * pinch,
            pupil=(0.0, 0.0, 4.0 * (1.0 - 0.35 * pinch)), highlight=False
        )

        # Crisp solid diagonal reflection glint sweeping across both razor-slit eyes
        if 0.20 <= t <= 0.88:
            gu = (t - 0.20) / 0.68
            band_x = 12.0 + gu * 106.0
            _draw_diagonal_sheen(img, band_x, 8.8, slope=0.65)

        frames.append(_to_crisp(img))
    return frames


# 15. anim_unimpressed (24 frames, 24 fps, loop=False)
def gen_unimpressed() -> List[bytes]:
    n = 24
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()
        slide = ok.ease_in_out(min(1.0, t / 0.65)) * 8.5

        ok.draw_rounded_eye(
            d, L_CX, 34.0, 34.0, 29.0, r=8.5,
            top_cut=0.47,
            pupil=(slide - 2.2, 3.5, 5.4), highlight=True
        )
        ok.draw_rounded_eye(
            d, R_CX, 34.0, 34.0, 29.0, r=8.5,
            top_cut=0.47,
            pupil=(slide - 2.2, 3.5, 5.4), highlight=True
        )

        # Crisp flat heavy lid bar across tops
        lw = int(round(2.6 * S))
        d.line([(20 * S, 33.0 * S), (56 * S, 33.0 * S)], fill=255, width=lw)
        d.line([(72 * S, 33.0 * S), (108 * S, 33.0 * S)], fill=255, width=lw)

        # Deadpan sweat-drop bead at outer-right corner
        bead_r = 2.8 + 0.4 * math.sin(t * math.pi)
        ok.draw_teardrop(d, 113.0, 23.5, bead_r + 1.2, angle=0.0, shade=0)
        ok.draw_teardrop(d, 113.0, 23.5, bead_r, angle=0.0, shade=255)

        frames.append(_to_crisp(img))
    return frames


# 16. anim_shake_no (24 frames, 24 fps, loop=False)
def gen_shake_no() -> List[bytes]:
    n = 24
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()
        env = 1.0 - 0.28 * t
        shift = math.sin(t * math.pi * 3.0) * 14.5 * env
        l_scale = 1.0 - max(0.0, -shift / 14.5) * 0.30 + max(0.0, shift / 14.5) * 0.06
        r_scale = 1.0 - max(0.0, shift / 14.5) * 0.30 + max(0.0, -shift / 14.5) * 0.06

        ok.draw_rounded_eye(
            d, L_CX + shift, 33.0, 32.0 * l_scale, 33.0, r=9.0,
            top_cut=0.18,
            pupil=(shift * 0.22, 0.0, 5.8 * l_scale), highlight=True
        )
        ok.draw_rounded_eye(
            d, R_CX + shift, 33.0, 32.0 * r_scale, 33.0, r=9.0,
            top_cut=0.18,
            pupil=(shift * 0.22, 0.0, 5.8 * r_scale), highlight=True
        )

        # Crisp flashing bold `X` mark in upper-right corner
        if (i % 6) < 4:
            _draw_x_mark(d, 114.0, 14.0, 12.2, thickness=3.0, shade=255)

        frames.append(_to_crisp(img))
    return frames


# 17. anim_sad (36 frames, 24 fps, loop=False)
def gen_sad() -> List[bytes]:
    n = 36
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()
        # Start clearly drooping so frame 0 reads unmistakably sad
        droop = 0.72 + 0.28 * ok.ease_in_out(min(1.0, t / 0.24))
        tremble = math.sin(t * math.pi * 6.0) * 0.45
        cy = 34.0 + droop * 3.0 + tremble
        ew = 34.0
        eh = 31.0

        ok.draw_rounded_eye(
            d, L_CX, cy, ew, eh, r=10.5,
            slope_top=0.58 * droop,
            pupil=(2.2, 4.2 * droop, 6.4), highlight=True
        )
        ok.draw_rounded_eye(
            d, R_CX, cy, ew, eh, r=10.5,
            slope_top=-0.58 * droop,
            pupil=(-2.2, 4.2 * droop, 6.4), highlight=True
        )

        # Extra glossy lower tear-glint dot inside each pupil
        for px, py in ((L_CX + 3.8, cy + 6.0 * droop), (R_CX - 0.6, cy + 6.0 * droop)):
            gr = 1.5 * S
            d.ellipse([px * S - gr, py * S - gr, px * S + gr, py * S + gr], fill=255)

        # Strong steep drooping sad brows echoing the outer droop
        blw = max(3, int(round(3.8 * S)))
        b_drop = 2.4 * droop
        d.line([(53.0 * S, (11.5 + b_drop * 0.4) * S), (18.5 * S, (25.5 + b_drop) * S)], fill=255, width=blw)
        d.line([(75.0 * S, (11.5 + b_drop * 0.4) * S), (109.5 * S, (25.5 + b_drop) * S)], fill=255, width=blw)

        # Glistening bottom tear-line shimmer inside lower rim of both eyes
        shimmer_phase = t * math.pi * 4.0
        for ecx in (L_CX, R_CX):
            rim_y = cy + eh * 0.34
            wave = math.sin(shimmer_phase + (0.0 if ecx == L_CX else 1.2))
            d.arc(
                [(ecx - ew * 0.44) * S, (rim_y - 3.6) * S, (ecx + ew * 0.44) * S, (rim_y + 2.8) * S],
                12, 168, fill=0, width=max(2, int(round(2.0 * S)))
            )
            glint_x = ecx + wave * 6.5
            glint_w = 4.8 + 1.2 * abs(math.cos(shimmer_phase))
            d.rounded_rectangle(
                [(glint_x - glint_w) * S, (rim_y + 0.3) * S,
                 (glint_x + glint_w) * S, (rim_y + 2.7) * S],
                radius=1.2 * S, fill=255
            )

        # Big clear rolling teardrop swelling on outer lower rim of left eye
        if t < 0.40:
            su = ok.ease_in_out(t / 0.40)
            tr = 2.2 + 3.6 * su
            tx = L_CX - 11.5
            ty = cy + 12.2 + su * 2.2
        else:
            ru = (t - 0.40) / 0.60
            tr = 5.8 - ru * 0.8
            tx = L_CX - 11.5 + math.sin(ru * math.pi * 1.5) * 1.0
            ty = min(57.5, cy + 14.4 + (ru ** 1.25) * 9.5)

        ok.draw_teardrop(d, tx, ty, tr + 1.6, angle=0.0, shade=0)
        ok.draw_teardrop(d, tx, ty, tr, angle=0.0, shade=255)
        if tr >= 2.6:
            d.ellipse([
                (tx - tr * 0.46) * S, (ty - tr * 0.08) * S,
                (tx - tr * 0.05) * S, (ty + tr * 0.42) * S
            ], fill=0)

        frames.append(_to_crisp(img))
    return frames


# 18. anim_scared (32 frames, 24 fps, loop=False)
def gen_scared() -> List[bytes]:
    n = 32
    frames = []
    dart_targets = [-8.5, 8.2, -7.8, 8.5, -8.2, 7.8, -7.4, 8.2]
    left_panic = [(3, 22.0), (8, 16.0), (13, 25.0), (18, 13.0)]
    right_panic = [(123, 21.0), (118, 15.0), (113, 24.0), (108, 12.0)]

    for i in range(n):
        t = i / (n - 1)
        img, d = ok.new_canvas()
        seg = min(len(dart_targets) - 1, int(t * len(dart_targets)))
        gx = dart_targets[seg]
        trem_x = (1.3 if i % 2 == 0 else -1.3)
        trem_y = (0.9 if (i // 2) % 2 == 0 else -0.9)

        # Bold pixel-snapped anime gloom/panic lines
        for idx, (lx, blen) in enumerate(left_panic):
            pulse = 2.8 * math.sin(t * math.pi * 6.0 + idx * 1.3)
            y_end = int(round(max(6.0, blen + pulse))) * S
            d.rectangle([lx * S, 0, (lx + 2) * S - 1, y_end], fill=255)
        for idx, (rx, blen) in enumerate(right_panic):
            pulse = 2.8 * math.sin(t * math.pi * 6.0 + idx * 1.3 + 0.8)
            y_end = int(round(max(6.0, blen + pulse))) * S
            d.rectangle([rx * S, 0, (rx + 2) * S - 1, y_end], fill=255)

        eye_y = 35.0 + trem_y * 0.55
        eye_ox = trem_x * 0.45
        ok.draw_rounded_eye(
            d, L_CX - 1.5 + eye_ox, eye_y, 33.5, 40.0, r=13.5,
            slope_top=0.22,
            pupil=(gx + trem_x, trem_y * 1.1 - 0.5, 2.7), highlight=False
        )
        ok.draw_rounded_eye(
            d, R_CX - 1.5 + eye_ox, eye_y, 33.5, 40.0, r=13.5,
            slope_top=-0.22,
            pupil=(gx + trem_x, trem_y * 1.1 - 0.5, 2.7), highlight=False
        )

        # Big clear sliding sweat drop with black halo cutout
        su = ok.ease_in_out(t)
        sr = 4.8 + 1.5 * math.sin(min(1.0, t * 1.8) * math.pi * 0.5)
        sx = 113.5
        sy = 14.5 + su * 32.0
        ok.draw_teardrop(d, sx, sy, sr + 1.6, angle=0.0, shade=0)
        ok.draw_teardrop(d, sx, sy, sr, angle=0.0, shade=255)
        d.ellipse([
            (sx - sr * 0.45) * S, (sy - sr * 0.12) * S,
            (sx - sr * 0.04) * S, (sy + sr * 0.38) * S
        ], fill=0)

        frames.append(_to_crisp(img))
    return frames


SPECS = [
    ("anim_happy", gen_happy, 24, False),
    ("anim_glee", gen_glee, 24, False),
    ("anim_excited", gen_excited, 24, False),
    ("anim_playful", gen_playful, 24, False),
    ("anim_wink_left", gen_wink_left, 24, False),
    ("anim_wink_right", gen_wink_right, 24, False),
    ("anim_surprise_to_happy", gen_surprise_to_happy, 24, False),
    ("anim_nod_yes", gen_nod_yes, 24, False),
    ("anim_surprised", gen_surprised, 24, False),
    ("anim_confused", gen_confused, 24, False),
    ("anim_suspicious", gen_suspicious, 24, False),
    ("anim_frustrated", gen_frustrated, 24, False),
    ("anim_furious", gen_furious, 24, False),
    ("anim_squint", gen_squint, 24, False),
    ("anim_unimpressed", gen_unimpressed, 24, False),
    ("anim_shake_no", gen_shake_no, 24, False),
    ("anim_sad", gen_sad, 24, False),
    ("anim_scared", gen_scared, 24, False),
]


def main():
    os.makedirs(FRAMES_DIR, exist_ok=True)
    os.makedirs(PREVIEWS_DIR, exist_ok=True)
    total_raw = 0
    total_rle = 0
    for name, fn, fps, loop in SPECS:
        frames = fn()
        _, _, _, raw_b, rle_b = _save_anim(name, frames, fps=fps, loop=loop)
        total_raw += raw_b
        total_rle += rle_b
    print("-" * 76)
    print(f"TOTAL: {len(SPECS)} animations, raw={total_raw}B, rle={total_rle}B ({100.0 * total_rle / max(1, total_raw):.1f}%)")


if __name__ == "__main__":
    main()

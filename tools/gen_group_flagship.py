"""
gen_group_flagship.py - Agent 4 (Flagship 3D Bitmap Animation Generator)

Generates 11 ultra-detailed, funny, 3D-feeling 128x64 1-bit OLED animations
as PackBits RLE PROGMEM C headers under src/animations/frames/
and cyan-tinted animated preview GIFs under previews/.

Uses oled_kit.py directly without modifying it.
"""

import math
import os
import random
import sys
from typing import List, Tuple

from PIL import Image, ImageDraw

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(TOOLS_DIR)
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import oled_kit as ok

WIDTH = ok.WIDTH
HEIGHT = ok.HEIGHT
SCALE = ok.SCALE

FRAMES_DIR = os.path.join(ROOT_DIR, "src", "animations", "frames")
PREVIEWS_DIR = os.path.join(ROOT_DIR, "previews")


# ---------------------------------------------------------------------------
# Local custom high-resolution drawing helpers (4x supersampled coordinates)
# ---------------------------------------------------------------------------

def draw_chevron_eye(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    w: float,
    h: float,
    points_right: bool = True,
    thickness: float = 4.6,
    shade: int = 255,
    curve_bulge: float = 0.0,
    shadow: bool = False,
):
    """Draw a bold squeezed anime '>' or '<' eye with rounded caps (crisp solid 1-bit)."""
    s = SCALE
    x_mid = (cx + (w * 0.42 if points_right else -w * 0.42)) * s
    x_edge = (cx + (-w * 0.48 if points_right else w * 0.48)) * s
    y_top = (cy - h * 0.50) * s
    y_bot = (cy + h * 0.50) * s
    y_mid = (cy + curve_bulge) * s
    lw = max(2, int(round(thickness * s)))
    r = lw * 0.48

    def _stroke(ox: float, oy: float, col: int):
        pts = [(x_edge + ox, y_top + oy), (x_mid + ox, y_mid + oy), (x_edge + ox, y_bot + oy)]
        draw.line(pts, fill=col, width=lw, joint="curve")
        for px, py in pts:
            draw.ellipse([px - r, py - r, px + r, py + r], fill=col)

    if shadow:
        _stroke(1.4 * s, 1.8 * s, int(shade * 0.42))
    _stroke(0.0, 0.0, shade)


def draw_x_mark(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    size: float,
    thickness: float = 3.2,
    shade: int = 255,
):
    """Crisp bold X mark with rounded caps."""
    s = SCALE
    r = size * 0.5 * s
    x = cx * s
    y = cy * s
    lw = max(2, int(round(thickness * s)))
    cr = lw * 0.46
    for x0, y0, x1, y1 in [(x - r, y - r, x + r, y + r), (x - r, y + r, x + r, y - r)]:
        draw.line([(x0, y0), (x1, y1)], fill=shade, width=lw)
        draw.ellipse([x0 - cr, y0 - cr, x0 + cr, y0 + cr], fill=shade)
        draw.ellipse([x1 - cr, y1 - cr, x1 + cr, y1 + cr], fill=shade)


def draw_cloud(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    scale: float = 1.0,
    shade_top: int = 255,
    shade_bot: int = 255,
    outline_cut: bool = False,
):
    """Fluffy layered cloud with crisp silhouette or optional subtle dithered underside."""
    s = scale * SCALE
    x = cx * SCALE
    y = cy * SCALE
    puffs = [
        (-10.0, 1.5, 6.2),
        (-4.5, -2.5, 7.6),
        (3.5, -3.5, 8.2),
        (10.0, 1.0, 6.0),
    ]
    if outline_cut:
        pad = 1.6 * s
        for dx, dy, rad in puffs:
            r0 = rad + 1.6
            draw.ellipse(
                [x + (dx - r0) * s, y + (dy - r0) * s,
                 x + (dx + r0) * s, y + (dy + r0) * s],
                fill=0,
            )
        draw.rounded_rectangle(
            [x - 14.8 * s - pad * 0.4, y - 1.2 * s, x + 14.8 * s + pad * 0.4, y + 7.2 * s],
            radius=3.8 * s,
            fill=0,
        )
    if shade_bot != shade_top:
        for dx, dy, rad in puffs:
            draw.ellipse(
                [x + (dx - rad) * s, y + (dy - rad + 1.2) * s,
                 x + (dx + rad) * s, y + (dy + rad + 1.2) * s],
                fill=shade_bot,
            )
        draw.rounded_rectangle(
            [x - 14.5 * s, y - 1.0 * s, x + 14.5 * s, y + 6.8 * s],
            radius=3.5 * s,
            fill=shade_bot,
        )
    for dx, dy, rad in puffs:
        r2 = rad * (0.88 if shade_bot != shade_top else 1.0)
        draw.ellipse(
            [x + (dx - r2) * s, y + (dy - r2 - 0.5) * s,
             x + (dx + r2) * s, y + (dy + r2 - 0.5) * s],
            fill=shade_top,
        )
    draw.rounded_rectangle(
        [x - 13.8 * s, y - 1.8 * s, x + 13.8 * s, y + 5.6 * s],
        radius=3.2 * s,
        fill=shade_top,
    )


def draw_lightbulb(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    scale: float = 1.0,
    glow: float = 1.0,
    ray_phase: float = 0.0,
):
    """Crisp high-contrast lightbulb with black filament cutout, separated screw threads, and solid rays."""
    s = scale * SCALE
    x = cx * SCALE
    y = cy * SCALE

    # Bold crisp rotating radial light rays
    if glow > 0.15:
        num_rays = 8
        for i in range(num_rays):
            ang = ray_phase + i * (2.0 * math.pi / num_rays)
            if math.sin(ang) > 0.68:
                continue
            inner = (10.0 + 0.6 * math.sin(ray_phase * 2.0 + i)) * s
            outer = (14.4 + 2.2 * glow * ((i % 2) * 0.55 + 0.45 * math.sin(ray_phase * 2.0 + i))) * s
            x0 = x + math.cos(ang) * inner
            y0 = (y - 1.5 * s) + math.sin(ang) * inner
            x1 = x + math.cos(ang) * outer
            y1 = (y - 1.5 * s) + math.sin(ang) * outer
            lw_r = max(2, int(round(1.65 * s)))
            draw.line([(x0, y0), (x1, y1)], fill=255, width=lw_r)
            cr = lw_r * 0.45
            draw.ellipse([x0 - cr, y0 - cr, x0 + cr, y0 + cr], fill=255)
            draw.ellipse([x1 - cr, y1 - cr, x1 + cr, y1 + cr], fill=255)

    # Glass globe (outer circle + tapered neck)
    gr = 7.6 * s
    draw.ellipse([x - gr, y - gr - 1.5 * s, x + gr, y + gr - 1.5 * s], fill=255)
    draw.polygon([
        (x - 5.4 * s, y + 3.0 * s),
        (x + 5.4 * s, y + 3.0 * s),
        (x + 3.6 * s, y + 7.2 * s),
        (x - 3.6 * s, y + 7.2 * s),
    ], fill=255)

    # Crisp black filament cutout inside globe
    lw = max(2, int(round(1.35 * s)))
    draw.line([
        (x - 2.1 * s, y + 5.6 * s),
        (x - 2.5 * s, y - 0.8 * s),
        (x - 0.9 * s, y - 2.5 * s),
        (x + 0.9 * s, y - 0.8 * s),
        (x + 2.5 * s, y - 2.5 * s),
        (x + 2.1 * s, y + 5.6 * s),
    ], fill=0, width=lw, joint="curve")

    # Clean black inner neck separator line
    draw.rectangle([x - 4.0 * s, y + 7.1 * s, x + 4.0 * s, y + 8.1 * s], fill=0)

    # Crisp separated threaded screw base (solid white bars with clear gaps)
    for bi in range(2):
        by = y + (8.4 + bi * 2.6) * s
        bw = (3.4 - bi * 0.3) * s
        draw.rounded_rectangle([x - bw, by, x + bw, by + 1.5 * s], radius=0.6 * s, fill=255)
    # Bottom contact tip
    draw.ellipse([x - 1.9 * s, y + 13.7 * s, x + 1.9 * s, y + 15.8 * s], fill=255)


def draw_3d_eye_shell(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    w: float,
    h: float,
    r: float = 12.0,
    shade: int = 255,
    shadow_shade: int = 0,
    shadow_dx: float = 1.6,
    shadow_dy: float = 2.0,
    **kwargs,
):
    """Draw a razor-sharp rounded eye (optional drop shadow only when shadow_shade > 0)."""
    if shadow_shade > 0:
        ok.draw_rounded_eye(
            draw, cx + shadow_dx, cy + shadow_dy, w, h, r=r, shade=shadow_shade,
            slope_top=kwargs.get("slope_top", 0.0),
            slope_bot=kwargs.get("slope_bot", 0.0),
            top_cut=kwargs.get("top_cut", 0.0),
            bot_cut=kwargs.get("bot_cut", 0.0),
            pupil=None,
            highlight=False,
        )
    ok.draw_rounded_eye(draw, cx, cy, w, h, r=r, shade=shade, **kwargs)


def draw_happy_eye_arch(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    w: float,
    h: float,
    thickness: float = 5.2,
    shade: int = 255,
):
    """Joyful curved crescent arch eye (upside-down U) with rounded tips."""
    s = SCALE
    x0 = (cx - w * 0.5) * s
    y0 = (cy - h * 0.5) * s
    x1 = (cx + w * 0.5) * s
    y1 = (cy + h * 0.7) * s
    lw = max(2, int(round(thickness * s)))
    draw.arc([x0, y0, x1, y1], 192, 348, fill=shade, width=lw)


def apply_horizontal_glitch(img: Image.Image, rng: random.Random, bands: int = 4, max_shift: int = 22) -> Image.Image:
    """Slice 3-4 horizontal bands of the high-res image and shift them left/right."""
    out = img.copy()
    hi_w, hi_h = out.size
    for _ in range(bands):
        band_h = rng.randint(4, 12) * SCALE
        y0 = rng.randint(0, max(0, hi_h - band_h))
        y1 = min(hi_h, y0 + band_h)
        shift = rng.choice([-1, 1]) * rng.randint(5, max_shift) * SCALE
        strip = out.crop((0, y0, hi_w, y1))
        blank = Image.new("L", (hi_w, y1 - y0), 0)
        out.paste(blank, (0, y0))
        out.paste(strip, (shift, y0))
    return out


def _draw_thick_qbezier(
    draw: ImageDraw.ImageDraw,
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    thickness: float,
    shade: int = 255,
    steps: int = 24,
):
    """Draw a silky-smooth constant-thickness quadratic Bezier stroke with rounded caps."""
    s = SCALE
    r = max(1.0, thickness * 0.5 * s)
    for i in range(steps + 1):
        u = i / steps
        om = 1.0 - u
        x = (om * om * p0[0] + 2.0 * om * u * p1[0] + u * u * p2[0]) * s
        y = (om * om * p0[1] + 2.0 * om * u * p1[1] + u * u * p2[1]) * s
        draw.ellipse([x - r, y - r, x + r, y + r], fill=shade)


def draw_smooth_curved_chevron(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    w: float,
    h: float,
    points_right: bool = True,
    thickness: float = 5.0,
    shade: int = 255,
    bulge_y: float = 0.0,
):
    """Cute smooth curved '>' or '<' eye with soft rounded bends (no sharp zigzags)."""
    sign = 1.0 if points_right else -1.0
    x_outer = cx - sign * (w * 0.46)
    x_tip = cx + sign * (w * 0.44)
    y_top = cy - h * 0.46
    y_bot = cy + h * 0.46
    y_mid = cy + bulge_y

    # Two smooth curved arms meeting cleanly at a rounded middle tip
    _draw_thick_qbezier(
        draw,
        (x_outer, y_top),
        (cx - sign * (w * 0.02), y_top + h * 0.14 + bulge_y * 0.4),
        (x_tip, y_mid),
        thickness=thickness,
        shade=shade,
    )
    _draw_thick_qbezier(
        draw,
        (x_outer, y_bot),
        (cx - sign * (w * 0.02), y_bot - h * 0.14 + bulge_y * 0.4),
        (x_tip, y_mid),
        thickness=thickness,
        shade=shade,
    )


def draw_curved_eyebrow(
    draw: ImageDraw.ImageDraw,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    arch: float = -2.2,
    thickness: float = 2.6,
    shade: int = 255,
):
    """Smooth rounded curved eyebrow."""
    mx = (x0 + x1) * 0.5
    my = (y0 + y1) * 0.5 + arch
    _draw_thick_qbezier(draw, (x0, y0), (mx, my), (x1, y1), thickness=thickness, shade=shade, steps=18)


def draw_solid_bird(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    scale: float,
    flap: float,
    facing_right: bool = True,
    shade: int = 255,
    outline_cut: bool = False,
):
    """Crisp, bold solid silhouette bird with thick filled flapping wings (zero 1px dither dots)."""
    s = scale * SCALE
    x = cx * SCALE
    y = cy * SCALE
    dir_x = 1.0 if facing_right else -1.0
    wing_lift = math.sin(flap) * 6.2 * s

    w_tip_y = y - 1.6 * s - wing_lift
    w_mid_y = y - 0.8 * s - wing_lift * 0.55

    def _paint(col: int, pad: float):
        # Swept back wing
        draw.polygon([
            (x - dir_x * (1.2 - pad * 0.3) * s, y - (0.5 + pad * 0.5) * s),
            (x - dir_x * (4.1 + pad * 0.2) * s, w_mid_y - (1.3 + pad) * s),
            (x - dir_x * (7.2 + pad) * s, w_tip_y - pad * 0.6 * s),
            (x - dir_x * (3.9 + pad * 0.2) * s, w_mid_y + (1.6 + pad) * s),
            (x - dir_x * (0.2 - pad * 0.3) * s, y + (1.3 + pad * 0.5) * s),
        ], fill=col)
        # Bold front wing
        draw.polygon([
            (x + dir_x * (0.2 - pad * 0.3) * s, y - (0.7 + pad * 0.5) * s),
            (x + dir_x * (2.9 + pad * 0.2) * s, w_mid_y - (2.1 + pad) * s),
            (x + dir_x * (5.8 + pad) * s, w_tip_y - (0.7 + pad * 0.6) * s),
            (x + dir_x * (2.5 + pad * 0.2) * s, w_mid_y + (1.1 + pad) * s),
            (x - dir_x * (0.8 - pad * 0.3) * s, y + (0.9 + pad * 0.5) * s),
        ], fill=col)
        # Plump body ellipse
        draw.ellipse([x - (3.9 + pad) * s, y - (2.1 + pad) * s, x + (3.9 + pad) * s, y + (2.3 + pad) * s], fill=col)
        # Round head
        hx = x + dir_x * 3.1 * s
        hy = y - 1.4 * s
        hr = (2.1 + pad) * s
        draw.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=col)
        # Sharp little beak
        draw.polygon([
            (hx + dir_x * (1.4 - pad * 0.2) * s, hy - (0.7 + pad * 0.6) * s),
            (hx + dir_x * (3.8 + pad) * s, hy + 0.2 * s),
            (hx + dir_x * (1.4 - pad * 0.2) * s, hy + (1.0 + pad * 0.6) * s),
        ], fill=col)
        # Bold tail wedge
        draw.polygon([
            (x - dir_x * (3.0 - pad * 0.2) * s, y - (0.5 + pad * 0.5) * s),
            (x - dir_x * (6.4 + pad) * s, y - (1.9 + pad * 0.6) * s),
            (x - dir_x * (5.7 + pad) * s, y + (1.0 + pad * 0.6) * s),
            (x - dir_x * (2.8 - pad * 0.2) * s, y + (1.3 + pad * 0.5) * s),
        ], fill=col)

    if outline_cut:
        _paint(0, 1.15)
    _paint(shade, 0.0)


def draw_crisp_blush_bars(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    count: int = 4,
    bar_len: float = 7.4,
    thickness: float = 2.3,
    spacing: float = 4.6,
    tilt: float = 2.8,
    shade: int = 255,
):
    """Bold, unmistakable solid diagonal hatched blush bars (`///`) with rounded caps."""
    if bar_len <= 0.5 or thickness <= 0.4:
        return
    s = SCALE
    r = max(1.0, thickness * 0.5 * s)
    total_w = (count - 1) * spacing
    x_start = cx - total_w * 0.5
    steps = 10
    for i in range(count):
        bx = x_start + i * spacing
        x0 = bx + tilt * 0.5
        y0 = cy - bar_len * 0.5
        x1 = bx - tilt * 0.5
        y1 = cy + bar_len * 0.5
        for st in range(steps + 1):
            u = st / steps
            px = (x0 + (x1 - x0) * u) * s
            py = (y0 + (y1 - y0) * u) * s
            draw.ellipse([px - r, py - r, px + r, py + r], fill=shade)


def draw_plump_teardrop(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    r: float,
    angle: float = 0.0,
    shade: int = 255,
    highlight: bool = True,
):
    """Clean, plump rounded teardrop rotated by angle (radians) with optional tiny specular dot."""
    pts = []
    ca, sa = math.cos(angle), math.sin(angle)
    for i in range(28):
        t = 2.0 * math.pi * i / 28
        # Plumper bulb + gentle tapered tail
        lx = r * math.sin(t) * (1.0 - 0.32 * math.cos(t))
        ly = -r * 1.38 * math.cos(t)
        rx = lx * ca - ly * sa
        ry = lx * sa + ly * ca
        pts.append(((cx + rx) * SCALE, (cy + ry) * SCALE))
    draw.polygon(pts, fill=shade)
    if highlight and r >= 3.0:
        # Subtle specular glint cutout on bulb side
        glx = -r * 0.28
        gly = r * 0.32
        gx = cx + (glx * ca - gly * sa)
        gy = cy + (glx * sa + gly * ca)
        gr = max(1.0, r * 0.24 * SCALE)
        draw.ellipse([gx * SCALE - gr, gy * SCALE - gr, gx * SCALE + gr, gy * SCALE + gr], fill=0)


# ---------------------------------------------------------------------------
# 1. anim_dizzy (48 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_dizzy() -> List[bytes]:
    n_frames = 48
    frames = []
    for f in range(n_frames):
        t = f / n_frames
        img, draw = ok.new_canvas()

        # Subtle woozy swaying head motion (silky 24fps easing)
        head_x = math.sin(t * 4.0 * math.pi) * 4.0
        head_y = math.cos(t * 2.0 * math.pi) * 1.6
        lx = 41.0 + head_x
        rx = 87.0 + head_x
        ly = 41.0 + head_y + math.sin(t * 4.0 * math.pi) * 1.0
        ry = 41.0 + head_y - math.sin(t * 4.0 * math.pi) * 1.0

        # 3D elliptical orbit parameters: 3 bold solid winged birds + 2 crisp stars
        orbit_cx = 64.0 + head_x * 0.55
        orbit_cy = 10.5 + head_y * 0.35
        orbit_rx = 47.0
        orbit_ry = 6.5
        orbit_spin = t * 2.0 * 2.0 * math.pi  # 2 full silky revolutions

        orbiters = []
        for bi in range(3):
            ang = orbit_spin + bi * (2.0 * math.pi / 3.0)
            z = math.sin(ang)  # -1 back, +1 front
            orbiters.append(("bird", ang, z, bi))
        for si in range(2):
            ang = orbit_spin + si * math.pi + math.pi / 3.0
            z = math.sin(ang)
            orbiters.append(("star", ang, z, si))

        orbiters.sort(key=lambda o: o[2])

        def _render_orbiter(kind, ang, z, idx, in_front=False):
            ox = orbit_cx + math.cos(ang) * orbit_rx
            oy = orbit_cy + z * orbit_ry
            depth = (z + 1.0) * 0.5  # 0 far, 1 near
            facing_right = (-math.sin(ang)) >= 0.0
            if kind == "bird":
                sc = 0.66 + depth * 0.68
                flap = f * 0.68 + idx * 2.1
                draw_solid_bird(
                    draw, ox, oy, sc, flap,
                    facing_right=facing_right, shade=255, outline_cut=in_front,
                )
            else:
                sc = 2.6 + depth * 2.4
                tw = 0.84 + 0.16 * math.sin(f * 0.6 + idx * 2.4)
                ok.draw_sparkle(draw, ox, oy, sc * tw, shade=255)

        # Pass 1: Back-half orbiters (smaller & occluded behind eyes)
        for o in orbiters:
            if o[2] < 0.0:
                _render_orbiter(*o, in_front=False)

        # Big round crisp dizzy eyes with subtle squash wobble (no fuzzy drop shadow)
        wob_l = 1.0 + 0.055 * math.sin(t * 6.0 * math.pi)
        wob_r = 1.0 - 0.055 * math.sin(t * 6.0 * math.pi)
        draw_3d_eye_shell(draw, lx, ly, 31.0 * wob_l, 31.0 / wob_l, r=15.5, shade=255, shadow_shade=0)
        draw_3d_eye_shell(draw, rx, ry, 31.0 * wob_r, 31.0 / wob_r, r=15.5, shade=255, shadow_shade=0)

        # Silky counter-rotating Archimedes spirals inside eyes
        spiral_phase = t * 5.0 * 2.0 * math.pi
        ok.draw_spiral_pupil(draw, lx, ly, max_r=11.8, phase=spiral_phase, turns=2.7, thickness=2.25, shade=0)
        ok.draw_spiral_pupil(draw, rx, ry, max_r=11.8, phase=-spiral_phase + 0.7, turns=2.7, thickness=2.25, shade=0)

        # Tiny crisp specular glint dots
        for ex, ey in [(lx, ly), (rx, ry)]:
            hx = (ex - 5.2) * SCALE
            hy = (ey - 5.5) * SCALE
            draw.ellipse([hx - 1.9 * SCALE, hy - 1.9 * SCALE, hx + 1.9 * SCALE, hy + 1.9 * SCALE], fill=255)

        # Pass 2: Front-half orbiters (larger & black-outlined so they pop cleanly over white eyes)
        for o in orbiters:
            if o[2] >= 0.0:
                _render_orbiter(*o, in_front=True)

        frames.append(ok.to_1bit_xbmp(img, threshold=120, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 2. anim_crying (40 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_crying() -> List[bytes]:
    n_frames = 40
    frames = []

    spawn_schedule = [
        # (spawn_frame, vx_mag, vy_init, rad)
        (0.5,  14.5, -24.5, 3.2),
        (6.5,  16.5, -27.5, 3.4),
        (13.0, 13.5, -22.5, 3.1),
        (19.5, 17.5, -28.0, 3.5),
        (26.0, 15.0, -25.0, 3.2),
        (32.5, 16.0, -26.5, 3.3),
    ]

    for f in range(n_frames):
        img, draw = ok.new_canvas()

        # Cute rhythmic sob beats with smooth curved `> <` eyes
        is_sob = f in (9, 10, 11, 22, 23, 24, 33, 34, 35)

        trem_x = math.sin(f * 2.2) * (1.4 if is_sob else 0.9)
        trem_y = math.sin(f * 1.5) * (1.5 if is_sob else 1.0)
        sob_drop = 1.6 if is_sob else 0.0
        lx = 43.0 + trem_x
        rx = 85.0 + trem_x
        ey = 33.5 + trem_y + sob_drop

        # Trembling curved sad eyebrows sloping upward toward center
        brow_trem = math.sin(f * 2.7) * 0.7
        brow_lift = -2.0 if is_sob else 0.0
        draw_curved_eyebrow(
            draw,
            lx - 14.5, ey - 15.5 + brow_trem + brow_lift,
            lx + 11.0, ey - 21.5 - brow_trem * 0.5 + brow_lift,
            arch=-1.6, thickness=2.6, shade=255,
        )
        draw_curved_eyebrow(
            draw,
            rx + 14.5, ey - 15.5 - brow_trem + brow_lift,
            rx - 11.0, ey - 21.5 + brow_trem * 0.5 + brow_lift,
            arch=-1.6, thickness=2.6, shade=255,
        )

        if is_sob:
            bulge = math.sin(f * 2.1) * 0.9
            draw_smooth_curved_chevron(draw, lx, ey + 1.0, 26.0, 20.0, points_right=True, thickness=5.4, shade=255, bulge_y=bulge)
            draw_smooth_curved_chevron(draw, rx, ey + 1.0, 26.0, 20.0, points_right=False, thickness=5.4, shade=255, bulge_y=-bulge)
            draw.ellipse([(lx - 15.2) * SCALE, (ey + 6.0) * SCALE, (lx - 9.4) * SCALE, (ey + 11.8) * SCALE], fill=255)
            draw.ellipse([(rx + 9.4) * SCALE, (ey + 6.0) * SCALE, (rx + 15.2) * SCALE, (ey + 11.8) * SCALE], fill=255)
        else:
            ew, eh, er = 34.0, 22.0, 9.0
            swell = 0.55 + 0.45 * math.sin(f * 0.46)
            shimmer_shift = math.sin(f * 0.72) * 2.2

            for side, cx in [(-1, lx), (1, rx)]:
                ey_s = ey + (math.sin(f * 2.0 + side) * 0.55)
                x0 = (cx - ew * 0.5) * SCALE
                y0 = (ey_s - eh * 0.5) * SCALE
                x1 = (cx + ew * 0.5) * SCALE
                y1 = (ey_s + eh * 0.5) * SCALE
                rad = er * SCALE

                draw.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=255)

                flat_y = (ey_s + eh * 0.46) * SCALE
                draw.rectangle([x0 - 2, flat_y, x1 + 2, y1 + 4], fill=0)
                rim_h = 3.2 + 1.8 * swell
                draw.rounded_rectangle(
                    [x0 + 1.2 * SCALE, flat_y - rim_h * SCALE, x1 - 1.2 * SCALE, flat_y + 1.6 * SCALE],
                    radius=2.0 * SCALE, fill=255,
                )

                pup_ox = -side * 1.2 + math.sin(f * 2.4) * 0.65
                pup_oy = -1.6 + math.cos(f * 2.1) * 0.45
                pw = 16.5 * SCALE
                ph = 11.2 * SCALE
                px0 = (cx + pup_ox) * SCALE - pw * 0.5
                py0 = (ey_s + pup_oy) * SCALE - ph * 0.5
                px1 = (cx + pup_ox) * SCALE + pw * 0.5
                py1 = (ey_s + pup_oy) * SCALE + ph * 0.5
                draw.rounded_rectangle([px0, py0, px1, py1], radius=5.2 * SCALE, fill=0)

                hl_x = (cx + pup_ox - 3.6) * SCALE
                hl_y = (ey_s + pup_oy - 2.4) * SCALE
                draw.ellipse([hl_x - 2.5 * SCALE, hl_y - 2.5 * SCALE, hl_x + 2.5 * SCALE, hl_y + 2.5 * SCALE], fill=255)
                hl2_x = (cx + pup_ox + 3.8) * SCALE
                hl2_y = (ey_s + pup_oy + 2.2) * SCALE
                draw.ellipse([hl2_x - 1.3 * SCALE, hl2_y - 1.3 * SCALE, hl2_x + 1.3 * SCALE, hl2_y + 1.3 * SCALE], fill=255)

                wave_pts = []
                for wi in range(13):
                    u = wi / 12.0
                    wx = (cx - ew * 0.38 + u * ew * 0.76) * SCALE
                    wy = (ey_s + eh * 0.30 - swell * 1.8 + math.sin(u * math.pi * 2.0 + shimmer_shift) * 0.9) * SCALE
                    wave_pts.append((wx, wy))
                draw.line(wave_pts, fill=255, width=max(2, int(round(2.5 * SCALE))), joint="curve")

                ov_r = (1.8 + 1.1 * swell) * SCALE
                ov_x = (cx + side * (ew * 0.44)) * SCALE
                ov_y = (ey_s + eh * 0.38 + swell * 0.8) * SCALE
                draw.ellipse([ov_x - ov_r, ov_y - ov_r, ov_x + ov_r, ov_y + ov_r], fill=255)

        # Crisp plump well-spaced parabolic teardrops + clean bottom bounce splashes
        g = 68.0
        dt_scale = 0.078
        ground_y = 62.0

        for spawn_f, vx_mag, vy0, rad in spawn_schedule:
            age = (f - spawn_f) * dt_scale
            if age < 0.0 or age > 1.85:
                continue

            for side in (-1, 1):
                x0 = (lx - 15.0) if side < 0 else (rx + 15.0)
                y0 = ey + 7.5
                vx = side * vx_mag
                px = x0 + vx * age
                py = y0 + vy0 * age + 0.5 * g * age * age

                if py < ground_y - 0.5:
                    dx = vx
                    dy = vy0 + g * age
                    ang = math.atan2(dy, dx) + math.pi * 0.5
                    draw_plump_teardrop(draw, px, py, rad, angle=ang, shade=255, highlight=True)
                else:
                    disc = vy0 * vy0 - 2.0 * g * (y0 - ground_y)
                    if disc > 0.0:
                        ti = (-vy0 + math.sqrt(disc)) / g
                        sage = age - ti
                        if 0.0 <= sage <= 0.46:
                            ix = max(8.0, min(120.0, x0 + vx * ti))
                            rr = 2.6 + sage * 15.0
                            draw.arc(
                                [(ix - rr) * SCALE, (ground_y - 1.5) * SCALE,
                                 (ix + rr) * SCALE, (ground_y + 2.5) * SCALE],
                                180, 360, fill=255, width=max(2, int(round(1.3 * SCALE))),
                            )
                            for sp in (-1, 0, 1):
                                bvx = sp * 11.5 + side * 2.0
                                bvy = -24.0 + abs(sp) * 4.5
                                bx = ix + bvx * sage
                                by = ground_y + bvy * sage + 0.5 * 105.0 * sage * sage
                                if 2.0 <= bx <= 126.0 and by <= ground_y + 1.0:
                                    br = max(1.0, 1.95 - sage * 2.3) * SCALE
                                    draw.ellipse([bx * SCALE - br, by * SCALE - br, bx * SCALE + br, by * SCALE + br], fill=255)

        frames.append(ok.to_1bit_xbmp(img, threshold=120, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 3. anim_shy (32 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_shy() -> List[bytes]:
    n_frames = 32
    frames = []
    for f in range(n_frames):
        t = f / (n_frames - 1)
        img, draw = ok.new_canvas()

        slide = ok.ease_in_out(min(1.0, t * 1.45))
        dx = slide * 10.5
        dy = slide * 5.0 + math.sin(t * 2.0 * math.pi) * 0.9

        # Silky double flutter blink
        blink = 0.0
        if 9 <= f <= 13:
            blink = math.sin(((f - 9) / 4.0) * math.pi)
        elif 20 <= f <= 24:
            blink = math.sin(((f - 20) / 4.0) * math.pi) * 0.85

        eh = max(4.0, 27.0 * (1.0 - blink * 0.78))
        ew = 26.0 + blink * 2.0
        lx = 42.0 + dx
        rx = 86.0 + dx
        ey = 29.0 + dy

        pupil_x = 3.8 * slide
        pupil_y = 3.2 * slide
        draw_3d_eye_shell(
            draw, lx, ey, ew, eh, r=10.5, shade=255, shadow_shade=0,
            slope_top=-0.16 * slide, top_cut=0.14 * slide, bot_cut=0.06,
            pupil=(pupil_x, pupil_y, 6.4) if blink < 0.5 else None,
            highlight=True,
        )
        draw_3d_eye_shell(
            draw, rx, ey, ew, eh, r=10.5, shade=255, shadow_shade=0,
            slope_top=0.16 * slide, top_cut=0.14 * slide, bot_cut=0.06,
            pupil=(pupil_x, pupil_y, 6.4) if blink < 0.5 else None,
            highlight=True,
        )

        # Bold unmistakable solid diagonal hatched blush bars (`///`) pulsing smoothly
        pulse = 0.62 + 0.38 * (0.5 + 0.5 * math.sin(f * 0.42))
        appear = min(1.0, 0.48 + slide * 0.52)
        bar_len = (5.8 + 2.8 * pulse) * appear
        bar_thick = (1.9 + 0.85 * pulse) * appear
        blush_y = min(56.0, ey + 18.0)
        draw_crisp_blush_bars(draw, lx - 6.5, blush_y, count=4, bar_len=bar_len, thickness=bar_thick, spacing=4.6, tilt=2.8, shade=255)
        draw_crisp_blush_bars(draw, rx + 6.5, blush_y, count=4, bar_len=bar_len, thickness=bar_thick, spacing=4.6, tilt=2.8, shade=255)

        # Crisp shy curved brows
        draw_curved_eyebrow(draw, lx - 9.0, ey - eh * 0.5 - 4.0, lx + 9.0, ey - eh * 0.5 - 7.0, arch=-1.0, thickness=2.0, shade=255)
        draw_curved_eyebrow(draw, rx - 9.0, ey - eh * 0.5 - 7.0, rx + 9.0, ey - eh * 0.5 - 4.0, arch=-1.0, thickness=2.0, shade=255)

        # 2 clean solid floating hearts rising subtly
        hearts = [
            (20.0, 0.0, 4.8, 1.0),
            (110.0, 0.42, 4.3, 0.85),
        ]
        for bx, phase, hsz, spd in hearts:
            u = (t * spd + phase) % 1.0
            hx = bx + math.sin(u * 2.0 * math.pi * 1.5) * 3.5
            hy = 34.0 - u * 26.0
            fade = math.sin(u * math.pi)
            if fade > 0.16:
                ok.draw_heart(draw, hx, hy, hsz * (0.78 + 0.32 * fade), shade=255, highlight=(hsz >= 4.2 and fade > 0.55))

        frames.append(ok.to_1bit_xbmp(img, threshold=120, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 4. anim_shocked (28 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_shocked() -> List[bytes]:
    n_frames = 28
    rng = random.Random(42)
    frames = []
    for f in range(n_frames):
        t = f / (n_frames - 1)
        img, draw = ok.new_canvas()

        # Crisp solid radial anime speed-lines exploding from center
        num_lines = 24
        for i in range(num_lines):
            ang = (i / num_lines) * 2.0 * math.pi + (f % 3) * 0.06 + rng.uniform(-0.03, 0.03)
            r_in = 36.0 + ((i * 7 + f * 4) % 16)
            r_out = 78.0
            x0 = 64.0 + math.cos(ang) * r_in
            y0 = 32.0 + math.sin(ang) * r_in * 0.85
            x1 = 64.0 + math.cos(ang) * r_out
            y1 = 32.0 + math.sin(ang) * r_out * 0.85
            w_line = 2.0 if (i + f) % 3 == 0 else 1.25
            draw.line([(x0 * SCALE, y0 * SCALE), (x1 * SCALE, y1 * SCALE)], fill=255, width=max(2, int(w_line * SCALE)))

        # Eyes zoom big fast with overshoot & intense shake
        zoom = ok.ease_out_back(min(1.0, f / 5.0))
        shake_amp = 3.2 * (1.0 - t * 0.55)
        sx = math.sin(f * 3.4) * shake_amp
        sy = math.cos(f * 4.0) * shake_amp * 0.8

        ew = 22.0 + 13.0 * zoom
        eh = 22.0 + 16.0 * zoom
        lx = 41.0 + sx
        rx = 87.0 + sx
        ey = 33.5 + sy

        # Tiny startled crisp pupils jittering slightly
        px = math.sin(f * 4.5) * 0.9
        py = math.cos(f * 4.1) * 0.9
        draw_3d_eye_shell(draw, lx, ey, ew, eh, r=ew * 0.45, shade=255, shadow_shade=0, pupil=(px, py, 3.2), highlight=False)
        draw_3d_eye_shell(draw, rx, ey, ew, eh, r=ew * 0.45, shade=255, shadow_shade=0, pupil=(px, py, 3.2), highlight=False)

        # Tiny crisp white glint inside each startled pupil
        for ex in (lx, rx):
            hx = (ex + px - 1.1) * SCALE
            hy = (ey + py - 1.2) * SCALE
            draw.ellipse([hx - 1.0 * SCALE, hy - 1.0 * SCALE, hx + 1.0 * SCALE, hy + 1.0 * SCALE], fill=255)

        # Crisp lightning accents flanking eyes during peak shock
        if f in (1, 2, 3, 4, 9, 10, 11, 12):
            ok.draw_bolt(draw, 11.5, 22.0 + (f % 2) * 2.5, 15.0, shade=255)
            ok.draw_bolt(draw, 15.0, 44.0 - (f % 2) * 2.0, 12.0, shade=255)

        # Crisp bold double `!` bouncing on top right
        pop = ok.ease_out_back(min(1.0, max(0.0, (f - 1) / 6.0)))
        if pop > 0.05:
            bounce1 = abs(math.sin((f - 1) * 0.46)) * 4.5
            bounce2 = abs(math.sin((f - 2.5) * 0.46)) * 4.5
            ok.draw_exclamation(draw, 111.0, 15.0 - bounce1, 13.5 * pop, shade=255)
            ok.draw_exclamation(draw, 120.5, 16.5 - bounce2, 12.0 * pop, shade=255)

        # Brief 2-frame impact invert flash (frames 2 and 3)
        if f in (2, 3):
            img = Image.eval(img, lambda p: 255 - p)

        frames.append(ok.to_1bit_xbmp(img, threshold=120, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 5. anim_love (36 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_love() -> List[bytes]:
    n_frames = 36
    frames = []
    # 4 crisp hearts drifting upward in parallax wave paths
    floaters = [
        # (base_x, phase, size, amp, speed, is_small)
        (16.0, 0.05, 4.0, 4.5, 1.0, True),
        (113.0, 0.52, 3.8, 4.0, 0.9, True),
        (64.0, 0.25, 5.4, 5.5, 1.15, False),
        (24.0, 0.72, 4.9, 3.8, 1.25, False),
    ]

    for f in range(n_frames):
        t = f / n_frames
        img, draw = ok.new_canvas()

        # Small outer floating hearts (crisp solid white)
        for bx, ph, sz, amp, spd, is_small in floaters:
            if not is_small:
                continue
            u = (t * spd + ph) % 1.0
            hx = bx + math.sin(u * 2.0 * math.pi * 1.6) * amp
            hy = 62.0 - u * 66.0
            ok.draw_heart(draw, hx, hy, sz, shade=255, highlight=False)

        # Crisp radial sparkles around heart eyes
        for si, (sx, sy) in enumerate([(18, 18), (64, 14), (110, 20), (64, 52)]):
            tw = 0.5 + 0.5 * math.sin(t * 2.0 * math.pi * 2.0 + si * 1.6)
            if tw > 0.45:
                ok.draw_sparkle(draw, sx, sy, 2.4 + tw * 2.8, shade=255)

        # Smooth double-beat heartbeat pulse (lub-dub)
        beat = (
            math.exp(-((t * 2.0 % 1.0 - 0.16) / 0.08) ** 2) * 0.22
            + math.exp(-((t * 2.0 % 1.0 - 0.34) / 0.07) ** 2) * 0.13
        )
        pulse = 1.0 + beat
        bob_y = -beat * 7.5

        # Big glossy pulsing solid heart-shaped eyes
        for cx in (40.5, 87.5):
            cy = 34.0 + bob_y
            sz = 17.5 * pulse
            ok.draw_heart(draw, cx, cy, sz, shade=255, highlight=False)
            # Crisp double black specular cutouts for glossy 3D dome
            hx1 = (cx - sz * 0.36) * SCALE
            hy1 = (cy - sz * 0.25) * SCALE
            hr1 = max(1.8, sz * 0.155 * SCALE)
            draw.ellipse([hx1 - hr1, hy1 - hr1, hx1 + hr1, hy1 + hr1], fill=0)
            hx2 = (cx - sz * 0.15) * SCALE
            hy2 = (cy - sz * 0.43) * SCALE
            hr2 = max(1.2, sz * 0.08 * SCALE)
            draw.ellipse([hx2 - hr2, hy2 - hr2, hx2 + hr2, hy2 + hr2], fill=0)

        # Crisp solid diagonal blush bars beneath heart eyes
        bl_len = 4.8 + beat * 8.0
        draw_crisp_blush_bars(draw, 22.0, 53.0, count=3, bar_len=bl_len, thickness=1.9, spacing=4.2, tilt=2.2, shade=255)
        draw_crisp_blush_bars(draw, 106.0, 53.0, count=3, bar_len=bl_len, thickness=1.9, spacing=4.2, tilt=2.2, shade=255)

        # Foreground floating hearts
        for bx, ph, sz, amp, spd, is_small in floaters:
            if is_small:
                continue
            u = (t * spd + ph) % 1.0
            hx = bx + math.sin(u * 2.0 * math.pi * 1.5 + 1.1) * amp
            hy = 64.0 - u * 70.0
            ok.draw_heart(draw, hx, hy, sz * (0.85 + 0.25 * math.sin(u * math.pi)), shade=255, highlight=True)

        frames.append(ok.to_1bit_xbmp(img, threshold=120, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 6. anim_laughing (32 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_laughing() -> List[bytes]:
    n_frames = 32
    frames = []
    for f in range(n_frames):
        img, draw = ok.new_canvas()

        # Strong silky rhythmic laughing bounce + subtle tilt
        beat_phase = f * 0.65
        bounce_y = -abs(math.sin(beat_phase)) * 6.5
        shake_x = math.sin(beat_phase * 2.0) * 1.8
        tilt = math.sin(beat_phase) * 2.2

        lx = 41.0 + shake_x
        rx = 87.0 + shake_x
        ly = 34.0 + bounce_y + tilt
        ry = 34.0 + bounce_y - tilt

        # Crisp rosy diagonal blush bars below eyes
        draw_crisp_blush_bars(draw, lx - 6.0, ly + 16.0, count=3, bar_len=5.8, thickness=2.0, spacing=4.4, tilt=2.4, shade=255)
        draw_crisp_blush_bars(draw, rx + 6.0, ry + 16.0, count=3, bar_len=5.8, thickness=2.0, spacing=4.4, tilt=2.4, shade=255)

        # Joyful squeezed curved `> <` laughing eyes with bouncy squash
        squash = 1.0 + 0.10 * math.cos(beat_phase * 2.0)
        draw_smooth_curved_chevron(draw, lx, ly, 26.0 * squash, 22.0 / squash, points_right=True, thickness=5.4, shade=255)
        draw_smooth_curved_chevron(draw, rx, ry, 26.0 * squash, 22.0 / squash, points_right=False, thickness=5.4, shade=255)

        # Bouncy joy lines above head on peaks
        if abs(math.sin(beat_phase)) > 0.35:
            for side in (-1, 1):
                ax = 64.0 + side * 34.0 + shake_x
                ay = 11.0 + bounce_y * 0.7
                draw.line([(ax * SCALE, ay * SCALE), ((ax + side * 6) * SCALE, (ay - 5) * SCALE)], fill=255, width=max(2, int(2.0 * SCALE)))
                draw.line([((ax + side * 4) * SCALE, (ay + 3) * SCALE), ((ax + side * 10) * SCALE, ay * SCALE)], fill=255, width=max(2, int(1.6 * SCALE)))

        # Crisp tears of joy flicking outward on laugh beats
        for k in range(6):
            spawn = k * 4.9
            age = (f - spawn) * 0.088
            if 0.0 <= age <= 0.95:
                for side, ox, oy in [(-1, lx - 12.0, ly + 1.0), (1, rx + 12.0, ry + 1.0)]:
                    vx = side * (22.0 + (k % 3) * 4.5)
                    vy = -19.0 - (k % 2) * 5.0
                    px = ox + vx * age
                    py = oy + vy * age + 0.5 * 58.0 * age * age
                    if 0 <= px <= 128 and py <= 62:
                        ang = math.atan2(vy + 58.0 * age, vx) + math.pi * 0.5
                        draw_plump_teardrop(draw, px, py, 2.5 + (1.0 - age) * 0.8, angle=ang, shade=255, highlight=False)

        frames.append(ok.to_1bit_xbmp(img, threshold=120, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 7. anim_sneeze (32 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_sneeze() -> List[bytes]:
    n_frames = 32
    # Crisp, well-spaced discrete parabolic spray droplets bursting rightward-downward
    droplets = [
        # (angle_rad, speed, radius, delay_sec)
        (-0.32, 92.0, 2.5, 0.00),
        (-0.18, 76.0, 2.2, 0.03),
        (-0.08, 108.0, 2.9, 0.00),
        ( 0.02, 86.0, 2.4, 0.04),
        ( 0.12, 102.0, 2.7, 0.01),
        ( 0.22, 74.0, 2.2, 0.05),
        ( 0.30, 96.0, 2.6, 0.02),
        ( 0.42, 68.0, 2.0, 0.06),
        (-0.26, 58.0, 1.9, 0.09),
        ( 0.08, 62.0, 2.1, 0.08),
        ( 0.26, 54.0, 1.8, 0.10),
        (-0.02, 114.0, 2.4, 0.02),
    ]

    frames = []
    for f in range(n_frames):
        img, draw = ok.new_canvas()

        if f <= 11:
            # Beat 1: Slow inhale anticipation squeeze (eyes widen & lift up trembling)
            u = f / 11.0
            e = ok.ease_in_out(u)
            trem = math.sin(f * 3.1) * (1.8 * u * u)
            lx = 41.0 + trem
            rx = 87.0 + trem
            ey = 35.0 - e * 8.0 + math.cos(f * 3.3) * (0.9 * u)
            ew = 26.0 + e * 6.5
            eh = 26.0 + e * 8.5
            draw_3d_eye_shell(
                draw, lx, ey, ew, eh, r=12.0, shade=255, shadow_shade=0,
                pupil=(0.0, -2.5 * e, max(3.5, 6.8 - e * 2.2)),
                highlight=True,
            )
            draw_3d_eye_shell(
                draw, rx, ey, ew, eh, r=12.0, shade=255, shadow_shade=0,
                pupil=(0.0, -2.5 * e, max(3.5, 6.8 - e * 2.2)),
                highlight=True,
            )
            if f >= 6:
                su = (f - 6) / 5.0
                for side in (-1, 1):
                    ix = 64.0 + side * (56.0 - su * 16.0)
                    draw.line([(ix * SCALE, 44 * SCALE), ((ix - side * 7) * SCALE, 47 * SCALE)], fill=255, width=max(2, int(1.7 * SCALE)))
        elif f <= 20:
            # Beat 2: UNMISTAKABLE bold explosive `> <` squeeze
            snap = (f - 12) / 8.0
            recoil_x = math.sin(snap * math.pi) * 6.5
            recoil_y = math.sin(snap * math.pi) * 5.0
            jitter = math.sin(f * 4.0) * (1.8 if f <= 16 else 0.8)
            lx = 36.0 + recoil_x + jitter
            rx = 80.0 + recoil_x + jitter
            ey = 32.0 + recoil_y

            draw_smooth_curved_chevron(draw, lx, ey, 30.0, 22.0, points_right=True, thickness=5.8, shade=255)
            draw_smooth_curved_chevron(draw, rx, ey, 30.0, 22.0, points_right=False, thickness=5.8, shade=255)

            if f in (12, 13, 14, 15, 16):
                for ang in (-0.75, -0.35, 0.35, 0.75, 2.55, -2.55):
                    x0 = 58.0 + recoil_x + math.cos(ang) * 44.0
                    y0 = ey + math.sin(ang) * 24.0
                    x1 = 58.0 + recoil_x + math.cos(ang) * 56.0
                    y1 = ey + math.sin(ang) * 31.0
                    draw.line([(x0 * SCALE, y0 * SCALE), (x1 * SCALE, y1 * SCALE)], fill=255, width=max(2, int(1.9 * SCALE)))
        elif f <= 25:
            # Beat 3: Smooth recoil coming out of explosive `> <`
            u = (f - 21) / 4.0
            lx = 39.0 - math.sin(u * math.pi) * 3.0
            rx = 85.0 - math.sin(u * math.pi) * 3.0
            ey = 36.0 - u * 2.0
            draw_smooth_curved_chevron(draw, lx, ey, 26.0, 18.0, points_right=True, thickness=5.2, shade=255)
            draw_smooth_curved_chevron(draw, rx, ey, 26.0, 18.0, points_right=False, thickness=5.2, shade=255)
        else:
            # Beat 4: Smooth relieved exhale settle
            u = (f - 26) / 5.0
            e = ok.ease_in_out(u)
            eh = 8.0 + e * 16.0
            lx = 41.0
            rx = 87.0
            ey = 36.0 - e * 2.0
            draw_3d_eye_shell(
                draw, lx, ey, 26.0, eh, r=10.0, shade=255, shadow_shade=0,
                top_cut=0.32 * (1.0 - e * 0.5),
                pupil=(0.0, 1.0, 5.2) if e > 0.35 else None,
                highlight=True,
            )
            draw_3d_eye_shell(
                draw, rx, ey, 26.0, eh, r=10.0, shade=255, shadow_shade=0,
                top_cut=0.32 * (1.0 - e * 0.5),
                pupil=(0.0, 1.0, 5.2) if e > 0.35 else None,
                highlight=True,
            )

        # Clean parabolic spray droplets bursting outward
        if 12 <= f <= 27:
            t_burst = (f - 12) * 0.068
            origin_x = 70.0
            origin_y = 48.0
            g = 56.0
            for ang, spd, rad, delay in droplets:
                age = t_burst - delay
                if age < 0.0:
                    continue
                px = origin_x + math.cos(ang) * spd * age
                py = origin_y + math.sin(ang) * spd * age + 0.5 * g * age * age
                if 0.0 <= px <= 127.0 and 0.0 <= py <= 63.0:
                    d_ang = math.atan2(math.sin(ang) * spd + g * age, math.cos(ang) * spd) + math.pi * 0.5
                    draw_plump_teardrop(draw, px, py, rad, angle=d_ang, shade=255, highlight=False)

        frames.append(ok.to_1bit_xbmp(img, threshold=120, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 8. anim_idea (32 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_idea() -> List[bytes]:
    n_frames = 32
    frames = []
    for f in range(n_frames):
        img, draw = ok.new_canvas()

        if f < 7:
            # Beat 1: Smooth thinking glance up-left
            u = ok.ease_in_out(f / 6.0)
            px = -3.0 * u
            py = -2.5 * u
            ew, eh = 26.0, 26.0
            bounce_y = 0.0
        elif f < 12:
            # Beat 2: Eyes widen sharply in realization!
            u = (f - 7) / 4.0
            pop = ok.ease_out_back(u)
            px = 2.6 * u
            py = -2.8 * u
            ew = 26.0 + 5.0 * pop
            eh = 26.0 + 7.5 * pop
            bounce_y = -3.5 * math.sin(u * math.pi)
        else:
            # Beat 3: Excited bright look toward bulb on upper-right
            u = (f - 12) / 19.0
            px = 3.2
            py = -3.0 + math.sin(u * 2.0 * math.pi) * 0.6
            ew = 30.0
            eh = 31.5 + math.sin(u * 4.0 * math.pi) * 0.8
            bounce_y = -1.2 * math.sin(u * 2.0 * math.pi)

        lx = 36.0
        rx = 77.0
        ey = 37.5 + bounce_y

        draw_3d_eye_shell(draw, lx, ey, ew, eh, r=11.5, shade=255, shadow_shade=0, pupil=(px, py, 6.2), highlight=True)
        draw_3d_eye_shell(draw, rx, ey, ew, eh, r=11.5, shade=255, shadow_shade=0, pupil=(px, py, 6.2), highlight=True)

        # Crisp raised excited eyebrows
        if f >= 7:
            bu = min(1.0, (f - 7) / 4.0)
            draw_curved_eyebrow(draw, lx - 11.0, ey - eh * 0.5 - 3.0 - 2.0 * bu, lx + 11.0, ey - eh * 0.5 - 3.0 - 2.0 * bu, arch=-3.2, thickness=2.0, shade=255)
            draw_curved_eyebrow(draw, rx - 11.0, ey - eh * 0.5 - 3.0 - 2.0 * bu, rx + 11.0, ey - eh * 0.5 - 3.0 - 2.0 * bu, arch=-3.2, thickness=2.0, shade=255)

        # Crisp glowing lightbulb popping up above right
        if f >= 8:
            bp = ok.ease_out_back(min(1.0, (f - 8) / 8.0))
            glow = 0.68 + 0.32 * math.sin((f - 8) * 0.58)
            ray_phase = (f - 8) * 0.18
            draw_lightbulb(draw, 104.0, 21.0 - (bp - 1.0) * 8.0, scale=1.08 * bp, glow=glow, ray_phase=ray_phase)

            sparkles = [
                (85.0, 12.0, 3.6, 0.0),
                (121.0, 11.0, 3.3, 1.8),
                (18.0, 21.0, 3.5, 3.1),
                (117.0, 41.0, 2.9, 4.4),
            ]
            for sx, sy, ssz, ph in sparkles:
                tw = 0.3 + 0.7 * (0.5 + 0.5 * math.sin((f - 8) * 0.55 + ph))
                if tw > 0.50:
                    ok.draw_sparkle(draw, sx, sy, ssz * tw * bp, shade=255)

        frames.append(ok.to_1bit_xbmp(img, threshold=120, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 9. anim_music_dance (48 frames, 24 fps, loop=True)
# ---------------------------------------------------------------------------
def gen_anim_music_dance() -> List[bytes]:
    n_frames = 64
    frames = []
    notes = [
        # (base_x, phase, size, double, speed_mult)
        (22.0, 0.0, 6.6, False, 1.0),
        (106.0, 0.5, 7.0, True, 1.0),
        (64.0, 0.25, 5.6, False, 2.0),
    ]

    for f in range(n_frames):
        t = f / n_frames  # 0 .. 47/48 seamless 2-second loop at 24fps
        ang = t * 2.0 * math.pi
        img, draw = ok.new_canvas()

        # Silky groovy side-to-side beat bounce
        sway_x = math.sin(ang) * 7.5
        bounce_y = -abs(math.sin(ang * 2.0)) * 5.2
        tilt = math.sin(ang) * 2.5

        lx = 43.0 + sway_x
        rx = 85.0 + sway_x
        ly = 36.0 + bounce_y + tilt * 0.5
        ry = 36.0 + bounce_y - tilt * 0.5

        # Crisp segmented vertical equalizer bars on left & right edges (solid white)
        for side_idx, base_x in enumerate([3.0, 7.5, 12.0, 112.0, 116.5, 121.0]):
            bar_phase = ang * (2.0 if side_idx % 2 == 0 else 1.0) + side_idx * 1.15
            level = 0.25 + 0.72 * (0.5 + 0.5 * math.sin(bar_phase))
            num_segs = int(round(level * 9))
            for seg in range(num_segs):
                sy1 = 61.0 - seg * 5.6
                sy0 = sy1 - 3.6
                draw.rounded_rectangle(
                    [base_x * SCALE, sy0 * SCALE, (base_x + 3.1) * SCALE, sy1 * SCALE],
                    radius=0.6 * SCALE, fill=255,
                )
            # Crisp peak-hold cap
            peak_y = 61.0 - min(9, num_segs + 1) * 5.6
            draw.rectangle(
                [base_x * SCALE, (peak_y + 1.2) * SCALE, (base_x + 3.1) * SCALE, (peak_y + 2.5) * SCALE],
                fill=255,
            )

        # Joyful bouncing eyes with subtle cheek squint & dancing pupils
        px = math.sin(ang) * 3.2
        py = -math.sin(ang * 2.0) * 1.6
        draw_3d_eye_shell(
            draw, lx, ly, 26.0, 26.0, r=10.5, shade=255, shadow_shade=0,
            bot_cut=0.14 + 0.08 * abs(math.sin(ang * 2.0)),
            pupil=(px, py, 5.8), highlight=True,
        )
        draw_3d_eye_shell(
            draw, rx, ry, 26.0, 26.0, r=10.5, shade=255, shadow_shade=0,
            bot_cut=0.14 + 0.08 * abs(math.sin(ang * 2.0)),
            pupil=(px, py, 5.8), highlight=True,
        )

        # Crisp pulsing blush bars matching beat
        bl_len = 4.2 + 2.2 * abs(math.sin(ang * 2.0))
        draw_crisp_blush_bars(draw, lx - 6.0, ly + 13.5, count=3, bar_len=bl_len, thickness=1.7, spacing=3.8, tilt=2.0, shade=255)
        draw_crisp_blush_bars(draw, rx + 6.0, ry + 13.5, count=3, bar_len=bl_len, thickness=1.7, spacing=3.8, tilt=2.0, shade=255)

        # Bold crisp solid rising single/double music notes
        for bx, ph, nsz, dbl, sm in notes:
            u = (t * sm + ph) % 1.0
            nx = bx + math.sin(u * 2.0 * math.pi + ph * 4.0) * 4.2
            ny = 56.0 - u * 54.0
            fade = math.sin(u * math.pi)
            if fade > 0.14:
                ok.draw_music_note(draw, nx, ny, nsz * (0.82 + 0.24 * fade), double=dbl, shade=255)

        frames.append(ok.to_1bit_xbmp(img, threshold=120, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 10. anim_glitch_error (28 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_glitch_error() -> List[bytes]:
    n_frames = 28
    rng = random.Random(1337)
    frames = []
    for f in range(n_frames):
        img, draw = ok.new_canvas()

        is_spike = f in (2, 3, 4, 9, 10, 15, 16, 17, 22, 23)
        is_x_flash = f in (3, 10, 16, 22)

        lx = 41.0 + (rng.uniform(-4.5, 4.5) if is_spike else 0.0)
        rx = 87.0 + (rng.uniform(-4.5, 4.5) if is_spike else 0.0)
        ey = 33.0 + (rng.uniform(-2.5, 2.5) if is_spike else 0.0)

        # Crisp corner error bracket ticks
        for cx0, cy0, sx, sy in [(4, 4, 1, 1), (123, 4, -1, 1), (4, 59, 1, -1), (123, 59, -1, -1)]:
            draw.line([(cx0 * SCALE, cy0 * SCALE), ((cx0 + sx * 8) * SCALE, cy0 * SCALE)], fill=255, width=max(2, int(1.5 * SCALE)))
            draw.line([(cx0 * SCALE, cy0 * SCALE), (cx0 * SCALE, (cy0 + sy * 8) * SCALE)], fill=255, width=max(2, int(1.5 * SCALE)))

        # Eyes: razor-sharp X error marks alternating with startled eyes
        if is_x_flash:
            draw_x_mark(draw, lx, ey, 26.0, thickness=5.0, shade=255)
            draw_x_mark(draw, rx, ey, 26.0, thickness=5.0, shade=255)
        else:
            ew = 28.0 if not is_spike else 31.0
            eh = 26.0 if not is_spike else 29.0
            draw_3d_eye_shell(draw, lx, ey, ew, eh, r=7.0, shade=255, shadow_shade=0)
            draw_3d_eye_shell(draw, rx, ey, ew, eh, r=7.0, shade=255, shadow_shade=0)
            if is_spike:
                draw_x_mark(draw, lx, ey, 14.5, thickness=3.2, shade=0)
                draw_x_mark(draw, rx, ey, 14.5, thickness=3.2, shade=0)
            else:
                draw.rectangle([(lx - 4.0) * SCALE, (ey - 4.0) * SCALE, (lx + 4.0) * SCALE, (ey + 4.0) * SCALE], fill=0)
                draw.rectangle([(rx - 4.0) * SCALE, (ey - 4.0) * SCALE, (rx + 4.0) * SCALE, (ey + 4.0) * SCALE], fill=0)

        # Crisp static noise speckles
        num_specks = 36 if is_spike else 10
        for _ in range(num_specks):
            sx = rng.randint(0, 125)
            sy = rng.randint(0, 62)
            sw = rng.randint(1, 5 if is_spike else 2)
            sh = 1 if rng.random() > 0.25 else 2
            col = 255 if rng.random() > 0.35 else 0
            draw.rectangle([sx * SCALE, sy * SCALE, (sx + sw) * SCALE, (sy + sh) * SCALE], fill=col)

        if is_spike:
            for _ in range(3):
                ty = rng.randint(4, 60)
                draw.line([(0, ty * SCALE), (128 * SCALE, ty * SCALE)], fill=255, width=max(2, int(1.0 * SCALE)))
            img = apply_horizontal_glitch(img, rng, bands=rng.randint(3, 4), max_shift=22)

        # Brief partial negative bar on peak glitch frames
        if f in (10, 23):
            band_y0 = rng.randint(16, 36) * SCALE
            band_y1 = band_y0 + 12 * SCALE
            band = img.crop((0, band_y0, WIDTH * SCALE, band_y1))
            band = Image.eval(band, lambda p: 255 - p)
            img.paste(band, (0, band_y0))

        frames.append(ok.to_1bit_xbmp(img, threshold=120, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 11. anim_daydream (48 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_daydream() -> List[bytes]:
    n_frames = 48
    frames = []
    stars = [
        (16.0, 14.0, 3.4, 0.0),
        (54.0, 8.0, 2.8, 1.3),
        (78.0, 10.0, 3.6, 2.5),
        (114.0, 16.0, 3.2, 3.9),
        (33.0, 6.0, 2.5, 5.1),
        (102.0, 7.0, 2.6, 0.8),
    ]
    for f in range(n_frames):
        t = f / (n_frames - 1)
        # Render subtle background clouds on a separate layer for clean optional Bayer dither
        bg_img, bg_draw = ok.new_canvas()
        c1_x = -12.0 + t * 152.0
        draw_cloud(bg_draw, c1_x, 15.0 + math.sin(t * 2.0 * math.pi) * 1.4, scale=0.82, shade_top=140, shade_bot=75)
        bg_xbmp = ok.to_1bit_xbmp(bg_img, use_dither=True)

        # Render crisp foreground (eyes, stars, thought dots, foreground cloud) with use_dither=False
        fg_img, fg_draw = ok.new_canvas()

        # Twinkling crisp stars
        for sx, sy, ssz, ph in stars:
            tw = 0.4 + 0.6 * (0.5 + 0.5 * math.sin(t * 4.0 * math.pi + ph))
            if tw > 0.52:
                ok.draw_sparkle(fg_draw, sx, sy, ssz * tw, shade=255)

        # Silky dreamy eyes looking high up-right with gentle float
        float_y = math.sin(t * 2.0 * math.pi) * 2.0
        float_x = math.cos(t * 2.0 * math.pi) * 1.0
        lx = 41.0 + float_x
        rx = 87.0 + float_x
        ey = 38.0 + float_y

        px = 4.6 + math.sin(t * 2.0 * math.pi) * 1.0
        py = -5.2 + math.cos(t * 2.0 * math.pi) * 0.7

        draw_3d_eye_shell(
            fg_draw, lx, ey, 29.0, 28.0, r=12.0, shade=255, shadow_shade=0,
            top_cut=0.14, bot_cut=0.10,
            pupil=(px, py, 6.2), highlight=True,
        )
        draw_3d_eye_shell(
            fg_draw, rx, ey, 29.0, 28.0, r=12.0, shade=255, shadow_shade=0,
            top_cut=0.14, bot_cut=0.10,
            pupil=(px, py, 6.2), highlight=True,
        )

        # Crisp dreamy sparkle glint inside each pupil
        for ex in (lx, rx):
            ok.draw_sparkle(fg_draw, ex + px - 1.5, ey + py - 1.5, 2.3, shade=255)

        # Closer fluffy cloud drifting along lower edge (crisp silhouette with black separator)
        c2_x = 138.0 - t * 145.0
        draw_cloud(fg_draw, c2_x, 54.0 + math.cos(t * 2.0 * math.pi) * 1.2, scale=0.90, shade_top=255, shade_bot=255, outline_cut=True)

        # Crisp rising thought-bubble dots toward upper-right sky
        for di, (dx, dy, dr) in enumerate([(106.0, 34.0, 1.9), (112.0, 27.0, 2.6), (119.0, 19.0, 3.4)]):
            pulse = 0.72 + 0.28 * math.sin(t * 4.0 * math.pi - di * 1.1)
            rr = dr * pulse * SCALE
            fg_draw.ellipse(
                [dx * SCALE - rr, (dy + float_y * 0.4) * SCALE - rr,
                 dx * SCALE + rr, (dy + float_y * 0.4) * SCALE + rr],
                fill=255,
            )

        fg_xbmp = ok.to_1bit_xbmp(fg_img, threshold=120, use_dither=False)
        # Composite: subtle Bayer-dithered far cloud OR crisp solid foreground
        merged = bytes(a | b for a, b in zip(bg_xbmp, fg_xbmp))
        frames.append(merged)
    return frames


# ---------------------------------------------------------------------------
# Main runner
# ---------------------------------------------------------------------------

ANIMATIONS = [
    ("anim_dizzy",       gen_anim_dizzy,       24, False),
    ("anim_crying",      gen_anim_crying,      24, False),
    ("anim_shy",         gen_anim_shy,         24, False),
    ("anim_shocked",     gen_anim_shocked,     24, False),
    ("anim_love",        gen_anim_love,        24, False),
    ("anim_laughing",    gen_anim_laughing,    24, False),
    ("anim_sneeze",      gen_anim_sneeze,      24, False),
    ("anim_idea",        gen_anim_idea,        24, False),
    ("anim_music_dance", gen_anim_music_dance, 24, True),
    ("anim_glitch_error",gen_anim_glitch_error,24, False),
    ("anim_daydream",    gen_anim_daydream,    24, False),
]


def main():
    os.makedirs(FRAMES_DIR, exist_ok=True)
    os.makedirs(PREVIEWS_DIR, exist_ok=True)

    total_frames = 0
    total_raw = 0
    total_rle = 0

    print(f"{'Animation':<20} {'Frames':>6} {'FPS':>4} {'Loop':>5} {'Raw (B)':>9} {'RLE (B)':>9} {'Ratio':>7}")
    print("-" * 68)

    for name, gen_fn, fps, loop in ANIMATIONS:
        raw_frames = gen_fn()
        hdr_path = os.path.join(FRAMES_DIR, f"{name}.h")
        gif_path = os.path.join(PREVIEWS_DIR, f"{name}.gif")

        raw_b, rle_b = ok.emit_anim_header(hdr_path, name, raw_frames, fps=fps, loop=loop)
        ok.save_preview_gif(raw_frames, gif_path, fps=fps, scale=2)

        total_frames += len(raw_frames)
        total_raw += raw_b
        total_rle += rle_b
        ratio = 100.0 * rle_b / max(1, raw_b)
        print(f"{name:<20} {len(raw_frames):>6} {fps:>4} {str(loop):>5} {raw_b:>9} {rle_b:>9} {ratio:>6.1f}%")

    print("-" * 68)
    print(f"{'TOTAL':<20} {total_frames:>6} {'':>4} {'':>5} {total_raw:>9} {total_rle:>9} {100.0*total_rle/max(1,total_raw):>6.1f}%")
    print(f"\nHeaders written to:  {FRAMES_DIR}")
    print(f"Previews written to: {PREVIEWS_DIR}")


if __name__ == "__main__":
    main()

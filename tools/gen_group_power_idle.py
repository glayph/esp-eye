"""
gen_group_power_idle.py - Agent 3 (Power, Idle & Sleep 24 FPS Crisp Bitmap Generator)

Generates 10 true multi-frame 128x64 1-bit PROGMEM C headers under
  /tmp/esp32_eyes/esp32-eyes/src/animations/frames/
and preview GIFs under
  /tmp/esp32_eyes/esp32-eyes/previews/

All 10 animations run at 24 FPS with crisp high-contrast 1-bit rendering
(use_dither=False) so every eye, lid, battery bar, lightning bolt, teardrop,
and floating Z is razor-sharp on a 128x64 OLED.

Uses /tmp/esp32_eyes/esp32-eyes/tools/oled_kit.py (unmodified).
"""

import math
import os
import sys
from typing import List, Tuple

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import oled_kit as ok

ROOT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
FRAMES_DIR = os.path.join(ROOT_DIR, "src", "animations", "frames")
PREVIEWS_DIR = os.path.join(ROOT_DIR, "previews")

LX = 40.0
RX = 88.0
CY = 32.0
S = ok.SCALE
THRESHOLD = 115


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def draw_dual_eyes(
    draw,
    w: float,
    h: float,
    r: float = 9.0,
    dx: float = 0.0,
    dy: float = 0.0,
    sep_offset: float = 0.0,
    pupil: Tuple[float, float, float] = None,
    slope_top: float = 0.0,
    slope_bot: float = 0.0,
    top_cut: float = 0.0,
    bot_cut: float = 0.0,
    shade: int = 255,
    highlight: bool = True,
    extra_spec: Tuple[float, float, float] = None,
):
    """Draw symmetric left and right rounded eyes with optional secondary catchlight."""
    lcx = LX + dx - sep_offset
    rcx = RX + dx + sep_offset
    cy = CY + dy
    ok.draw_rounded_eye(
        draw, lcx, cy, w, h, r=r, shade=shade,
        slope_top=slope_top, slope_bot=slope_bot,
        top_cut=top_cut, bot_cut=bot_cut,
        pupil=pupil, highlight=highlight,
    )
    ok.draw_rounded_eye(
        draw, rcx, cy, w, h, r=r, shade=shade,
        slope_top=-slope_top, slope_bot=-slope_bot,
        top_cut=top_cut, bot_cut=bot_cut,
        pupil=pupil, highlight=highlight,
    )
    if extra_spec is not None and h > 8 and w > 8:
        sx, sy, sr = extra_spec
        if sr >= 0.35:
            for ecx in (lcx, rcx):
                ex = (ecx + sx) * S
                ey = (cy + sy) * S
                er = max(1.0, sr * S)
                draw.ellipse([ex - er, ey - er, ex + er, ey + er], fill=255)


def draw_3d_crescent_eye(
    draw,
    cx: float,
    cy: float,
    w: float,
    depth: float,
    thickness: float = 3.4,
    shade: int = 255,
    steps: int = 32,
):
    """Draw a smooth tapered curved closed crescent eye (︶ or ︵)."""
    if w < 2:
        return
    upper_pts = []
    lower_pts = []
    for i in range(steps + 1):
        u = (i / steps) * 2.0 - 1.0  # -1..1
        x = cx + u * (w / 2.0)
        curve = (1.0 - u * u) * depth
        taper = math.sqrt(max(0.0, 1.0 - u * u))
        t = thickness * (0.34 + 0.66 * taper)
        upper_pts.append((x * S, (cy + curve - t * 0.45) * S))
        lower_pts.append((x * S, (cy + curve + t * 0.55) * S))
    poly = upper_pts + list(reversed(lower_pts))
    draw.polygon(poly, fill=shade)


def draw_corner_pulse_ring(
    draw,
    cx: float,
    cy: float,
    radius: float,
    start_deg: float,
    end_deg: float,
    thickness: float = 1.2,
    shade: int = 255,
):
    if radius <= 1.0 or thickness <= 0.25 or shade <= 5:
        return
    bbox = [(cx - radius) * S, (cy - radius) * S, (cx + radius) * S, (cy + radius) * S]
    draw.arc(bbox, start_deg, end_deg, fill=shade, width=max(1, int(round(thickness * S))))


def draw_crisp_z(draw, cx: float, cy: float, size: float, shade: int = 255):
    """Crisp, bold, unmistakably legible Z glyph for 1-bit OLED."""
    if size < 2.2:
        return
    s = size * S
    x = cx * S
    y = cy * S
    lw = max(2, int(round(max(1.25, size * 0.24) * S)))
    hw = s * 0.46
    hh = s * 0.46
    # Top bar
    draw.line([(x - hw, y - hh), (x + hw, y - hh)], fill=shade, width=lw)
    # Diagonal
    draw.line([(x + hw, y - hh), (x - hw, y + hh)], fill=shade, width=lw)
    # Bottom bar
    draw.line([(x - hw, y + hh), (x + hw, y + hh)], fill=shade, width=lw)


# ---------------------------------------------------------------------------
# 1. anim_startup (36 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_startup() -> List[bytes]:
    n = 36
    frames = []
    for i in range(n):
        img, draw = ok.new_canvas()

        if i == 0:
            # Pitch black power-off frame
            pass
        elif 1 <= i <= 5:
            # Crisp glowing horizontal beam expands cleanly from center
            t = (i - 1) / 4.0
            e = ok.ease_out_cubic(t)
            bw = lerp(8.0, 96.0, e)
            bh = 1.6 if i <= 2 else lerp(1.6, 2.8, (i - 2) / 3.0)
            draw.rounded_rectangle(
                [(64 - bw / 2.0) * S, (CY - bh / 2.0) * S,
                 (64 + bw / 2.0) * S, (CY + bh / 2.0) * S],
                radius=bh * 0.5 * S, fill=255,
            )
            # Central power-on flare dot
            fr = lerp(3.4, 1.8, e)
            draw.ellipse([(64 - fr) * S, (CY - fr) * S, (64 + fr) * S, (CY + fr) * S], fill=255)

        elif 6 <= i <= 11:
            # Beam splits and expands into sleek rounded eyes with overshoot
            t = (i - 6) / 5.0
            eb = ok.ease_out_back(t)
            e = ok.ease_in_out(t)
            w = lerp(22.0, 28.5, e)
            h = max(2.4, lerp(2.8, 32.5, eb))
            r = lerp(1.8, 9.2, e)
            # Crisp connecting line fading out by shrinking length
            if i <= 7:
                half_len = 10.0 if i == 6 else 5.0
                draw.line([((64 - half_len) * S, CY * S), ((64 + half_len) * S, CY * S)],
                          fill=255, width=max(2, int(round(1.4 * S))))
            pupil = (0.0, 0.0, lerp(1.4, 5.2, e)) if h > 14 else None
            draw_dual_eyes(draw, w, h, r=r, pupil=pupil, highlight=(h > 18))

        elif 12 <= i <= 18:
            # Crisp expanding radar/scan ring + diagonal glint sweeping across eyes
            t = (i - 12) / 6.0
            ring_r = lerp(10.0, 56.0, t)
            if t < 0.9:
                # Use crisp segmented radar arcs at full contrast (no muddy dither)
                for base_deg in (20, 110, 200, 290):
                    span = lerp(68.0, 26.0, t)
                    draw_corner_pulse_ring(draw, 64.0, CY, ring_r, base_deg, base_deg + span,
                                           thickness=1.2, shade=255)

            draw_dual_eyes(draw, 28.5, 32.5, r=9.2, pupil=(0.0, 0.0, 5.2), highlight=True)

            # Sweeping diagonal radar glint across each eye
            glint_x = lerp(-15.0, 15.0, ok.ease_in_out(t))
            if -12.0 <= glint_x <= 12.0:
                for ecx in (LX, RX):
                    gx = ecx + glint_x
                    draw.line(
                        [((gx - 2.6) * S, (CY + 14.0) * S), ((gx + 2.6) * S, (CY - 14.0) * S)],
                        fill=255, width=max(2, int(round(1.7 * S))),
                    )
                    by = CY + math.sin(t * math.pi * 2.0) * 6.0
                    draw.ellipse(
                        [(gx - 2.1) * S, (by - 2.1) * S, (gx + 2.1) * S, (by + 2.1) * S],
                        fill=255,
                    )

        elif 19 <= i <= 27:
            # Smooth left -> right look -> center
            if i <= 21:
                t = (i - 19) / 2.0
                dx = lerp(0.0, -2.2, ok.ease_out_cubic(t))
                px = lerp(0.0, -5.2, ok.ease_out_cubic(t))
            elif i <= 25:
                t = (i - 22) / 3.0
                dx = lerp(-2.2, 2.2, ok.ease_in_out(t))
                px = lerp(-5.2, 5.2, ok.ease_in_out(t))
            else:
                t = (i - 26) / 1.0
                dx = lerp(2.2, 0.0, ok.ease_out_cubic(t))
                px = lerp(5.2, 0.0, ok.ease_out_cubic(t))
            draw_dual_eyes(
                draw, 28.5, 32.5, r=9.2, dx=dx,
                pupil=(px, 0.0, 5.2), highlight=True,
                extra_spec=(px + 1.9, -4.1, 0.95),
            )

        else:
            # 28..35: Crisp double blink + smooth settle
            blink_h = {28: 16.0, 29: 3.4, 30: 25.0, 31: 14.0, 32: 3.2, 33: 24.0, 34: 34.0, 35: 32.5}[i]
            blink_w = {28: 30.2, 29: 32.8, 30: 29.2, 31: 30.6, 32: 33.0, 33: 29.4, 34: 28.0, 35: 28.5}[i]
            blink_r = 1.8 if blink_h < 8 else 9.2
            pupil = (0.0, 0.0, 5.2) if blink_h > 16 else None
            draw_dual_eyes(draw, blink_w, blink_h, r=blink_r, pupil=pupil, highlight=(blink_h > 18))

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 2. anim_sleep (40 frames, 24 fps, loop=True)
# ---------------------------------------------------------------------------
def gen_anim_sleep() -> List[bytes]:
    n = 40
    frames = []
    for i in range(n):
        img, draw = ok.new_canvas()
        phase = 2.0 * math.pi * i / n
        breath = math.sin(phase)

        # Smooth breathing closed crescent eyes (crisp solid white)
        w = 26.0 + breath * 1.5
        depth = 5.6 + breath * 0.75
        thickness = 3.4 + breath * 0.35
        cy = 34.0 + breath * 1.4

        draw_3d_crescent_eye(draw, LX, cy, w, depth, thickness=thickness, shade=255)
        draw_3d_crescent_eye(draw, RX, cy, w, depth, thickness=thickness, shade=255)

        # 3 crisp floating 'Z' glyphs drifting upward in a curved sine arc
        # Scale cleanly in/out by size (no gray dither fading!)
        for k in range(3):
            u = ((i / n) + (k / 3.0)) % 1.0  # 0..1 lifecycle
            zx = 97.0 + u * 21.0 + math.sin(u * 2.0 * math.pi + k) * 3.2
            zy = 30.0 - u * 23.0
            base_size = lerp(4.2, 10.2, u)
            if u < 0.14:
                env = u / 0.14
            elif u > 0.84:
                env = (1.0 - u) / 0.16
            else:
                env = 1.0
            z_size = base_size * clamp(env)
            if z_size >= 2.6:
                draw_crisp_z(draw, zx, zy, z_size, shade=255)

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 3. anim_wake_up (30 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_wake_up() -> List[bytes]:
    n = 32
    frames = []
    for i in range(n):
        img, draw = ok.new_canvas()

        if i <= 3:
            # Drowsy trembling half-slit eyes
            jit = -0.6 if i % 2 == 0 else 0.6
            h = 6.5 + i * 1.0
            draw_dual_eyes(draw, 29.0, h, r=4.0, dy=3.2 + jit, top_cut=0.22,
                           pupil=(0.0, 1.0, 2.8), highlight=False)

        elif 4 <= i <= 9:
            # Flickering open
            seq_h = [11.0, 16.5, 20.5, 13.0, 18.5, 24.0]
            seq_cut = [0.34, 0.22, 0.14, 0.28, 0.18, 0.08]
            idx = i - 4
            jit = -0.5 if idx % 2 == 0 else 0.5
            h = seq_h[idx]
            draw_dual_eyes(
                draw, 28.5, h, r=7.8, dy=2.0 + jit,
                top_cut=seq_cut[idx],
                pupil=(0.0, 0.5, lerp(3.4, 4.9, idx / 5.0)),
                highlight=(h >= 17.5),
            )

        elif 10 <= i <= 12:
            # Crisp 3-frame rub/stretch with solid motion arcs
            shift = (-1.9, 1.9, -0.8)[i - 10]
            draw_dual_eyes(draw, 32.0, 13.5, r=6.8, dx=-shift * 0.5, dy=0.8,
                           shade=255, pupil=(shift * 0.45, 0.0, 3.6), highlight=False)
            draw_corner_pulse_ring(draw, LX + shift, CY + 1.0, 18.5, 195, 250, thickness=1.3, shade=255)
            draw_corner_pulse_ring(draw, RX + shift, CY + 1.0, 18.5, 290, 345, thickness=1.3, shade=255)

        elif 13 <= i <= 20:
            # Bright alert eye expansion with crisp 4-point sparkles
            t = (i - 13) / 7.0
            eb = ok.ease_out_back(clamp(t * 1.4))
            w = lerp(27.0, 30.8, clamp(eb))
            h = lerp(22.0, 36.2, clamp(eb))
            draw_dual_eyes(
                draw, w, h, r=10.0, dy=-1.0,
                pupil=(0.0, -0.5, 5.4), highlight=True,
                extra_spec=(2.2, -4.6, 1.1),
            )
            sp_s = math.sin(t * math.pi) * 5.6
            if sp_s > 1.4:
                ok.draw_sparkle(draw, 20.0, 13.0, sp_s, shade=255)
                ok.draw_sparkle(draw, 108.0, 15.0, sp_s * 0.85, shade=255)

        elif 21 <= i <= 27:
            # Silky eased recovery blink (no harsh 1-frame snap)
            blink_h = {21: 26.5, 22: 14.0, 23: 3.8, 24: 13.5, 25: 24.5, 26: 31.5, 27: 33.8}[i]
            blink_w = {21: 30.2, 22: 31.0, 23: 32.4, 24: 30.6, 25: 29.4, 26: 28.6, 27: 28.2}[i]
            r = 2.2 if blink_h < 8 else 9.4
            pupil = (0.0, 0.0, 5.1) if blink_h > 15 else None
            draw_dual_eyes(draw, blink_w, blink_h, r=r, pupil=pupil, highlight=(blink_h > 18))

        else:
            # 28..31: Settled bright alert eyes
            t = (i - 28) / 3.0
            draw_dual_eyes(
                draw, lerp(28.6, 28.0, t), lerp(33.2, 32.0, t), r=9.2,
                pupil=(0.0, 0.0, 5.2), highlight=True,
                extra_spec=(2.0, -4.2, 0.9),
            )

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 4. anim_yawn (40 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_yawn() -> List[bytes]:
    n = 40
    frames = []

    def draw_yawn_teardrop(draw, cx: float, cy: float, r: float, angle: float, sparkle: float = 0.0):
        """Draw a crisp glistening teardrop with black separation halo and specular cutout."""
        if r <= 0.8:
            return
        # Clean black outline halo so teardrop stays razor-sharp near crescent corner
        ok.draw_teardrop(draw, cx, cy, r + 1.1, angle=angle, shade=0)
        ok.draw_teardrop(draw, cx, cy, r, angle=angle, shade=255)
        # Inner specular highlight cutout for glassy liquid look
        if r >= 2.0:
            hr = max(0.85, r * 0.25)
            gx = cx + math.sin(angle) * r * 0.28 - r * 0.16
            gy = cy - r * 0.22
            draw.ellipse(
                [(gx - hr) * S, (gy - hr) * S, (gx + hr) * S, (gy + hr) * S],
                fill=0,
            )
        if sparkle > 1.2:
            ok.draw_sparkle(draw, cx + (1.4 if angle > 0 else -1.4), cy - r * 1.0, sparkle, shade=255)

    for i in range(n):
        img, draw = ok.new_canvas()

        if i <= 3:
            # 0..3: Drowsy resting eyes beginning to droop
            t = i / 3.0
            e = ok.ease_in_out(t)
            w = lerp(28.0, 29.0, e)
            h = lerp(31.5, 25.0, e)
            dy = lerp(0.0, 1.2, e)
            top_cut = lerp(0.04, 0.16, e)
            pupil = (0.0, lerp(0.4, 1.3, e), lerp(5.0, 4.4, e))
            draw_dual_eyes(draw, w, h, r=9.0, dy=dy, top_cut=top_cut, pupil=pupil, highlight=True)

        elif 4 <= i <= 10:
            # 4..10: Slow heavy squeeze-down
            t = (i - 4) / 6.0
            e = ok.ease_in_out(t)
            w = lerp(29.0, 27.0, e)
            h = lerp(24.0, 7.0, e)
            dy = lerp(1.2, 4.9, e)
            top_cut = lerp(0.16, 0.34, e)
            bot_cut = lerp(0.02, 0.20, e)
            slope_top = lerp(0.04, 0.16, e)
            pupil = (0.0, lerp(1.3, 1.8, e), lerp(4.4, 2.2, e)) if h > 13.0 else None
            draw_dual_eyes(
                draw, w, h, r=lerp(8.5, 3.2, e), dy=dy,
                top_cut=top_cut, bot_cut=bot_cut, slope_top=slope_top,
                pupil=pupil, highlight=(h > 17.5),
            )

        elif 11 <= i <= 14:
            # 11..14: Morph smoothly into unmistakable squeezed yawn crescent arcs
            t = (i - 11) / 3.0
            e = ok.ease_in_out(t)
            cy = lerp(35.0, 36.2, e)
            w = lerp(27.0, 25.0, e)
            depth = lerp(-2.0, -5.8, e)
            thick = lerp(3.0, 4.2, e)
            draw_3d_crescent_eye(draw, LX + 0.8 * e, cy, w, depth, thickness=thick, shade=255)
            draw_3d_crescent_eye(draw, RX - 0.8 * e, cy, w, depth, thickness=thick, shade=255)
            if i >= 13:
                draw_3d_crescent_eye(draw, LX + 0.8, cy + 5.6, w * 0.58, -1.6, thickness=1.35, shade=255)
                draw_3d_crescent_eye(draw, RX - 0.8, cy + 5.6, w * 0.58, -1.6, thickness=1.35, shade=255)

        elif 15 <= i <= 22:
            # 15..22: Deep yawn hold — squeezed arcs + lower squint creases + 2 crisp outer teardrops
            t = (i - 15) / 7.0
            tremble = math.sin(t * math.pi * 5.0) * 0.55
            cy = 36.2 + tremble * 0.65
            w = 24.8 + math.sin(t * math.pi) * 1.5
            depth = lerp(-5.6, -6.8, math.sin(t * math.pi * 0.85))
            draw_3d_crescent_eye(draw, LX + 1.0, cy, w, depth, thickness=4.2, shade=255)
            draw_3d_crescent_eye(draw, RX - 1.0, cy, w, depth, thickness=4.2, shade=255)

            # Crisp lower squint creases
            draw_3d_crescent_eye(draw, LX + 1.0, cy + 5.9, w * 0.62, -2.0, thickness=1.4, shade=255)
            draw_3d_crescent_eye(draw, RX - 1.0, cy + 5.9, w * 0.62, -2.0, thickness=1.4, shade=255)

            # Crisp outer-brow tension ticks
            draw_corner_pulse_ring(draw, LX - 2.0, cy - 3.5, 14.5, 200, 238, thickness=1.2, shade=255)
            draw_corner_pulse_ring(draw, RX + 2.0, cy - 3.5, 14.5, 302, 340, thickness=1.2, shade=255)

            # 2 unmistakable glistening outer teardrops
            tr = lerp(2.2, 4.4, ok.ease_out_cubic(clamp(t * 1.15)))
            td_y = cy + lerp(-0.2, 2.8, t)
            td_x_off = lerp(15.6, 17.0, t)
            sp = 3.4 * math.sin(clamp((t - 0.35) / 0.65) * math.pi) if i >= 19 else 0.0
            draw_yawn_teardrop(draw, LX - td_x_off, td_y, tr, angle=-0.36, sparkle=sp)
            draw_yawn_teardrop(draw, RX + td_x_off, td_y, tr, angle=0.36, sparkle=sp)

        elif 23 <= i <= 26:
            # 23..26: Stretch lift, squash rebound, and springy pop launch
            if i == 23:
                cy, w, sep = 33.6, 29.0, 1.6
                draw_3d_crescent_eye(draw, LX - sep, cy, w, -6.9, thickness=4.0, shade=255)
                draw_3d_crescent_eye(draw, RX + sep, cy, w, -6.9, thickness=4.0, shade=255)
                draw_3d_crescent_eye(draw, LX - sep, cy + 5.7, w * 0.58, -2.0, thickness=1.35, shade=255)
                draw_3d_crescent_eye(draw, RX + sep, cy + 5.7, w * 0.58, -2.0, thickness=1.35, shade=255)
                draw_yawn_teardrop(draw, LX - 18.6, cy + 2.4, 4.5, angle=-0.42, sparkle=3.8)
                draw_yawn_teardrop(draw, RX + 18.6, cy + 2.4, 4.5, angle=0.42, sparkle=3.8)
            elif i == 24:
                cy, w, sep = 36.2, 27.0, 0.8
                draw_3d_crescent_eye(draw, LX - sep, cy, w, -4.6, thickness=3.6, shade=255)
                draw_3d_crescent_eye(draw, RX + sep, cy, w, -4.6, thickness=3.6, shade=255)
                draw_yawn_teardrop(draw, LX - 18.2, cy + 3.6, 3.9, angle=-0.35)
                draw_yawn_teardrop(draw, RX + 18.2, cy + 3.6, 3.9, angle=0.35)
            else:
                # 25..26: Fast springy launch open
                u = (i - 25) / 1.0
                draw_dual_eyes(
                    draw, lerp(27.8, 28.4, u), lerp(11.0, 21.0, u), r=lerp(5.0, 8.2, u),
                    dy=lerp(2.6, 0.8, u), sep_offset=lerp(0.6, 0.2, u),
                    pupil=(0.0, 0.2, lerp(3.4, 4.8, u)), highlight=(i == 26),
                )
                draw_yawn_teardrop(draw, LX - 18.6, lerp(40.8, 42.4, u), lerp(3.4, 2.8, u), angle=-0.32)
                draw_yawn_teardrop(draw, RX + 18.6, lerp(40.8, 42.4, u), lerp(3.4, 2.8, u), angle=0.32)

        elif 27 <= i <= 33:
            # 27..33: Wide refreshed pop open!
            t = (i - 27) / 6.0
            eb = ok.ease_out_back(clamp(t * 1.15))
            w = lerp(28.5, 31.2, clamp(eb))
            h = lerp(26.0, 38.5, clamp(eb))
            dy = lerp(0.5, -1.5, ok.ease_out_cubic(t))
            draw_dual_eyes(
                draw, w, h, r=10.4, dy=dy,
                pupil=(0.0, -0.4, 5.4), highlight=True,
                extra_spec=(2.3, -4.8, 1.1),
            )
            # Crisp refreshed sparkles twinkling at outer upper corners
            if 28 <= i <= 32:
                sp_s = 4.8 * math.sin(((i - 27.5) / 5.0) * math.pi)
                if sp_s > 1.3:
                    ok.draw_sparkle(draw, 17.5, 13.0, sp_s, shade=255)
                    ok.draw_sparkle(draw, 110.5, 14.5, sp_s * 0.85, shade=255)
            # Teardrops shrink cleanly away
            if i <= 29:
                ft = (i - 27) / 2.0
                tr = lerp(2.5, 1.1, ft)
                if tr >= 1.0:
                    draw_yawn_teardrop(draw, LX - 19.2 - ft * 2.0, 43.0 + ft * 4.5, tr, angle=-0.30)
                    draw_yawn_teardrop(draw, RX + 19.2 + ft * 2.0, 43.0 + ft * 4.5, tr, angle=0.30)

        else:
            # 34..39: Smooth calm exhale settle back to resting eyes
            t = (i - 34) / 5.0
            e = ok.ease_in_out(t)
            w = lerp(30.8, 28.0, e)
            h = lerp(37.2, 32.0, e)
            dy = lerp(-1.1, 0.0, e)
            r = lerp(10.2, 9.0, e)
            extra = (lerp(2.2, 1.8, e), lerp(-4.6, -4.0, e), lerp(1.0, 0.0, e)) if e < 0.78 else None
            draw_dual_eyes(draw, w, h, r=r, dy=dy, pupil=(0.0, 0.0, 5.2), highlight=True, extra_spec=extra)

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 5. anim_sleepy (36 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_sleepy() -> List[bytes]:
    n = 40
    frames = []
    for i in range(n):
        img, draw = ok.new_canvas()

        if i <= 15:
            # Smooth asymmetric drooping eyelids (left lags right)
            t = i / 15.0
            t_r = ok.ease_in_out(clamp(t * 1.18))
            t_l = ok.ease_in_out(clamp((t - 0.16) * 1.18))

            h_r = lerp(32.0, 12.0, t_r)
            h_l = lerp(32.0, 14.5, t_l)
            dy_r = lerp(0.0, 4.5, t_r)
            dy_l = lerp(0.0, 3.6, t_l)
            cut_r = lerp(0.02, 0.42, t_r)
            cut_l = lerp(0.02, 0.34, t_l)

            ok.draw_rounded_eye(
                draw, LX, CY + dy_l, 28.0, h_l, r=8.0,
                top_cut=cut_l, slope_top=0.06 * t_l,
                pupil=(0.0, 1.8 * t_l, max(2.8, 5.0 - 1.5 * t_l)), highlight=(h_l > 16),
            )
            ok.draw_rounded_eye(
                draw, RX, CY + dy_r, 28.0, h_r, r=8.0,
                top_cut=cut_r, slope_top=-0.06 * t_r,
                pupil=(0.0, 2.0 * t_r, max(2.6, 5.0 - 1.8 * t_r)), highlight=(h_r > 15),
            )

        elif 16 <= i <= 22:
            # Smooth ease-out-back "catch myself" rise (no harsh 1-frame teleport!)
            if i <= 18:
                u = (i - 15) / 3.0
                e = ok.ease_out_cubic(u)
                w = lerp(28.0, 31.4, e)
                h = lerp(13.5, 37.5, e)
                dy = lerp(4.0, -2.5, e)
                cut = lerp(0.36, 0.0, e)
                draw_dual_eyes(
                    draw, w, h, r=lerp(8.0, 10.2, e), dy=dy, top_cut=cut,
                    pupil=(0.0, lerp(1.8, -0.4, e), lerp(3.4, 5.4, e)), highlight=(h > 18.0),
                    extra_spec=(2.1, -4.6, 1.0) if h > 28.0 else None,
                )
            else:
                t = (i - 18) / 4.0
                e = ok.ease_in_out(t)
                w = lerp(31.4, 28.8, e)
                h = lerp(37.5, 33.8, e)
                dy = lerp(-2.5, -0.5, e)
                draw_dual_eyes(
                    draw, w, h, r=lerp(10.2, 8.8, e), dy=dy,
                    pupil=(0.0, -0.3, 5.2), highlight=True,
                    extra_spec=(2.1, -4.6, 0.95) if e < 0.7 else None,
                )
            # Subtle clean alert jolt ticks raised well clear of the eye tops
            if i in (17, 18):
                tick_len = 3.2 if i == 17 else 2.2
                lw = max(2, int(round(1.3 * S)))
                draw.line([(LX * S, (6.5 - tick_len) * S), (LX * S, 6.5 * S)], fill=255, width=lw)
                draw.line([(RX * S, (6.5 - tick_len) * S), (RX * S, 6.5 * S)], fill=255, width=lw)

        else:
            # 23..39: Heavy slow droop back down (left lags right) + single crisp drifting 'z'
            t = (i - 23) / 16.0
            t_r = ok.ease_in_out(clamp(t * 1.15))
            t_l = ok.ease_in_out(clamp((t - 0.14) * 1.15))

            h_r = lerp(34.0, 8.2, t_r)
            h_l = lerp(34.0, 10.2, t_l)
            dy_r = lerp(-0.5, 5.2, t_r)
            dy_l = lerp(-0.5, 4.4, t_l)
            cut_r = lerp(0.0, 0.44, t_r)
            cut_l = lerp(0.0, 0.36, t_l)

            ok.draw_rounded_eye(
                draw, LX, CY + dy_l, 28.5, h_l, r=6.5,
                top_cut=cut_l, slope_top=0.05 * t_l,
                pupil=(0.0, 2.0 * t_l, 2.8) if h_l > 12 else None, highlight=(h_l > 18),
            )
            ok.draw_rounded_eye(
                draw, RX, CY + dy_r, 28.5, h_r, r=6.5,
                top_cut=cut_r, slope_top=-0.05 * t_r,
                pupil=(0.0, 2.0 * t_r, 2.6) if h_r > 12 else None, highlight=(h_r > 18),
            )

            # Single crisp solid drifting Z (scales in cleanly instead of fading to dither)
            if i >= 26:
                zt = (i - 26) / 13.0
                zx = 104.0 + zt * 12.0 + math.sin(zt * math.pi * 2.0) * 2.2
                zy = 28.0 - zt * 16.5
                z_size = lerp(3.4, 7.6, ok.ease_out_cubic(zt))
                draw_crisp_z(draw, zx, zy, z_size, shade=255)

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 6. anim_charging (36 frames, 24 fps, loop=True)
# ---------------------------------------------------------------------------
def gen_anim_charging() -> List[bytes]:
    n = 48
    frames = []
    for i in range(n):
        img, draw = ok.new_canvas()
        phase = 2.0 * math.pi * i / n
        breath = math.sin(phase)

        # Cozy smiling crescent eyes lifted neatly above the battery
        eye_cy = 18.0 + breath * 1.1
        draw_3d_crescent_eye(draw, LX, eye_cy, 25.5 + breath * 1.0, -4.8, thickness=3.3, shade=255)
        draw_3d_crescent_eye(draw, RX, eye_cy, 25.5 + breath * 1.0, -4.8, thickness=3.3, shade=255)

        # Crisp 3D battery capsule at bottom-center
        bx0, by0, bx1, by1 = 36.0, 36.0, 90.0, 56.0
        bcy = (by0 + by1) / 2.0
        # Outer sharp bezel (thick solid white outline)
        draw.rounded_rectangle(
            [bx0 * S, by0 * S, bx1 * S, by1 * S],
            radius=4.0 * S, outline=255, width=max(3, int(round(1.9 * S))), fill=0,
        )
        # Terminal nub on right
        draw.rounded_rectangle(
            [(bx1 + 1.0) * S, (bcy - 4.4) * S, (bx1 + 5.2) * S, (bcy + 4.4) * S],
            radius=1.5 * S, fill=255,
        )

        # 4 progressive solid charge bars: smooth fill (0..0.48) -> full hold (0.48..0.60) -> smooth drain (0.60..1.0)
        u_loop = i / n
        if u_loop < 0.48:
            cycle_u = ok.ease_in_out(u_loop / 0.48) * 4.0
        elif u_loop < 0.60:
            cycle_u = 4.0
        else:
            cycle_u = (1.0 - ok.ease_in_out((u_loop - 0.60) / 0.40)) * 4.0
        bar_w = 10.0
        gap = 2.2
        start_x = bx0 + 3.7
        bar_y0 = by0 + 3.8
        bar_y1 = by1 - 3.8
        bar_h = bar_y1 - bar_y0
        for b in range(4):
            bar_x0 = start_x + b * (bar_w + gap)
            bar_x1 = bar_x0 + bar_w
            if b < int(cycle_u):
                draw.rounded_rectangle(
                    [bar_x0 * S, bar_y0 * S, bar_x1 * S, bar_y1 * S],
                    radius=1.2 * S, fill=255,
                )
            elif b == int(cycle_u) and b < 4:
                frac = clamp(cycle_u - int(cycle_u))
                fill_w = bar_w * frac
                if fill_w >= 1.6:
                    draw.rounded_rectangle(
                        [bar_x0 * S, bar_y0 * S, (bar_x0 + fill_w) * S, bar_y1 * S],
                        radius=min(1.2, fill_w * 0.4) * S, fill=255,
                    )

        # Crisp pulsing lightning bolt centered over capsule (solid black cutout halo + bright bolt)
        bolt_scale = 1.0 + 0.12 * math.sin(phase * 2.0)
        ok.draw_bolt(draw, 63.0, bcy, 16.5 * bolt_scale, shade=0)
        ok.draw_bolt(draw, 63.0, bcy, 12.6 * bolt_scale, shade=255)

        # Crisp small energy beads flowing inward symmetrically from edges into battery
        for k in range(3):
            u = ((i / n) + k / 3.0) % 1.0
            dist = lerp(25.0, 2.5, u)
            py_off = math.sin(u * math.pi * 2.0 + k * 2.0) * 4.5
            pr = lerp(0.0, 2.0, math.sin(u * math.pi))
            if pr >= 0.85:
                # Left stream
                lx_p = (bx0 - dist) * S
                ly_p = (bcy + py_off) * S
                draw.ellipse([lx_p - pr * S, ly_p - pr * S, lx_p + pr * S, ly_p + pr * S], fill=255)
                # Right stream
                rx_p = (bx1 + 5.6 + dist) * S
                ry_p = (bcy - py_off) * S
                draw.ellipse([rx_p - pr * S, ry_p - pr * S, rx_p + pr * S, ry_p + pr * S], fill=255)

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 7. anim_idle_breathing (36 frames, 24 fps, loop=True)
# ---------------------------------------------------------------------------
def gen_anim_idle_breathing() -> List[bytes]:
    n = 48
    frames = []
    for i in range(n):
        img, draw = ok.new_canvas()
        phase = 2.0 * math.pi * i / n
        b = math.sin(phase)

        # Smooth volume-preserving chest-breath expansion/contraction
        scale_x = 1.0 + 0.055 * b
        scale_y = 1.0 / scale_x
        w = 29.0 * scale_x
        h = 33.0 * scale_y
        dy = -b * 1.5

        # Clean minimal calm breathing eyes (no distracting corner brackets)

        # Subtle drifting specular highlights inside eyes
        spec_dx = math.sin(phase) * 1.3
        spec_dy = math.cos(phase) * 0.9
        draw_dual_eyes(
            draw, w, h, r=9.5, dy=dy,
            pupil=(spec_dx * 0.4, spec_dy * 0.4, 5.2),
            highlight=True,
            extra_spec=(2.3 + spec_dx, -4.4 + spec_dy, 0.95),
        )

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 8. anim_smooth_idle (36 frames, 24 fps, loop=True)
# ---------------------------------------------------------------------------
def gen_anim_smooth_idle() -> List[bytes]:
    n = 36
    frames = []
    for i in range(n):
        img, draw = ok.new_canvas()
        phase = 2.0 * math.pi * i / n
        b = math.sin(phase)

        # Gentle breathing
        sy = 1.0 + 0.036 * b
        sx = 1.0 / sy
        w = 28.5 * sx
        h = 32.5 * sy
        dy = -b * 1.1

        # Smooth closed-loop micro-gaze wander
        gx = 2.8 * math.sin(phase)
        gy = 1.4 * math.sin(2.0 * phase)
        eye_dx = gx * 0.45
        eye_dy = dy + gy * 0.35

        # Crisp smooth blink near end of loop (frames 26..31)
        top_cut = 0.0
        bot_cut = 0.0
        r = 9.2
        if i == 26:
            h *= 0.72
            w *= 1.02
            eye_dy += 1.4
            top_cut = 0.10
            r = 7.8
        elif i == 27:
            h *= 0.36
            w *= 1.06
            eye_dy += 3.0
            top_cut = 0.16
            r = 4.6
        elif i == 28:
            h = 3.4
            w = 32.4
            eye_dy += 4.2
            r = 1.7
        elif i == 29:
            h *= 0.56
            w *= 1.04
            eye_dy += 2.0
            r = 6.5
        elif i == 30:
            h *= 0.88
            w *= 1.01
            eye_dy += 0.6
            r = 8.4
        elif i == 31:
            h *= 1.06
            w *= 0.98
            eye_dy -= 0.7

        pupil = (gx, gy, 5.2) if h > 14.0 else None
        draw_dual_eyes(
            draw, w, h, r=r, dx=eye_dx, dy=eye_dy,
            top_cut=top_cut, bot_cut=bot_cut,
            pupil=pupil, highlight=(h > 17.0),
            extra_spec=(gx + 1.9, gy - 4.0, 0.9) if h > 20.0 else None,
        )

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 9. anim_natural_blink (16 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_natural_blink() -> List[bytes]:
    # Silky-smooth 24 FPS asymmetric squash-and-stretch natural blink
    # (w, h, r, dy, top_cut, bot_cut)
    poses = [
        (29.0, 33.0, 9.5,  0.0, 0.00, 0.00),  # 0: open resting
        (29.2, 31.0, 9.2,  0.5, 0.05, 0.01),  # 1: anticipation
        (29.8, 25.0, 8.2,  1.5, 0.14, 0.03),  # 2: upper lid starts dropping
        (30.8, 17.0, 6.4,  2.8, 0.24, 0.06),  # 3: fast mid-close
        (32.2,  9.5, 4.2,  4.0, 0.18, 0.08),  # 4: nearly closed squash
        (33.4,  4.2, 2.0,  4.6, 0.06, 0.02),  # 5: squeeze
        (33.8,  2.8, 1.4,  4.9, 0.00, 0.00),  # 6: full closed blink line
        (33.2,  4.8, 2.3,  4.5, 0.04, 0.02),  # 7: release start
        (31.8, 11.2, 4.8,  3.4, 0.12, 0.04),  # 8: rebound open
        (30.2, 19.5, 7.2,  2.0, 0.06, 0.02),  # 9: rapid reopen
        (29.2, 28.0, 8.8,  0.6, 0.02, 0.00),  # 10: almost open
        (28.0, 35.8, 10.2, -1.1, 0.00, 0.00), # 11: crisp stretch rebound
        (28.4, 34.6, 9.9, -0.6, 0.00, 0.00),  # 12: micro overshoot
        (28.8, 33.6, 9.6, -0.2, 0.00, 0.00),  # 13: settling
        (29.0, 33.1, 9.5,  0.0, 0.00, 0.00),  # 14: settled
        (29.0, 33.0, 9.5,  0.0, 0.00, 0.00),  # 15: rest
    ]
    frames = []
    for w, h, r, dy, tc, bc in poses:
        img, draw = ok.new_canvas()
        pupil = (0.0, dy * 0.12, 5.2) if h > 14.0 else None
        draw_dual_eyes(
            draw, w, h, r=r, dy=dy,
            top_cut=tc, bot_cut=bc,
            pupil=pupil, highlight=(h > 17.5),
            extra_spec=(2.0, -4.1, 0.9) if h > 22.0 else None,
        )
        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 10. anim_micro_saccade (16 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_anim_micro_saccade() -> List[bytes]:
    # Silky-smooth 24 FPS pupil + specular highlight dart, brief fixation, crisp return
    # (eye_dx, eye_dy, pupil_x, pupil_y, spec_lag_x, spec_lag_y)
    poses = [
        (0.0,  0.0,  0.0,  0.0,  0.0,  0.0),  # 0: center
        (0.4, -0.1,  1.6, -0.5, -0.5,  0.2),  # 1: launch
        (1.0, -0.3,  4.0, -1.3, -0.8,  0.3),  # 2: fast dart
        (1.4, -0.5,  5.5, -1.8, -0.4,  0.2),  # 3: peak overshoot
        (1.1, -0.4,  4.5, -1.4,  0.2, -0.1),  # 4: settle
        (0.9, -0.3,  4.1, -1.2,  0.0,  0.0),  # 5: hold
        (0.9, -0.3,  4.1, -1.2,  0.0,  0.0),  # 6: hold
        (0.9, -0.3,  4.1, -1.2,  0.0,  0.0),  # 7: hold
        (0.9, -0.3,  4.1, -1.2,  0.0,  0.0),  # 8: hold
        (0.6, -0.2,  2.8, -0.8,  0.4, -0.1),  # 9: return launch
        (0.2, -0.1,  1.0, -0.3,  0.6, -0.2),  # 10: rapid return
        (-0.3, 0.1, -0.9,  0.3,  0.3,  0.0),  # 11: tiny counter-overshoot
        (-0.1, 0.0, -0.4,  0.1,  0.1,  0.0),  # 12: rebound
        (0.0,  0.0,  0.0,  0.0,  0.0,  0.0),  # 13: settled
        (0.0,  0.0,  0.0,  0.0,  0.0,  0.0),  # 14: rest
        (0.0,  0.0,  0.0,  0.0,  0.0,  0.0),  # 15: rest
    ]
    frames = []
    for edx, edy, px, py, slx, sly in poses:
        img, draw = ok.new_canvas()
        draw_dual_eyes(
            draw, 28.5, 32.5, r=9.2,
            dx=edx, dy=edy,
            pupil=(px, py, 5.2),
            highlight=True,
            extra_spec=(px + 2.0 + slx, py - 4.2 + sly, 0.95),
        )
        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


ANIMS = [
    ("anim_startup",        gen_anim_startup,        24, False),
    ("anim_sleep",          gen_anim_sleep,          24, True),
    ("anim_wake_up",        gen_anim_wake_up,        24, False),
    ("anim_yawn",           gen_anim_yawn,           24, False),
    ("anim_sleepy",         gen_anim_sleepy,         24, False),
    ("anim_charging",       gen_anim_charging,       24, True),
    ("anim_idle_breathing", gen_anim_idle_breathing, 24, True),
    ("anim_smooth_idle",    gen_anim_smooth_idle,    24, True),
    ("anim_natural_blink",  gen_anim_natural_blink,  24, False),
    ("anim_micro_saccade",  gen_anim_micro_saccade,  24, False),
]


def main():
    os.makedirs(FRAMES_DIR, exist_ok=True)
    os.makedirs(PREVIEWS_DIR, exist_ok=True)

    print(f"{'Animation':<22} {'Frames':>6} {'FPS':>4} {'Loop':>5} {'Raw (B)':>9} {'RLE (B)':>9} {'Ratio':>7}")
    print("-" * 68)
    total_raw_all = 0
    total_rle_all = 0
    total_frames_all = 0

    for name, fn, fps, loop in ANIMS:
        raw_frames = fn()
        h_path = os.path.join(FRAMES_DIR, f"{name}.h")
        gif_path = os.path.join(PREVIEWS_DIR, f"{name}.gif")

        total_raw, total_rle = ok.emit_anim_header(
            h_path, name, raw_frames, fps=fps, loop=loop
        )
        ok.save_preview_gif(raw_frames, gif_path, fps=fps, scale=2)

        total_raw_all += total_raw
        total_rle_all += total_rle
        total_frames_all += len(raw_frames)
        ratio = 100.0 * total_rle / max(1, total_raw)
        print(f"{name:<22} {len(raw_frames):>6} {fps:>4} {str(loop):>5} {total_raw:>9} {total_rle:>9} {ratio:>6.1f}%")

    print("-" * 68)
    ratio_all = 100.0 * total_rle_all / max(1, total_raw_all)
    print(f"{'TOTAL':<22} {total_frames_all:>6} {'':>4} {'':>5} {total_raw_all:>9} {total_rle_all:>9} {ratio_all:>6.1f}%")


if __name__ == "__main__":
    main()

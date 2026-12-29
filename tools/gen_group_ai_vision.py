#!/usr/bin/env python3
"""
gen_group_ai_vision.py - Agent 3 (AI Assistant & Vision 24 FPS Crisp Bitmap Generator)

Generates 9 distinct 128x64 1-bit PROGMEM C headers under
  /tmp/esp32_eyes/esp32-eyes/src/animations/frames/
and animated preview GIFs under
  /tmp/esp32_eyes/esp32-eyes/previews/

All 9 animations run at 24 FPS with crisp high-contrast 1-bit rendering
(use_dither=False) so every eye, sound-wave bar, orbiting dot, thought bubble,
laser scan bar, corner bracket, radar arc, crosshair, '!', '?', and sparkle is
razor-sharp and unmistakably clear on a 128x64 OLED.

Uses oled_kit.py without modifying it.
"""

import math
import os
import sys
from typing import List, Tuple

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from PIL import Image, ImageDraw

import oled_kit as ok

REPO_ROOT = os.path.dirname(SCRIPT_DIR)
FRAMES_DIR = os.path.join(REPO_ROOT, "src", "animations", "frames")
PREVIEWS_DIR = os.path.join(REPO_ROOT, "previews")

S = ok.SCALE
THRESHOLD = 115


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _draw_circle_outline(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, width: float = 1.3, shade: int = 255):
    if r <= 0.4 or width <= 0.2:
        return
    lw = max(1, int(round(width * S)))
    draw.ellipse(
        [(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S],
        outline=shade,
        width=lw,
    )


def _draw_filled_circle(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, shade: int = 255):
    if r <= 0.25:
        return
    draw.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=shade)


def _draw_arc_deg(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    start_deg: float,
    end_deg: float,
    width: float = 1.5,
    shade: int = 255,
):
    if rx <= 0.5 or ry <= 0.5 or width <= 0.2:
        return
    lw = max(1, int(round(width * S)))
    draw.arc(
        [(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S],
        start=start_deg,
        end=end_deg,
        fill=shade,
        width=lw,
    )


def _draw_tilted_question(img: Image.Image, cx: float, cy: float, h: float, angle_deg: float, shade: int = 255):
    """Draw a rotated crisp question mark composited onto the supersampled grayscale canvas."""
    if h < 4.0:
        return
    pad = int(math.ceil(h * 1.4 * S))
    dim = max(16, pad * 2)
    tmp = Image.new("L", (dim, dim), 0)
    td = ImageDraw.Draw(tmp)
    ok.draw_question(td, (dim / 2.0) / S, (dim / 2.0) / S, h, shade=shade)
    rot = tmp.rotate(angle_deg, resample=Image.Resampling.BILINEAR, expand=False)
    px = int(round(cx * S - dim / 2.0))
    py = int(round(cy * S - dim / 2.0))
    img.paste(rot, (px, py), rot)


def _draw_thought_cloud(draw: ImageDraw.ImageDraw, cx: float, cy: float, rx: float, ry: float, shade: int = 255):
    """Draw a chunky, crisp, unmistakably readable puffy thought cloud."""
    puffs = [
        (-rx * 0.52, ry * 0.08, ry * 0.56),
        (rx * 0.52, ry * 0.10, ry * 0.54),
        (-rx * 0.22, -ry * 0.28, ry * 0.58),
        (rx * 0.24, -ry * 0.26, ry * 0.60),
        (0.0, ry * 0.14, ry * 0.60),
    ]
    for dx, dy, pr in puffs:
        _draw_filled_circle(draw, cx + dx, cy + dy, pr, shade=shade)
    draw.rounded_rectangle(
        [(cx - rx * 0.72) * S, (cy - ry * 0.20) * S, (cx + rx * 0.72) * S, (cy + ry * 0.62) * S],
        radius=ry * 0.35 * S,
        fill=shade,
    )


def _draw_crosshair(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, shade: int = 255, tick: float = 3.6):
    """Sharp high-contrast targeting reticle with circular ring and 4 outer ticks."""
    _draw_circle_outline(draw, cx, cy, r, width=1.35, shade=shade)
    lw = max(2, int(round(1.35 * S)))
    draw.line([(cx) * S, (cy - r - tick) * S, (cx) * S, (cy - r * 0.52) * S], fill=shade, width=lw)
    draw.line([(cx) * S, (cy + r * 0.52) * S, (cx) * S, (cy + r + tick) * S], fill=shade, width=lw)
    draw.line([(cx - r - tick) * S, (cy) * S, (cx - r * 0.52) * S, (cy) * S], fill=shade, width=lw)
    draw.line([(cx + r * 0.52) * S, (cy) * S, (cx + r + tick) * S, (cy) * S], fill=shade, width=lw)
    _draw_filled_circle(draw, cx, cy, 1.4, shade=shade)


def _draw_corner_brackets(draw: ImageDraw.ImageDraw, pad: float, arm: float, width: float = 1.9, shade: int = 255):
    """Draw razor-sharp [ ] corner targeting brackets framed around the 128x64 viewport."""
    x0, y0 = pad, pad
    x1, y1 = ok.WIDTH - 1 - pad, ok.HEIGHT - 1 - pad
    lw = max(2, int(round(width * S)))
    # Top-left
    draw.line([(x0 * S, (y0 + arm) * S), (x0 * S, y0 * S), ((x0 + arm) * S, y0 * S)], fill=shade, width=lw)
    # Top-right
    draw.line([((x1 - arm) * S, y0 * S), (x1 * S, y0 * S), (x1 * S, (y0 + arm) * S)], fill=shade, width=lw)
    # Bottom-left
    draw.line([(x0 * S, (y1 - arm) * S), (x0 * S, y1 * S), ((x0 + arm) * S, y1 * S)], fill=shade, width=lw)
    # Bottom-right
    draw.line([((x1 - arm) * S, y1 * S), (x1 * S, y1 * S), (x1 * S, (y1 - arm) * S)], fill=shade, width=lw)


# ---------------------------------------------------------------------------
# 1. anim_listening (32 frames, 24 fps, loop=True)
# ---------------------------------------------------------------------------
def gen_listening(n: int = 48) -> List[bytes]:
    frames = []
    for i in range(n):
        phase = 2.0 * math.pi * i / n
        img, draw = ok.new_canvas()

        # Subtle attentive breathing bounce
        bob = math.sin(phase) * 1.4
        ew = 27.0 + math.sin(phase) * 1.2
        eh = 30.0 + math.sin(phase + 0.4) * 1.8
        pr = 5.4 + math.sin(phase * 2.0) * 0.45

        # Crisp expanding sound-wave arcs on both sides (solid white, tapering cleanly)
        for k in range(2):
            prog = (i / n + k * 0.5) % 1.0
            rx = 16.5 + prog * 11.5
            ry = 17.5 + prog * 12.5
            if prog < 0.82:
                w = 1.65 - prog * 0.65
                _draw_arc_deg(draw, 37.0, 32.0 + bob, rx, ry, 136, 224, width=w, shade=255)
                _draw_arc_deg(draw, 91.0, 32.0 + bob, rx, ry, -44, 44, width=w, shade=255)

        # Crisp solid audio equalizer bars bouncing smoothly on both sides
        bar_xs_left = [3.5, 8.2, 12.9]
        bar_xs_right = [124.5, 119.8, 115.1]
        for b_idx in range(3):
            amp_l = 0.20 + 0.80 * abs(math.sin(phase * 2.0 + b_idx * 0.90))
            amp_r = 0.20 + 0.80 * abs(math.sin(phase * 2.0 + b_idx * 0.90 + 0.55))
            hl = 5.0 + amp_l * 21.0
            hr = 5.0 + amp_r * 21.0
            bx_l = bar_xs_left[b_idx]
            bx_r = bar_xs_right[b_idx]
            draw.rounded_rectangle(
                [(bx_l - 1.45) * S, (32.0 - hl) * S, (bx_l + 1.45) * S, (32.0 + hl) * S],
                radius=1.45 * S,
                fill=255,
            )
            draw.rounded_rectangle(
                [(bx_r - 1.45) * S, (32.0 - hr) * S, (bx_r + 1.45) * S, (32.0 + hr) * S],
                radius=1.45 * S,
                fill=255,
            )

        # Bright wide attentive eyes
        ok.draw_rounded_eye(draw, 43.0, 32.0 + bob, ew, eh, r=8.5, shade=255, pupil=(0.0, -0.8, pr), highlight=True)
        ok.draw_rounded_eye(draw, 85.0, 32.0 + bob, ew, eh, r=8.5, shade=255, pupil=(0.0, -0.8, pr), highlight=True)

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 2. anim_processing (32 frames, 24 fps, loop=True)
# ---------------------------------------------------------------------------
def gen_processing(n: int = 40) -> List[bytes]:
    frames = []
    num_dots = 7
    orbit_cx = 92.0
    orbit_cy = 14.0
    orbit_rx = 22.0
    orbit_ry = 6.5
    tilt = -0.22  # radians
    ct, st = math.cos(tilt), math.sin(tilt)

    for i in range(n):
        phase = 2.0 * math.pi * i / n
        img, draw = ok.new_canvas()

        # Crisp thin dashed elliptical orbit track (solid white ticks, no muddy gray dither)
        for s_idx in range(0, 36, 2):
            a0 = 2.0 * math.pi * s_idx / 36
            a1 = 2.0 * math.pi * (s_idx + 0.9) / 36
            lx0, ly0 = math.cos(a0) * orbit_rx, math.sin(a0) * orbit_ry
            lx1, ly1 = math.cos(a1) * orbit_rx, math.sin(a1) * orbit_ry
            px0, py0 = orbit_cx + lx0 * ct - ly0 * st, orbit_cy + lx0 * st + ly0 * ct
            px1, py1 = orbit_cx + lx1 * ct - ly1 * st, orbit_cy + lx1 * st + ly1 * ct
            draw.line([(px0 * S, py0 * S), (px1 * S, py1 * S)], fill=255, width=max(1, int(round(0.8 * S))))

        # Compute 3D orbiting dots split into back (z < 0) and front (z >= 0)
        back_dots = []
        front_dots = []
        for d in range(num_dots):
            ang = phase + 2.0 * math.pi * d / num_dots
            lx = math.cos(ang) * orbit_rx
            ly = math.sin(ang) * orbit_ry
            z = math.sin(ang)  # -1 (back) .. +1 (front)
            px = orbit_cx + lx * ct - ly * st
            py = orbit_cy + lx * st + ly * ct
            # Express depth cleanly by size on 1-bit OLED
            r = _lerp(1.4, 3.8, (z + 1.0) * 0.5)
            entry = (z, px, py, r)
            if z < 0:
                back_dots.append(entry)
            else:
                front_dots.append(entry)

        back_dots.sort(key=lambda e: e[0])
        front_dots.sort(key=lambda e: e[0])

        # Draw back dots first (behind eye/brow & hub)
        for _, px, py, r in back_dots:
            _draw_filled_circle(draw, px, py, r + 0.7, shade=0)
            _draw_filled_circle(draw, px, py, r, shade=255)

        # Focused eyes looking slightly up-right
        gaze_x = 4.2 + math.sin(phase) * 0.9
        gaze_y = -2.8 + math.cos(phase) * 0.6
        eye_bob = math.sin(phase) * 0.8
        ok.draw_rounded_eye(
            draw, 41.0, 36.0 + eye_bob, 26.0, 24.0, r=7.0,
            shade=255, top_cut=0.08, slope_top=0.05,
            pupil=(gaze_x, gaze_y, 4.6), highlight=True
        )
        ok.draw_rounded_eye(
            draw, 85.0, 36.0 + eye_bob, 26.0, 24.0, r=7.0,
            shade=255, top_cut=0.08, slope_top=-0.05,
            pupil=(gaze_x, gaze_y, 4.6), highlight=True
        )

        # Crisp pulsing core hub dot in center of 3D orbit ring
        core_r = 2.1 + math.sin(phase * 2.0) * 0.5
        _draw_filled_circle(draw, orbit_cx, orbit_cy, core_r + 1.0, shade=0)
        _draw_filled_circle(draw, orbit_cx, orbit_cy, core_r, shade=255)

        # Draw front orbiting dots on top with clean black halo for true 3D occlusion
        for _, px, py, r in front_dots:
            _draw_filled_circle(draw, px, py, r + 1.1, shade=0)
            _draw_filled_circle(draw, px, py, r, shade=255)

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 3. anim_thinking (32 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_thinking(n: int = 32) -> List[bytes]:
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, draw = ok.new_canvas()

        # Gaze eases smoothly up-right and holds thoughtfully
        g_in = ok.ease_in_out(_clamp(t / 0.28))
        g_out = ok.ease_in_out(_clamp((t - 0.86) / 0.14))
        gaze = g_in * (1.0 - g_out)

        gx = gaze * 5.2
        gy = gaze * -4.2

        # Thoughtful asymmetric brow squint
        ok.draw_rounded_eye(
            draw, 39.0, 37.0 - gaze * 1.5, 25.0, 24.0 - gaze * 2.0, r=7.5,
            shade=255, top_cut=0.08 * gaze, slope_top=-0.08 * gaze,
            pupil=(gx, gy, 4.8), highlight=True
        )
        ok.draw_rounded_eye(
            draw, 81.0, 35.0 - gaze * 2.5, 26.0, 27.0, r=8.0,
            shade=255, slope_top=0.06 * gaze,
            pupil=(gx, gy, 4.8), highlight=True
        )

        # Crisp 3-dot rising thought bubble chain
        dots = [
            (0.12, 76.0, 27.0, 1.9),
            (0.22, 83.0, 22.0, 2.6),
            (0.32, 91.0, 18.0, 3.4),
        ]
        for start_t, dx, dy, dr in dots:
            pop = ok.ease_out_back(_clamp((t - start_t) / 0.12))
            fade = 1.0 - _clamp((t - 0.88) / 0.12)
            sc = max(0.0, pop * fade)
            if sc > 0.15:
                bob = math.sin(t * 14.0 + dx * 0.2) * 0.9
                _draw_filled_circle(draw, dx, dy + bob, dr * sc, shade=255)

        # Gently bobbing bold '?' thought cloud on top-right
        cloud_pop = ok.ease_out_back(_clamp((t - 0.38) / 0.18))
        cloud_fade = 1.0 - _clamp((t - 0.88) / 0.12)
        csc = max(0.0, cloud_pop * cloud_fade)
        if csc > 0.12:
            cbob = math.sin((t - 0.38) * 10.0) * 1.6
            ccx, ccy = 109.0, 15.0 + cbob
            _draw_thought_cloud(draw, ccx, ccy, 15.8 * csc, 10.2 * csc, shade=255)
            # Bold black '?' cut out inside the bright cloud for razor-sharp readability
            if csc >= 0.45:
                ok.draw_question(draw, ccx, ccy + 0.6 * csc, 12.0 * csc, shade=0)

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 4. anim_scanning (36 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_scanning(n: int = 36) -> List[bytes]:
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, draw = ok.new_canvas()

        # Crisp [ ] corner targeting brackets snapping in smoothly
        snap = ok.ease_out_cubic(_clamp(t / 0.18))
        release = ok.ease_in_out(_clamp((t - 0.86) / 0.14))
        pad = _lerp(1.5, 4.0, snap * (1.0 - release))
        pulse = math.sin(t * math.pi * 6.0) * 0.5
        _draw_corner_brackets(draw, pad + pulse * 0.3, 9.5, width=1.9, shade=255)

        # Sharp laser scan bar sweeping left-to-right across the full 128x64 screen
        sweep_t = _clamp((t - 0.05) / 0.84)
        beam_x = _lerp(4.0, 124.0, ok.ease_in_out(sweep_t))

        # Focused narrowed visor eyes tracking the laser beam
        gaze_x = _clamp((beam_x - 64.0) / 64.0, -1.0, 1.0) * 6.2
        eye_h = 14.0 + (1.0 - abs(gaze_x) / 8.0) * 1.5
        ok.draw_rounded_eye(
            draw, 40.0, 32.0, 30.0, eye_h, r=4.2,
            shade=255, top_cut=0.10, slope_top=0.05,
            pupil=(gaze_x, 0.0, 3.8), highlight=True
        )
        ok.draw_rounded_eye(
            draw, 88.0, 32.0, 30.0, eye_h, r=4.2,
            shade=255, top_cut=0.10, slope_top=-0.05,
            pupil=(gaze_x, 0.0, 3.8), highlight=True
        )

        # Razor-sharp vertical laser bar with black separation edges & crisp echo line
        if 0.02 < t < 0.96:
            # Subtle crisp trailing scanline echo (1px solid, no muddy dither block)
            echo_x = beam_x - 7.5
            if echo_x >= 4.0:
                draw.line([(echo_x * S, 6 * S), (echo_x * S, 58 * S)], fill=255, width=max(1, int(round(0.8 * S))))
            # Clean black edge halo so the main laser slices sharply across bright eyes
            draw.rectangle([(beam_x - 2.3) * S, 2 * S, (beam_x + 2.3) * S, 62 * S], fill=0)
            # Main sharp laser bar
            draw.rectangle([(beam_x - 1.2) * S, 2 * S, (beam_x + 1.2) * S, 62 * S], fill=255)
            # Crisp scan-head caps at top & bottom of the laser bar
            draw.rectangle([(beam_x - 3.6) * S, 2 * S, (beam_x + 3.6) * S, 5.2 * S], fill=255)
            draw.rectangle([(beam_x - 3.6) * S, 58.8 * S, (beam_x + 3.6) * S, 62 * S], fill=255)

        # Crisp center lock-on flash around mid-sweep
        if 0.43 < t < 0.55:
            lock = 1.0 - abs(t - 0.49) / 0.06
            rr = 6.5 + (1.0 - lock) * 11.0
            _draw_circle_outline(draw, 64.0, 32.0, rr, width=2.4, shade=0)
            _draw_circle_outline(draw, 64.0, 32.0, rr, width=1.4, shade=255)

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 5. anim_searching (32 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_searching(n: int = 32) -> List[bytes]:
    # Smooth darting gaze keyframes: (frame_frac, gx, gy)
    keys = [
        (0.00, 0.0, 0.0),
        (0.18, -8.5, -1.0),   # far left
        (0.40, 8.5, -0.5),    # far right
        (0.60, 1.5, -5.5),    # up
        (0.80, -3.5, 5.2),    # down
        (1.00, 0.0, 0.0),     # settle center
    ]

    def sample_gaze(u: float) -> Tuple[float, float]:
        for idx in range(len(keys) - 1):
            t0, x0, y0 = keys[idx]
            t1, x1, y1 = keys[idx + 1]
            if t0 <= u <= t1:
                local = ok.ease_in_out((u - t0) / max(1e-6, t1 - t0))
                return _lerp(x0, x1, local), _lerp(y0, y1, local)
        return 0.0, 0.0

    blips = [
        (0.16, 15.0, 49.0),
        (0.38, 112.0, 14.0),
        (0.58, 102.0, 50.0),
        (0.76, 18.0, 15.0),
    ]

    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, draw = ok.new_canvas()

        # Crisp solid radar arcs pulsing outward in opposite corners (BL & TR)
        for k in range(2):
            rp = (t * 2.2 + k * 0.5) % 1.0
            if rp < 0.85:
                rad = 9.0 + rp * 25.0
                _draw_arc_deg(draw, 2.0, 62.0, rad, rad, -90, 0, width=1.3, shade=255)
                _draw_arc_deg(draw, 126.0, 2.0, rad, rad, 90, 180, width=1.3, shade=255)

        # Crisp target blip dots with expanding ping rings
        for bt, bx, by in blips:
            dt = t - bt
            if 0.0 <= dt < 0.24:
                life = 1.0 - dt / 0.24
                _draw_filled_circle(draw, bx, by, 2.0 * life + 0.7, shade=255)
                if life > 0.2:
                    _draw_circle_outline(draw, bx, by, 2.6 + dt * 26.0, width=1.15, shade=255)

        gx, gy = sample_gaze(t)
        shift_x = gx * 0.65
        shift_y = gy * 0.55
        lw_l = 25.0 + (-gx / 8.5) * 2.0
        lw_r = 25.0 + (gx / 8.5) * 2.0

        ok.draw_rounded_eye(
            draw, 41.0 + shift_x, 32.0 + shift_y, lw_l, 24.0, r=7.2,
            shade=255, pupil=(gx * 0.68, gy * 0.65, 4.7), highlight=True
        )
        ok.draw_rounded_eye(
            draw, 87.0 + shift_x, 32.0 + shift_y, lw_r, 24.0, r=7.2,
            shade=255, pupil=(gx * 0.68, gy * 0.65, 4.7), highlight=True
        )

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 6. anim_eye_tracking (32 frames, 24 fps, loop=True)
# ---------------------------------------------------------------------------
def gen_eye_tracking(n: int = 48) -> List[bytes]:
    frames = []
    for i in range(n):
        phase = 2.0 * math.pi * i / n
        img, draw = ok.new_canvas()

        # Silky-smooth Lissajous figure-8 tracking trajectory
        gx = 7.6 * math.sin(phase)
        gy = 4.6 * math.sin(2.0 * phase)

        shift_x = gx * 0.55
        shift_y = gy * 0.45

        persp = gx / 7.6
        el_w = 26.0 - persp * 1.8
        el_h = 26.0 - persp * 1.5
        er_w = 26.0 + persp * 1.8
        er_h = 26.0 + persp * 1.5

        ok.draw_rounded_eye(
            draw, 41.0 + shift_x, 32.0 + shift_y, el_w, el_h, r=7.8,
            shade=255, pupil=(gx * 0.72, gy * 0.68, 4.6), highlight=True
        )
        ok.draw_rounded_eye(
            draw, 87.0 + shift_x, 32.0 + shift_y, er_w, er_h, r=7.8,
            shade=255, pupil=(gx * 0.72, gy * 0.68, 4.6), highlight=True
        )

        # Crisp floating crosshair reticle with clean dark halo for legibility over eyes
        ret_x = 64.0 + gx * 2.2
        ret_y = 32.0 + gy * 2.0
        _draw_circle_outline(draw, ret_x, ret_y, 6.4, width=2.8, shade=0)
        _draw_crosshair(draw, ret_x, ret_y, 6.4, shade=255, tick=3.4)

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 7. anim_double_take (26 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_double_take(n: int = 26) -> List[bytes]:
    frames = []
    for i in range(n):
        img, draw = ok.new_canvas()

        # Keyframes:
        #  0-4: quick glance right
        #  5-9: look away left
        #  10-13: whip-snap back right with crisp speed lines
        #  14-21: dramatic wide stretched eyes + popping '!' + impact ring
        #  22-25: smooth settle bounce
        if i <= 4:
            u = ok.ease_in_out(i / 4.0)
            gx = _lerp(0.0, 5.6, u)
            gy = 0.0
            ew, eh = 26.0, 26.0
            pr = 4.8
            shift_x = gx * 0.4
            exc_scale = 0.0
            ring_p = -1.0
            blur = 0.0
        elif i <= 9:
            u = ok.ease_in_out((i - 4) / 5.0)
            gx = _lerp(5.6, -6.6, u)
            gy = _lerp(0.0, 2.0, math.sin(u * math.pi))
            ew, eh = 26.0, 24.0
            pr = 4.6
            shift_x = gx * 0.5
            exc_scale = 0.0
            ring_p = -1.0
            blur = 0.0
        elif i <= 13:
            u = (i - 9) / 4.0
            gx = _lerp(-6.6, 6.5, u ** 0.7)
            gy = -1.5 * u
            ew = 26.0 + u * 5.0
            eh = 24.0 - math.sin(u * math.pi) * 6.0 + u * 12.0
            pr = _lerp(4.6, 2.8, u)
            shift_x = gx * 0.65
            exc_scale = 0.0
            ring_p = -1.0
            blur = 1.0 - abs(u - 0.5) * 2.0
        elif i <= 21:
            u = (i - 13) / 8.0
            gx = 5.5
            gy = -1.5
            bounce = math.sin(u * math.pi * 2.5) * (1.0 - u) * 2.2
            ew = 29.0 + bounce * 0.6
            eh = 35.0 + bounce * 1.4
            pr = 2.8
            shift_x = 4.5
            exc_scale = ok.ease_out_back(_clamp((i - 13) / 3.0))
            ring_p = _clamp((i - 13) / 5.5)
            blur = 0.0
        else:
            u = ok.ease_in_out((i - 21) / 4.0)
            gx = _lerp(5.5, 2.0, u)
            gy = _lerp(-1.5, 0.0, u)
            ew = _lerp(29.0, 27.0, u)
            eh = _lerp(35.0, 29.0, u)
            pr = _lerp(2.8, 4.2, u)
            shift_x = _lerp(4.5, 1.5, u)
            exc_scale = _lerp(1.0, 0.85, u)
            ring_p = -1.0
            blur = 0.0

        # Crisp solid whip speed lines on snap-back frames
        if blur > 0.25:
            lw = max(2, int(round(1.5 * S)))
            for sy in [24.0, 32.0, 40.0]:
                draw.line([(10 * S, sy * S), (32 * S, sy * S)], fill=255, width=lw)
                draw.line([(54 * S, sy * S), (72 * S, sy * S)], fill=255, width=lw)

        ok.draw_rounded_eye(
            draw, 39.0 + shift_x, 33.0 + gy * 0.4, ew, eh, r=8.5,
            shade=255, pupil=(gx * 0.65, gy * 0.55, pr), highlight=True
        )
        ok.draw_rounded_eye(
            draw, 83.0 + shift_x, 33.0 + gy * 0.4, ew, eh, r=8.5,
            shade=255, pupil=(gx * 0.65, gy * 0.55, pr), highlight=True
        )

        # Crisp expanding impact ring around the popping '!'
        if 0.0 <= ring_p < 0.88:
            rr = 6.5 + ring_p * 14.0
            _draw_circle_outline(draw, 113.0, 17.5, rr, width=1.45, shade=255)

        # Razor-sharp popping '!' icon
        if exc_scale > 0.15:
            ok.draw_exclamation(draw, 113.0, 17.5 - (exc_scale - 1.0) * 4.0, 21.5 * exc_scale, shade=255)

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 8. anim_curious (28 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_curious(n: int = 28) -> List[bytes]:
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, draw = ok.new_canvas()

        tilt_in = ok.ease_in_out(_clamp(t / 0.25))
        tilt_out = ok.ease_in_out(_clamp((t - 0.84) / 0.16))
        amt = tilt_in * (1.0 - tilt_out)

        # Unmistakable head-tilt illusion:
        # Left eye smaller & lower; Right eye taller & higher
        lx, ly = 38.0, 32.0 + amt * 4.8
        lw, lh = 25.0 - amt * 2.5, 25.0 - amt * 4.2

        rx, ry = 80.0, 32.0 - amt * 4.8
        rw, rh = 25.0 + amt * 3.0, 25.0 + amt * 6.2

        gx = amt * 4.6
        gy = amt * -3.6

        ok.draw_rounded_eye(
            draw, lx, ly, lw, lh, r=7.5, shade=255,
            slope_top=-0.10 * amt,
            pupil=(gx, gy, 4.4), highlight=True
        )
        ok.draw_rounded_eye(
            draw, rx, ry, rw, rh, r=8.2, shade=255,
            slope_top=0.05 * amt,
            pupil=(gx, gy, 5.2), highlight=True
        )

        # Crisp bouncy tilted '?' icon popping beside the right eye
        q_pop = ok.ease_out_back(_clamp((t - 0.16) / 0.24))
        q_fade = 1.0 - _clamp((t - 0.84) / 0.16)
        qsc = max(0.0, q_pop * q_fade)
        if qsc > 0.15:
            qbob = math.sin((t - 0.16) * 14.0) * 1.8
            qang = -16.0 + math.sin((t - 0.16) * 10.0) * 6.0
            _draw_tilted_question(img, 111.0, 21.0 + qbob, 23.5 * qsc, qang, shade=255)

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


# ---------------------------------------------------------------------------
# 9. anim_curious_looking (32 frames, 24 fps, loop=False)
# ---------------------------------------------------------------------------
def gen_curious_looking(n: int = 32) -> List[bytes]:
    # NO '?' symbol — pure inquisitive 3D lean-in/lean-out peek left then right with crisp sparkles
    frames = []
    for i in range(n):
        t = i / (n - 1)
        img, draw = ok.new_canvas()

        if t < 0.42:
            u = ok.ease_in_out(_clamp(t / 0.25))
            peek = -u
            lean = u
        elif t < 0.56:
            u = ok.ease_in_out((t - 0.42) / 0.14)
            peek = _lerp(-1.0, 0.0, u)
            lean = _lerp(1.0, -0.35, u)
        elif t < 0.88:
            u = ok.ease_in_out(_clamp((t - 0.56) / 0.22))
            peek = u
            lean = _lerp(-0.35, 1.0, u)
        else:
            u = ok.ease_in_out((t - 0.88) / 0.12)
            peek = _lerp(1.0, 0.0, u)
            lean = _lerp(1.0, 0.0, u)

        shift_x = peek * 8.2
        scale = 1.0 + lean * 0.16

        lw = (25.0 + max(0.0, -peek) * 3.0) * scale
        lh = (26.0 + max(0.0, -peek) * 3.0) * scale
        rw = (25.0 + max(0.0, peek) * 3.0) * scale
        rh = (26.0 + max(0.0, peek) * 3.0) * scale

        gap = 22.0 * scale
        gx = peek * 5.2
        gy = -1.2 * abs(peek)

        ok.draw_rounded_eye(
            draw, 64.0 - gap + shift_x, 32.0 + gy * 0.5, lw, lh, r=8.0,
            shade=255, pupil=(gx, gy, 4.9 * scale), highlight=True
        )
        ok.draw_rounded_eye(
            draw, 64.0 + gap + shift_x, 32.0 + gy * 0.5, rw, rh, r=8.0,
            shade=255, pupil=(gx, gy, 4.9 * scale), highlight=True
        )

        # Crisp solid 4-point sparkles twinkling playfully during each peek
        if peek < -0.35:
            sp = math.sin(_clamp((t - 0.14) / 0.28) * math.pi)
            if sp > 0.25:
                ok.draw_sparkle(draw, 14.0, 16.0 - sp * 2.0, 5.2 * sp, shade=255)
                ok.draw_sparkle(draw, 22.0, 48.0 + sp * 1.5, 3.4 * sp, shade=255)
        elif peek > 0.35:
            sp = math.sin(_clamp((t - 0.64) / 0.26) * math.pi)
            if sp > 0.25:
                ok.draw_sparkle(draw, 114.0, 16.0 - sp * 2.0, 5.2 * sp, shade=255)
                ok.draw_sparkle(draw, 106.0, 48.0 + sp * 1.5, 3.4 * sp, shade=255)

        frames.append(ok.to_1bit_xbmp(img, threshold=THRESHOLD, use_dither=False))
    return frames


SPECS = [
    ("anim_listening",       48, 24, True,  gen_listening),
    ("anim_processing",      40, 24, True,  gen_processing),
    ("anim_thinking",        32, 24, False, gen_thinking),
    ("anim_scanning",        36, 24, False, gen_scanning),
    ("anim_searching",       32, 24, False, gen_searching),
    ("anim_eye_tracking",    48, 24, True,  gen_eye_tracking),
    ("anim_double_take",     26, 24, False, gen_double_take),
    ("anim_curious",         28, 24, False, gen_curious),
    ("anim_curious_looking", 32, 24, False, gen_curious_looking),
]


def main():
    os.makedirs(FRAMES_DIR, exist_ok=True)
    os.makedirs(PREVIEWS_DIR, exist_ok=True)

    print(f"{'Animation':<24} {'Frames':>6} {'FPS':>4} {'Loop':>5} {'Raw B':>8} {'RLE B':>8} {'Ratio':>7}")
    print("-" * 68)
    total_raw_all = 0
    total_enc_all = 0
    for name, n_frames, fps, loop, fn in SPECS:
        raw_frames = fn(n_frames)
        assert len(raw_frames) == n_frames, f"{name}: expected {n_frames} frames, got {len(raw_frames)}"
        hdr_path = os.path.join(FRAMES_DIR, f"{name}.h")
        gif_path = os.path.join(PREVIEWS_DIR, f"{name}.gif")
        raw_b, enc_b = ok.emit_anim_header(hdr_path, name, raw_frames, fps=fps, loop=loop)
        ok.save_preview_gif(raw_frames, gif_path, fps=fps, scale=2)
        total_raw_all += raw_b
        total_enc_all += enc_b
        ratio = 100.0 * enc_b / max(1, raw_b)
        print(f"{name:<24} {n_frames:>6} {fps:>4} {str(loop):>5} {raw_b:>8} {enc_b:>8} {ratio:>6.1f}%")
    print("-" * 68)
    print(f"{'TOTAL':<24} {sum(s[1] for s in SPECS):>6} {'':>4} {'':>5} {total_raw_all:>8} {total_enc_all:>8} {100.0*total_enc_all/max(1,total_raw_all):>6.1f}%")


if __name__ == "__main__":
    main()

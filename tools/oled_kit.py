"""
oled_kit.py - Shared 4x-supersampled 128x64 1-bit OLED frame renderer,
Bayer 4x4 ditherer, U8g2 XBMP (LSB-first) packer, PackBits RLE compressor,
PROGMEM C header emitter, and animated GIF/contact-sheet preview exporter.
"""

import math
import os
from typing import List, Callable, Tuple
from PIL import Image, ImageDraw

WIDTH = 128
HEIGHT = 64
SCALE = 4
HI_W = WIDTH * SCALE
HI_H = HEIGHT * SCALE

# 4x4 Bayer ordered dithering matrix normalized to [0..1)
BAYER_4X4 = [
    [ 0/16.0,  8/16.0,  2/16.0, 10/16.0],
    [12/16.0,  4/16.0, 14/16.0,  6/16.0],
    [ 3/16.0, 11/16.0,  1/16.0,  9/16.0],
    [15/16.0,  7/16.0, 13/16.0,  5/16.0],
]


def new_canvas() -> Tuple[Image.Image, ImageDraw.ImageDraw]:
    """Create a 4x supersampled grayscale (0..255) canvas."""
    img = Image.new("L", (HI_W, HI_H), 0)
    return img, ImageDraw.Draw(img)


def ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def ease_out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def draw_rounded_eye(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    w: float,
    h: float,
    r: float = 8.0,
    shade: int = 255,
    slope_top: float = 0.0,
    slope_bot: float = 0.0,
    top_cut: float = 0.0,
    bot_cut: float = 0.0,
    pupil: Tuple[float, float, float] = None,
    highlight: bool = True,
):
    """Draw a high-resolution rounded eye with optional angled brow/cheek slopes and pupil."""
    if w < 1 or h < 1:
        return
    sx = SCALE
    x0 = (cx - w / 2.0) * sx
    y0 = (cy - h / 2.0) * sx
    x1 = (cx + w / 2.0) * sx
    y1 = (cy + h / 2.0) * sx
    rad = min(r * sx, (x1 - x0) / 2.0, (y1 - y0) / 2.0)
    rad = max(0.0, rad)

    draw.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=shade)

    # Top angled lid cut (slope_top > 0 slants down inward/right depending on sign)
    if top_cut > 0.0 or abs(slope_top) > 0.01:
        cut_l = (top_cut + max(0.0, slope_top)) * h * sx
        cut_r = (top_cut + max(0.0, -slope_top)) * h * sx
        draw.polygon([
            (x0 - 4, y0 - 4),
            (x1 + 4, y0 - 4),
            (x1 + 4, y0 + cut_r),
            (x0 - 4, y0 + cut_l),
        ], fill=0)

    # Bottom angled lid cut (for happy arches / cheek squint)
    if bot_cut > 0.0 or abs(slope_bot) > 0.01:
        cut_l = (bot_cut + max(0.0, slope_bot)) * h * sx
        cut_r = (bot_cut + max(0.0, -slope_bot)) * h * sx
        draw.polygon([
            (x0 - 4, y1 + 4),
            (x1 + 4, y1 + 4),
            (x1 + 4, y1 - cut_r),
            (x0 - 4, y1 - cut_l),
        ], fill=0)

    # Pupil cutout (black) + optional specular highlight
    if pupil is not None:
        px, py, pr = pupil
        ppx = (cx + px) * sx
        ppy = (cy + py) * sx
        ppr = max(1.0, pr * sx)
        draw.ellipse([ppx - ppr, ppy - ppr, ppx + ppr, ppy + ppr], fill=0)
        if highlight and ppr >= 3.0 * sx:
            hr = max(1.5, ppr * 0.30)
            hx = ppx - ppr * 0.32
            hy = ppy - ppr * 0.32
            draw.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=255)


def draw_heart(draw: ImageDraw.ImageDraw, cx: float, cy: float, size: float, shade: int = 255, highlight: bool = True):
    """Draw a smooth 3D-looking pixel heart using parametric curve."""
    pts = []
    steps = 40
    for i in range(steps):
        a = 2.0 * math.pi * i / steps
        x = 16.0 * (math.sin(a) ** 3)
        y = -(13.0 * math.cos(a) - 5.0 * math.cos(2 * a) - 2.0 * math.cos(3 * a) - math.cos(4 * a))
        pts.append(((cx + x * size / 16.0) * SCALE, (cy + y * size / 16.0) * SCALE))
    draw.polygon(pts, fill=shade)
    if highlight and size >= 5.0:
        hx = (cx - size * 0.36) * SCALE
        hy = (cy - size * 0.25) * SCALE
        hr = max(1.5, size * 0.16 * SCALE)
        draw.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=0)


def draw_sparkle(draw: ImageDraw.ImageDraw, cx: float, cy: float, size: float, shade: int = 255):
    """4-pointed star sparkle."""
    s = size * SCALE
    x = cx * SCALE
    y = cy * SCALE
    w = max(1.5, s * 0.26)
    pts = [
        (x, y - s),
        (x + w, y - w),
        (x + s, y),
        (x + w, y + w),
        (x, y + s),
        (x - w, y + w),
        (x - s, y),
        (x - w, y - w),
    ]
    draw.polygon(pts, fill=shade)


def draw_teardrop(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, angle: float = 0.0, shade: int = 255):
    """Draw a plump teardrop rotated by angle (radians)."""
    pts = []
    ca, sa = math.cos(angle), math.sin(angle)
    for i in range(24):
        t = 2.0 * math.pi * i / 24
        lx = r * math.sin(t) * (1.0 - 0.38 * math.cos(t))
        ly = -r * 1.45 * math.cos(t)
        rx = lx * ca - ly * sa
        ry = lx * sa + ly * ca
        pts.append(((cx + rx) * SCALE, (cy + ry) * SCALE))
    draw.polygon(pts, fill=shade)


def draw_bird(draw: ImageDraw.ImageDraw, cx: float, cy: float, scale: float, flap: float, shade: int = 255):
    """3D-friendly flying bird silhouette with animated wing flap."""
    s = scale * SCALE
    x = cx * SCALE
    y = cy * SCALE
    wing_y = math.sin(flap) * 4.5 * s
    # Body
    draw.ellipse([x - 3.2 * s, y - 1.6 * s, x + 3.2 * s, y + 1.6 * s], fill=shade)
    # Left/right wings
    lw = max(1.2, 1.4 * s)
    draw.line([(x - 0.8 * s, y), (x - 5.5 * s, y - 2.2 * s - wing_y)], fill=shade, width=int(round(lw)))
    draw.line([(x + 0.8 * s, y), (x + 5.5 * s, y - 2.2 * s - wing_y)], fill=shade, width=int(round(lw)))
    # Beak/tail hint
    draw.polygon([(x + 2.8 * s, y - 0.6 * s), (x + 5.0 * s, y + 0.1 * s), (x + 2.8 * s, y + 0.8 * s)], fill=shade)


def draw_anger_vein(draw: ImageDraw.ImageDraw, cx: float, cy: float, size: float, shade: int = 255):
    """Classic anime 4-corner pulsing anger vein symbol."""
    s = size * SCALE
    x = cx * SCALE
    y = cy * SCALE
    lw = max(2, int(round(1.6 * SCALE)))
    gap = s * 0.25
    # Four curved outward corners
    draw.arc([x - s, y - s, x - gap * 0.2, y - gap * 0.2], 0, 90, fill=shade, width=lw)
    draw.arc([x + gap * 0.2, y - s, x + s, y - gap * 0.2], 90, 180, fill=shade, width=lw)
    draw.arc([x + gap * 0.2, y + gap * 0.2, x + s, y + s], 180, 270, fill=shade, width=lw)
    draw.arc([x - s, y + gap * 0.2, x - gap * 0.2, y + s], 270, 360, fill=shade, width=lw)


def draw_exclamation(draw: ImageDraw.ImageDraw, cx: float, cy: float, h: float, shade: int = 255):
    """Crisp bold exclamation icon."""
    s = SCALE
    w = max(1.6, h * 0.19)
    draw.rounded_rectangle(
        [(cx - w) * s, (cy - h * 0.55) * s, (cx + w) * s, (cy + h * 0.16) * s],
        radius=w * s, fill=shade
    )
    dr = w * 1.05
    draw.ellipse([(cx - dr) * s, (cy + h * 0.30) * s, (cx + dr) * s, (cy + h * 0.30 + dr * 2) * s], fill=shade)


def draw_question(draw: ImageDraw.ImageDraw, cx: float, cy: float, h: float, shade: int = 255):
    """Crisp bold question mark icon."""
    s = SCALE
    lw = max(2, int(round(max(1.5, h * 0.20) * s)))
    r = h * 0.26
    draw.arc(
        [(cx - r) * s, (cy - h * 0.50) * s, (cx + r) * s, (cy - h * 0.50 + 2 * r) * s],
        195, 25, fill=shade, width=lw
    )
    draw.line([(cx + r * 0.85) * s, (cy - h * 0.22) * s, cx * s, (cy + h * 0.12) * s], fill=shade, width=lw)
    dr = max(1.1, h * 0.12)
    draw.ellipse([(cx - dr) * s, (cy + h * 0.28) * s, (cx + dr) * s, (cy + h * 0.28 + 2 * dr) * s], fill=shade)


def draw_blush_streaks(draw: ImageDraw.ImageDraw, cx: float, cy: float, w: float, h: float, alpha: float = 1.0, count: int = 4):
    """3D hatched diagonal blush streaks with subtle dither intensity (0..1)."""
    if alpha <= 0.05:
        return
    shade = int(max(60, min(255, alpha * 255)))
    # Soft dithered oval backing
    draw.ellipse(
        [(cx - w * 0.65) * SCALE, (cy - h * 0.55) * SCALE,
         (cx + w * 0.65) * SCALE, (cy + h * 0.55) * SCALE],
        fill=int(shade * 0.45)
    )
    step = w / max(1, count - 1)
    lw = max(2, int(round(1.35 * SCALE)))
    for i in range(count):
        sx = cx - w * 0.5 + i * step
        draw.line(
            [(sx + 1.4) * SCALE, (cy - h * 0.55) * SCALE,
             (sx - 1.4) * SCALE, (cy + h * 0.55) * SCALE],
            fill=shade, width=lw
        )


def draw_spiral_pupil(draw: ImageDraw.ImageDraw, cx: float, cy: float, max_r: float, phase: float, turns: float = 2.6, thickness: float = 2.1, shade: int = 0):
    """Draw a rotating Archimedes spiral (ideal for dizzy eyes)."""
    pts = []
    steps = 72
    for i in range(steps):
        u = i / (steps - 1)
        ang = phase + u * turns * 2.0 * math.pi
        r = 0.8 + u * max_r
        pts.append(((cx + math.cos(ang) * r) * SCALE, (cy + math.sin(ang) * r) * SCALE))
    draw.line(pts, fill=shade, width=max(2, int(round(thickness * SCALE))), joint="curve")


def draw_music_note(draw: ImageDraw.ImageDraw, cx: float, cy: float, size: float, double: bool = False, shade: int = 255):
    s = size * SCALE
    x = cx * SCALE
    y = cy * SCALE
    lw = max(2, int(round(1.3 * SCALE)))
    r = s * 0.28
    draw.ellipse([x - r * 1.4, y + s * 0.25 - r, x + r * 0.8, y + s * 0.25 + r], fill=shade)
    draw.line([x + r * 0.5, y + s * 0.25, x + r * 0.5, y - s * 0.65], fill=shade, width=lw)
    if double:
        x2 = x + s * 0.68
        draw.ellipse([x2 - r * 1.4, y + s * 0.15 - r, x2 + r * 0.8, y + s * 0.15 + r], fill=shade)
        draw.line([x2 + r * 0.5, y + s * 0.15, x2 + r * 0.5, y - s * 0.75], fill=shade, width=lw)
        draw.line([x + r * 0.5, y - s * 0.65, x2 + r * 0.5, y - s * 0.75], fill=shade, width=max(2, int(lw * 1.4)))
    else:
        draw.line([x + r * 0.5, y - s * 0.65, x + s * 0.58, y - s * 0.38], fill=shade, width=lw)


def draw_bolt(draw: ImageDraw.ImageDraw, cx: float, cy: float, h: float, shade: int = 255):
    """Crisp lightning bolt."""
    s = h * SCALE / 10.0
    x = cx * SCALE
    y = cy * SCALE
    pts = [
        (x + 1.2 * s, y - 5.0 * s),
        (x - 2.6 * s, y + 0.5 * s),
        (x - 0.1 * s, y + 0.5 * s),
        (x - 1.5 * s, y + 5.0 * s),
        (x + 2.8 * s, y - 0.8 * s),
        (x + 0.2 * s, y - 0.8 * s),
    ]
    draw.polygon(pts, fill=shade)


def draw_z_glyph(draw: ImageDraw.ImageDraw, cx: float, cy: float, size: float, shade: int = 255):
    s = size * SCALE
    x = cx * SCALE
    y = cy * SCALE
    lw = max(2, int(round(max(1.2, size * 0.22) * SCALE)))
    draw.line([(x - s * 0.45, y - s * 0.45), (x + s * 0.45, y - s * 0.45),
               (x - s * 0.45, y + s * 0.45), (x + s * 0.45, y + s * 0.45)], fill=shade, width=lw)


def to_1bit_xbmp(img: Image.Image, threshold: int = 128, use_dither: bool = True) -> bytes:
    """
    Downsample 4x grayscale image to 128x64, apply Bayer 4x4 dithering,
    and pack into U8g2 XBMP format (1024 bytes, 16 bytes/row, LSB-first per byte).
    """
    small = img.resize((WIDTH, HEIGHT), Image.Resampling.BILINEAR)
    px = small.load()
    out = bytearray(WIDTH * HEIGHT // 8)
    for y in range(HEIGHT):
        row_off = y * (WIDTH // 8)
        bm = BAYER_4X4[y & 3]
        for bx in range(WIDTH // 8):
            byte_val = 0
            x_base = bx * 8
            for bit in range(8):
                val = px[x_base + bit, y]
                if use_dither:
                    if val >= 250:
                        on = True
                    elif val <= 5:
                        on = False
                    else:
                        on = (val / 255.0) > bm[(x_base + bit) & 3]
                else:
                    on = val >= threshold
                if on:
                    byte_val |= (1 << bit)  # LSB-first for u8g2.drawXBMP
            out[row_off + bx] = byte_val
    return bytes(out)


def packbits_encode(data: bytes) -> bytes:
    """
    Simple PackBits RLE encoder matching BitmapPlayer.cpp decoder:
      - header 0..127   -> copy next (header + 1) literal bytes
      - header 128..255 -> repeat next 1 byte (257 - header) times
    """
    out = bytearray()
    n = len(data)
    i = 0
    while i < n:
        # Check for run of identical bytes
        run = 1
        while i + run < n and run < 128 and data[i + run] == data[i]:
            run += 1
        if run >= 3:
            out.append(257 - run)
            out.append(data[i])
            i += run
        else:
            # Literal sequence until next run >= 3 or 128 bytes
            lit_start = i
            while i < n and (i - lit_start) < 128:
                r = 1
                while i + r < n and r < 3 and data[i + r] == data[i]:
                    r += 1
                if r >= 3:
                    break
                i += 1
            lit_len = i - lit_start
            out.append(lit_len - 1)
            out.extend(data[lit_start:i])
    return bytes(out)


def packbits_decode(data: bytes, expected_len: int = 1024) -> bytes:
    """Reference decoder to verify exact round-trip fidelity."""
    out = bytearray()
    i = 0
    n = len(data)
    while i < n and len(out) < expected_len:
        h = data[i]
        i += 1
        if h < 128:
            cnt = h + 1
            out.extend(data[i:i + cnt])
            i += cnt
        else:
            cnt = 257 - h
            val = data[i]
            i += 1
            out.extend([val] * cnt)
    return bytes(out[:expected_len])


def emit_anim_header(
    out_path: str,
    symbol_prefix: str,
    raw_frames: List[bytes],
    fps: int = 20,
    loop: bool = False,
):
    """Write a self-contained PROGMEM C header with PackBits-compressed 128x64 frames."""
    encoded_frames = []
    for idx, raw in enumerate(raw_frames):
        assert len(raw) == 1024, f"Expected 1024 bytes, got {len(raw)}"
        enc = packbits_encode(raw)
        dec = packbits_decode(enc, 1024)
        assert dec == raw, f"RLE round-trip mismatch in {symbol_prefix} frame {idx}"
        encoded_frames.append(enc)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    guard = f"_{symbol_prefix.upper()}_FRAMES_H_"
    total_raw = len(raw_frames) * 1024
    total_enc = sum(len(e) for e in encoded_frames)
    lines = [
        f"// Auto-generated bit-by-bit 128x64 OLED animation: {symbol_prefix}",
        f"// Frames: {len(raw_frames)}, FPS: {fps}, Raw: {total_raw}B, RLE: {total_enc}B ({100.0*total_enc/max(1,total_raw):.1f}%)",
        f"#ifndef {guard}",
        f"#define {guard}",
        "",
        '#include "../BitmapTypes.h"',
        "",
    ]

    for i, enc in enumerate(encoded_frames):
        lines.append(f"static const uint8_t {symbol_prefix}_f{i:02d}[] PROGMEM = {{")
        for off in range(0, len(enc), 16):
            chunk = ", ".join(f"0x{b:02X}" for b in enc[off:off + 16])
            lines.append(f"\t{chunk},")
        lines.append("};")
        lines.append("")

    lines.append(f"static const BitmapFrameDesc {symbol_prefix}_table[] PROGMEM = {{")
    for i, enc in enumerate(encoded_frames):
        lines.append(f"\t{{ {symbol_prefix}_f{i:02d}, {len(enc)} }},")
    lines.append("};")
    lines.append("")
    lines.append(f"static const BitmapAnimSeq {symbol_prefix}_seq = {{")
    lines.append(f"\t{symbol_prefix}_table,")
    lines.append(f"\t{len(encoded_frames)},")
    lines.append(f"\t{fps},")
    lines.append(f"\t{'true' if loop else 'false'}")
    lines.append("};")
    lines.append("")
    lines.append(f"#endif // {guard}")
    lines.append("")

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return total_raw, total_enc


def xbmp_to_image(raw: bytes, scale: int = 2) -> Image.Image:
    """Convert 1024-byte LSB-first XBMP back to a PIL RGB image (cyan-white OLED tint)."""
    img = Image.new("RGB", (WIDTH, HEIGHT), (8, 12, 18))
    px = img.load()
    for y in range(HEIGHT):
        row_off = y * (WIDTH // 8)
        for bx in range(WIDTH // 8):
            b = raw[row_off + bx]
            x_base = bx * 8
            for bit in range(8):
                if b & (1 << bit):
                    px[x_base + bit, y] = (145, 240, 255)
    if scale > 1:
        img = img.resize((WIDTH * scale, HEIGHT * scale), Image.Resampling.NEAREST)
    return img


def save_preview_gif(raw_frames: List[bytes], out_gif: str, fps: int = 20, scale: int = 2):
    os.makedirs(os.path.dirname(out_gif), exist_ok=True)
    imgs = [xbmp_to_image(r, scale=scale) for r in raw_frames]
    dur = max(20, int(round(1000.0 / max(1, fps))))
    imgs[0].save(out_gif, save_all=True, append_images=imgs[1:], duration=dur, loop=0)

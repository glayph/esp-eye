#!/usr/bin/env python3
"""
Audit smoothness, frame-to-frame Hamming pixel delta, spike deltas, and loop seams
across all PackBits RLE animation headers in src/animations/frames/.
"""

import argparse
import json
import os
import re
import sys

FRAME_BYTES = 1024  # 128 x 64 / 8

RE_ARRAY = re.compile(
    r"static\s+const\s+uint8_t\s+(\w+)\s*\[\s*\]\s*PROGMEM\s*=\s*\{([^}]*)\}\s*;",
    re.DOTALL,
)
RE_HEX = re.compile(r"0[xX][0-9a-fA-F]{1,2}")
RE_DESC = re.compile(r"\{\s*(\w+)\s*,\s*(\d+)\s*\}")
RE_TABLE = re.compile(
    r"static\s+const\s+BitmapFrameDesc\s+(\w+)\s*\[\s*\](?:\s+PROGMEM)?\s*=\s*\{(.*?)\}\s*;",
    re.DOTALL,
)
RE_SEQ = re.compile(
    r"static\s+const\s+BitmapAnimSeq\s+\w+(?:\s+PROGMEM)?\s*=\s*\{\s*(\w+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(true|false)\s*\}\s*;",
    re.DOTALL,
)

# Precomputed popcount lookup table for 0..255
POPCOUNT = [bin(i).count("1") for i in range(256)]


def decode_packbits(src: bytes, dst_size: int = FRAME_BYTES) -> bytes:
    """Decode PackBits RLE matching BitmapPlayer::DecodePackBits."""
    dst = bytearray(dst_size)
    src_len = len(src)
    src_idx = 0
    dst_idx = 0
    while src_idx < src_len and dst_idx < dst_size:
        header = src[src_idx]
        src_idx += 1
        if header < 128:
            count = header + 1
            if src_idx + count > src_len or dst_idx + count > dst_size:
                raise ValueError(
                    f"PackBits literal overrun (src={src_idx}+{count}/{src_len}, dst={dst_idx}+{count}/{dst_size})"
                )
            dst[dst_idx:dst_idx + count] = src[src_idx:src_idx + count]
            src_idx += count
            dst_idx += count
        else:
            count = 257 - header
            if src_idx >= src_len or dst_idx + count > dst_size:
                raise ValueError(
                    f"PackBits repeat overrun (src={src_idx}/{src_len}, dst={dst_idx}+{count}/{dst_size})"
                )
            val = src[src_idx]
            src_idx += 1
            dst[dst_idx:dst_idx + count] = bytes((val,)) * count
            dst_idx += count
    if dst_idx != dst_size:
        raise ValueError(f"PackBits decoded {dst_idx} bytes, expected {dst_size}")
    return bytes(dst)


def hamming_diff(a: bytes, b: bytes) -> int:
    """Count differing pixels (bits) between two 1024-byte 1-bit framebuffers."""
    return sum(POPCOUNT[x ^ y] for x, y in zip(a, b))


def parse_and_audit(fpath: str) -> dict:
    with open(fpath, "r", encoding="utf-8") as fh:
        src = fh.read()

    name = os.path.basename(fpath)
    if name.startswith("anim_") and name.endswith(".h"):
        clip_name = name[len("anim_"):-2]
    else:
        clip_name = os.path.splitext(name)[0]

    arrays = {}
    for m in RE_ARRAY.finditer(src):
        arrays[m.group(1)] = bytes(int(h, 16) for h in RE_HEX.findall(m.group(2)))

    seq_m = RE_SEQ.search(src)
    if not seq_m:
        raise ValueError(f"{name}: missing BitmapAnimSeq")
    table_name, frame_count_s, fps_s, loop_s = seq_m.groups()
    frame_count = int(frame_count_s)
    fps = int(fps_s)
    loop = loop_s == "true"

    table_m = None
    for tm in RE_TABLE.finditer(src):
        if tm.group(1) == table_name:
            table_m = tm
            break
    if table_m is None:
        raise ValueError(f"{name}: missing table {table_name}")

    frames_rle = []
    frames_dec = []
    total_rle_bytes = 0
    for dm in RE_DESC.finditer(table_m.group(2)):
        sym, sz_s = dm.groups()
        sz = int(sz_s)
        if sym not in arrays:
            raise ValueError(f"{name}: missing frame array {sym}")
        data = arrays[sym]
        if len(data) != sz:
            raise ValueError(f"{name}: {sym} size mismatch ({len(data)} != {sz})")
        frames_rle.append(data)
        frames_dec.append(decode_packbits(data, FRAME_BYTES))
        total_rle_bytes += sz

    if len(frames_dec) != frame_count:
        raise ValueError(f"{name}: table has {len(frames_dec)} frames, seq says {frame_count}")

    deltas = []
    for i in range(frame_count - 1):
        deltas.append(hamming_diff(frames_dec[i], frames_dec[i + 1]))

    if deltas:
        avg_diff_px = sum(deltas) / len(deltas)
        max_diff_px = max(deltas)
        max_idx = deltas.index(max_diff_px)
        max_pair = f"{max_idx}->{max_idx + 1}"
    else:
        avg_diff_px = 0.0
        max_diff_px = 0
        max_pair = "n/a"

    if loop and frame_count > 1:
        seam_diff_px = hamming_diff(frames_dec[-1], frames_dec[0])
    else:
        seam_diff_px = None

    # Active pixel stats for context (optional reference)
    avg_on_px = sum(sum(POPCOUNT[b] for b in fr) for fr in frames_dec) / frame_count
    raw_bytes = frame_count * FRAME_BYTES
    ratio_pct = (total_rle_bytes / raw_bytes * 100.0) if raw_bytes else 0.0

    # Flags
    flags = []
    if avg_diff_px >= 250:
        flags.append("HIGH_AVG_DELTA")
    if max_diff_px >= 800:
        flags.append("SPIKE_FLASH")
    elif max_diff_px >= 500:
        flags.append("MODERATE_SPIKE")
    if seam_diff_px is not None:
        if seam_diff_px >= 300:
            flags.append("HARSH_LOOP_SEAM")
        elif seam_diff_px >= 120:
            flags.append("VISIBLE_LOOP_SEAM")

    return {
        "name": clip_name,
        "file": name,
        "frames": frame_count,
        "fps": fps,
        "loop": loop,
        "raw_bytes": raw_bytes,
        "rle_bytes": total_rle_bytes,
        "ratio_pct": round(ratio_pct, 1),
        "avg_on_px": round(avg_on_px, 1),
        "avg_diff_px": round(avg_diff_px, 1),
        "max_diff_px": max_diff_px,
        "max_pair": max_pair,
        "seam_diff_px": seam_diff_px,
        "flags": flags,
    }


def main():
    parser = argparse.ArgumentParser(description="Audit ESP32-Eyes animation smoothness metrics.")
    parser.add_argument(
        "--frames-dir",
        default=os.path.normpath(
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "animations", "frames")
        ),
        help="Path to src/animations/frames directory",
    )
    parser.add_argument("--json", action="store_true", help="Output raw JSON array")
    parser.add_argument("--sort", choices=["name", "avg", "max", "seam", "rle"], default="avg")
    args = parser.parse_args()

    if not os.path.isdir(args.frames_dir):
        print(f"ERROR: frames dir not found: {args.frames_dir}", file=sys.stderr)
        sys.exit(1)

    files = sorted(
        f for f in os.listdir(args.frames_dir) if f.startswith("anim_") and f.endswith(".h")
    )
    results = []
    errors = []
    for fname in files:
        fpath = os.path.join(args.frames_dir, fname)
        try:
            results.append(parse_and_audit(fpath))
        except Exception as exc:
            errors.append((fname, str(exc)))

    if args.sort == "name":
        results.sort(key=lambda r: r["name"])
    elif args.sort == "avg":
        results.sort(key=lambda r: r["avg_diff_px"], reverse=True)
    elif args.sort == "max":
        results.sort(key=lambda r: r["max_diff_px"], reverse=True)
    elif args.sort == "seam":
        results.sort(key=lambda r: (r["seam_diff_px"] if r["seam_diff_px"] is not None else -1), reverse=True)
    elif args.sort == "rle":
        results.sort(key=lambda r: r["rle_bytes"], reverse=True)

    if args.json:
        print(json.dumps({"count": len(results), "errors": errors, "animations": results}, indent=2))
        return

    total_frames = sum(r["frames"] for r in results)
    total_raw = sum(r["raw_bytes"] for r in results)
    total_rle = sum(r["rle_bytes"] for r in results)
    loop_count = sum(1 for r in results if r["loop"])
    oneshot_count = len(results) - loop_count
    avg_of_avgs = sum(r["avg_diff_px"] for r in results) / len(results) if results else 0.0

    print(f"=== ESP32-Eyes Animation Smoothness Audit ===")
    print(f"Directory : {args.frames_dir}")
    print(f"Animations: {len(results)} ({loop_count} loop, {oneshot_count} 1-shot) | Errors: {len(errors)}")
    print(f"Frames    : {total_frames} total | Raw: {total_raw:,} B | RLE: {total_rle:,} B ({total_rle/total_raw*100:.1f}%)")
    print(f"Mean avg_diff_px across pack: {avg_of_avgs:.1f} px")
    print()

    hdr = f"{'Animation':<20} {'Fr':>3} {'FPS':>3} {'Loop':<5} {'RLE(B)':>7} {'%Raw':>5} {'avg_dx':>7} {'max_dx':>7} {'@pair':<7} {'seam_dx':>7}  Flags"
    print(hdr)
    print("-" * len(hdr))
    for r in results:
        seam_s = str(r["seam_diff_px"]) if r["seam_diff_px"] is not None else "n/a"
        flag_s = ", ".join(r["flags"]) if r["flags"] else "-"
        print(
            f"{r['name']:<20} {r['frames']:>3} {r['fps']:>3} {'loop' if r['loop'] else '1shot':<5} "
            f"{r['rle_bytes']:>7} {r['ratio_pct']:>4.1f}% {r['avg_diff_px']:>7.1f} {r['max_diff_px']:>7} "
            f"{r['max_pair']:<7} {seam_s:>7}  {flag_s}"
        )

    flagged = [r for r in results if r["flags"]]
    print()
    print(f"Flagged animations ({len(flagged)}/{len(results)}):")
    for r in flagged:
        print(f"  - {r['name']}: {', '.join(r['flags'])} (avg={r['avg_diff_px']}, max={r['max_diff_px']}@{r['max_pair']}, seam={r['seam_diff_px']})")

    if errors:
        print()
        print("ERRORS:")
        for fn, msg in errors:
            print(f"  - {fn}: {msg}")


if __name__ == "__main__":
    main()

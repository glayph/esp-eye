# ESP32-Eyes Animation Smoothing Plan & Metrics Baseline

Generated from real PackBits RLE decoding via `tools/audit_smoothness.py` across all **48** headers in `src/animations/frames/`.

## 1. Corpus Summary

| Metric | Measured Value |
| :--- | :--- |
| Total animations | **48** (8 looping, 40 one-shot) |
| Parse / decode errors | **0** |
| Total frames | **1,524** (all at 24 FPS, 128×64 = 8,192 px / 1,024 B raw per frame) |
| Total raw framebuffer size | **1,560,576 B** (1.49 MiB) |
| Total PackBits RLE size | **683,996 B** (668.0 KiB, **43.8%** of raw) |
| Mean `avg_diff_px` across pack | **329.6 px/frame** (4.0% of screen) |
| Flagged animations | **35 / 48** (using thresholds below) |

### Audit Thresholds
- `HIGH_AVG_DELTA`: `avg_diff_px >= 250` px/frame
- `SPIKE_FLASH`: `max_diff_px >= 800` px/frame
- `MODERATE_SPIKE`: `500 <= max_diff_px < 800` px/frame
- `HARSH_LOOP_SEAM`: `seam_diff_px >= 300` px (last frame → frame 0, looping clips only)
- `VISIBLE_LOOP_SEAM`: `120 <= seam_diff_px < 300` px

---

## 2. Highlighted Findings

### Top 10 Smoothest Animations (Lowest `avg_diff_px`)

| Animation | Frames | Loop | RLE (B) | `avg_diff_px` | `max_diff_px` | `@pair` | `seam_diff_px` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `unimpressed` | 24 | 1-shot | 7,004 | **15.6** | 36 | `7->8` | n/a |
| `confused` | 32 | 1-shot | 16,853 | **52.5** | 111 | `14->15` | n/a |
| `charging` | 36 | loop | 11,395 | **53.3** | 77 | `1->2` | **552** *(HARSH)* |
| `suspicious` | 32 | 1-shot | 10,415 | **64.9** | 200 | `7->8` | n/a |
| `sleep` | 40 | loop | 7,696 | **67.3** | 117 | `22->23` | **89** *(clean)* |
| `sad` | 36 | 1-shot | 20,119 | **71.8** | 119 | `1->2` | n/a |
| `idle_breathing` | 36 | loop | 17,869 | **78.0** | 174 | `34->35` | 165 *(visible)* |
| `thinking` | 32 | 1-shot | 11,370 | **83.5** | 378 | `28->29` | n/a |
| `curious` | 28 | 1-shot | 10,451 | **100.3** | 337 | `24->25` | n/a |
| `micro_saccade` | 16 | 1-shot | 6,888 | **100.5** | 300 | `1->2` | n/a |

### Top 10 Highest-Delta / Spike-Flash Clips (by `max_diff_px` and `avg_diff_px`)

| Animation | Frames | Loop | `avg_diff_px` | `max_diff_px` | `@pair` | Flags | Likely Cause |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| `shocked` | 28 | 1-shot | **1837.0** | **6717** | `1->2` | `HIGH_AVG_DELTA, SPIKE_FLASH` | 82% of screen flips (full invert flash) |
| `glitch_error` | 28 | 1-shot | 922.4 | **2242** | `16->17` | `HIGH_AVG_DELTA, SPIKE_FLASH` | Intentional glitch scanline/shift burst |
| `sleepy` | 36 | 1-shot | 180.1 | **1816** | `15->16` | `SPIKE_FLASH` | 10× spike over avg — abrupt lid snap |
| `sneeze` | 32 | 1-shot | 430.0 | **1782** | `11->12` | `HIGH_AVG_DELTA, SPIKE_FLASH` | Rapid sneeze slam / burst |
| `crying` | 40 | 1-shot | 709.9 | **1490** | `21->22` | `HIGH_AVG_DELTA, SPIKE_FLASH` | Tear / sobbing geometry jump |
| `wake_up` | 30 | 1-shot | 322.6 | **1400** | `20->21` | `HIGH_AVG_DELTA, SPIKE_FLASH` | Abrupt lid open pop |
| `furious` | 32 | 1-shot | 1004.7 | **1297** | `15->16` | `HIGH_AVG_DELTA, SPIKE_FLASH` | Aggressive shake + pulsing brows |
| `laughing` | 32 | 1-shot | 863.5 | **1194** | `28->29` | `HIGH_AVG_DELTA, SPIKE_FLASH` | Fast bounce / snap back to rest |
| `startup` | 36 | 1-shot | 340.1 | **1120** | `29->30` | `HIGH_AVG_DELTA, SPIKE_FLASH` | Boot iris pop / final lock-in |
| `surprised` | 24 | 1-shot | 399.7 | **1102** | `5->6` | `HIGH_AVG_DELTA, SPIKE_FLASH` | Fast anticipation → wide pop |

### Loop Seam Audit (All 8 Looping Clips)

| Animation | Frames | `avg_diff_px` | `max_diff_px` | `seam_diff_px` | Seam / Avg Ratio | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `charging` | 36 | 53.3 | 77 | **552** | **10.36×** | `HARSH_LOOP_SEAM` |
| `music_dance` | 48 | 394.5 | 565 | **496** | 1.26× | `HARSH_LOOP_SEAM` |
| `eye_tracking` | 32 | 272.5 | 399 | **372** | 1.37× | `HARSH_LOOP_SEAM` |
| `listening` | 32 | 266.0 | 344 | **371** | 1.39× | `HARSH_LOOP_SEAM` |
| `processing` | 32 | 228.6 | 271 | **242** | 1.06× | `VISIBLE_LOOP_SEAM` |
| `idle_breathing` | 36 | 78.0 | 174 | **165** | **2.12×** | `VISIBLE_LOOP_SEAM` |
| `smooth_idle` | 36 | 165.0 | 780 | **140** | 0.85× | `VISIBLE_LOOP_SEAM` |
| `sleep` | 40 | 67.3 | 117 | **89** | 1.32× | Clean |

---

## 3. Complete Measured Metrics (All 48 Animations, Sorted by `avg_diff_px` Desc)

| Animation | Fr | FPS | Loop | RLE (B) | % Raw | `avg_diff_px` | `max_diff_px` | `@pair` | `seam_diff_px` | Flags |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `shocked` | 28 | 24 | 1shot | 22656 | 79.0% | 1837.0 | 6717 | `1->2` | n/a | HIGH_AVG_DELTA, SPIKE_FLASH |
| `furious` | 32 | 24 | 1shot | 16530 | 50.4% | 1004.7 | 1297 | `15->16` | n/a | HIGH_AVG_DELTA, SPIKE_FLASH |
| `glitch_error` | 28 | 24 | 1shot | 13507 | 47.1% | 922.4 | 2242 | `16->17` | n/a | HIGH_AVG_DELTA, SPIKE_FLASH |
| `laughing` | 32 | 24 | 1shot | 14757 | 45.0% | 863.5 | 1194 | `28->29` | n/a | HIGH_AVG_DELTA, SPIKE_FLASH |
| `crying` | 40 | 24 | 1shot | 18036 | 44.0% | 709.9 | 1490 | `21->22` | n/a | HIGH_AVG_DELTA, SPIKE_FLASH |
| `dizzy` | 48 | 24 | 1shot | 25894 | 52.7% | 676.7 | 848 | `22->23` | n/a | HIGH_AVG_DELTA, SPIKE_FLASH |
| `shake_no` | 24 | 24 | 1shot | 10583 | 43.1% | 575.4 | 915 | `0->1` | n/a | HIGH_AVG_DELTA, SPIKE_FLASH |
| `searching` | 32 | 24 | 1shot | 17162 | 52.4% | 501.8 | 773 | `9->10` | n/a | HIGH_AVG_DELTA, MODERATE_SPIKE |
| `frustrated` | 32 | 24 | 1shot | 15535 | 47.4% | 464.4 | 751 | `17->18` | n/a | HIGH_AVG_DELTA, MODERATE_SPIKE |
| `nod_yes` | 24 | 24 | 1shot | 10611 | 43.2% | 442.2 | 892 | `22->23` | n/a | HIGH_AVG_DELTA, SPIKE_FLASH |
| `sneeze` | 32 | 24 | 1shot | 11028 | 33.7% | 430.0 | 1782 | `11->12` | n/a | HIGH_AVG_DELTA, SPIKE_FLASH |
| `surprised` | 24 | 24 | 1shot | 14682 | 59.7% | 399.7 | 1102 | `5->6` | n/a | HIGH_AVG_DELTA, SPIKE_FLASH |
| `music_dance` | 48 | 24 | loop | 27169 | 55.3% | 394.5 | 565 | `24->25` | 496 | HIGH_AVG_DELTA, MODERATE_SPIKE, HARSH_LOOP_SEAM |
| `scanning` | 36 | 24 | 1shot | 17369 | 47.1% | 373.7 | 621 | `18->19` | n/a | HIGH_AVG_DELTA, MODERATE_SPIKE |
| `startup` | 36 | 24 | 1shot | 12139 | 32.9% | 340.1 | 1120 | `29->30` | n/a | HIGH_AVG_DELTA, SPIKE_FLASH |
| `shy` | 32 | 24 | 1shot | 14228 | 43.4% | 323.3 | 1058 | `9->10` | n/a | HIGH_AVG_DELTA, SPIKE_FLASH |
| `wake_up` | 30 | 24 | 1shot | 9065 | 29.5% | 322.6 | 1400 | `20->21` | n/a | HIGH_AVG_DELTA, SPIKE_FLASH |
| `scared` | 32 | 24 | 1shot | 22758 | 69.5% | 318.9 | 382 | `13->14` | n/a | HIGH_AVG_DELTA |
| `excited` | 32 | 24 | 1shot | 25275 | 77.1% | 318.3 | 499 | `14->15` | n/a | HIGH_AVG_DELTA |
| `glee` | 32 | 24 | 1shot | 12945 | 39.5% | 311.2 | 467 | `16->17` | n/a | HIGH_AVG_DELTA |
| `natural_blink` | 16 | 24 | 1shot | 4526 | 27.6% | 277.3 | 572 | `9->10` | n/a | HIGH_AVG_DELTA, MODERATE_SPIKE |
| `eye_tracking` | 32 | 24 | loop | 11067 | 33.8% | 272.5 | 399 | `15->16` | 372 | HIGH_AVG_DELTA, HARSH_LOOP_SEAM |
| `listening` | 32 | 24 | loop | 20332 | 62.0% | 266.0 | 344 | `17->18` | 371 | HIGH_AVG_DELTA, HARSH_LOOP_SEAM |
| `idea` | 32 | 24 | 1shot | 16707 | 51.0% | 261.1 | 888 | `10->11` | n/a | HIGH_AVG_DELTA, SPIKE_FLASH |
| `love` | 36 | 24 | 1shot | 20619 | 55.9% | 255.3 | 534 | `1->2` | n/a | HIGH_AVG_DELTA, MODERATE_SPIKE |
| `curious_looking` | 32 | 24 | 1shot | 13069 | 39.9% | 245.3 | 654 | `28->29` | n/a | MODERATE_SPIKE |
| `double_take` | 26 | 24 | 1shot | 11033 | 41.4% | 245.3 | 832 | `12->13` | n/a | SPIKE_FLASH |
| `processing` | 32 | 24 | loop | 13969 | 42.6% | 228.6 | 271 | `0->1` | 242 | VISIBLE_LOOP_SEAM |
| `surprise_to_happy` | 32 | 24 | 1shot | 13082 | 39.9% | 211.1 | 818 | `13->14` | n/a | SPIKE_FLASH |
| `yawn` | 40 | 24 | 1shot | 11909 | 29.1% | 201.0 | 727 | `27->28` | n/a | MODERATE_SPIKE |
| `daydream` | 48 | 24 | 1shot | 24813 | 50.5% | 197.7 | 253 | `19->20` | n/a | - |
| `sleepy` | 36 | 24 | 1shot | 10918 | 29.6% | 180.1 | 1816 | `15->16` | n/a | SPIKE_FLASH |
| `smooth_idle` | 36 | 24 | loop | 14549 | 39.5% | 165.0 | 780 | `28->29` | 140 | MODERATE_SPIKE, VISIBLE_LOOP_SEAM |
| `happy` | 28 | 24 | 1shot | 6448 | 22.5% | 146.4 | 806 | `1->2` | n/a | SPIKE_FLASH |
| `squint` | 24 | 24 | 1shot | 4426 | 18.0% | 129.1 | 450 | `2->3` | n/a | - |
| `playful` | 28 | 24 | 1shot | 11528 | 40.2% | 117.4 | 177 | `0->1` | n/a | - |
| `wink_left` | 24 | 24 | 1shot | 11533 | 46.9% | 103.3 | 266 | `1->2` | n/a | - |
| `wink_right` | 24 | 24 | 1shot | 11479 | 46.7% | 102.6 | 268 | `1->2` | n/a | - |
| `micro_saccade` | 16 | 24 | 1shot | 6888 | 42.0% | 100.5 | 300 | `1->2` | n/a | - |
| `curious` | 28 | 24 | 1shot | 10451 | 36.5% | 100.3 | 337 | `24->25` | n/a | - |
| `thinking` | 32 | 24 | 1shot | 11370 | 34.7% | 83.5 | 378 | `28->29` | n/a | - |
| `idle_breathing` | 36 | 24 | loop | 17869 | 48.5% | 78.0 | 174 | `34->35` | 165 | VISIBLE_LOOP_SEAM |
| `sad` | 36 | 24 | 1shot | 20119 | 54.6% | 71.8 | 119 | `1->2` | n/a | - |
| `sleep` | 40 | 24 | loop | 7696 | 18.8% | 67.3 | 117 | `22->23` | 89 | - |
| `suspicious` | 32 | 24 | 1shot | 10415 | 31.8% | 64.9 | 200 | `7->8` | n/a | - |
| `charging` | 36 | 24 | loop | 11395 | 30.9% | 53.3 | 77 | `1->2` | 552 | HARSH_LOOP_SEAM |
| `confused` | 32 | 24 | 1shot | 16853 | 51.4% | 52.5 | 111 | `14->15` | n/a | - |
| `unimpressed` | 24 | 24 | 1shot | 7004 | 28.5% | 15.6 | 36 | `7->8` | n/a | - |

---

## 4. Actionable Smoothing Roadmap

### 4.1 Sub-Pixel Antialiasing vs 1-Bit Edge Stability
SSD1306/SH1106 panels are strictly **1-bit monochrome** — naive spatial dithering or Bayer matrices create heavy temporal shimmer ("boiling edges") when rounded eyes translate by 0.5 px per frame, and sharply inflate PackBits RLE size (already visible in `shocked` at 79.0% raw and `excited` at 77.1% raw).
- **Guideline**: Render geometry at 4× supersampling (512×256) in `tools/oled_kit.py`, then apply **fixed-threshold quantization with edge hysteresis** (a pixel flips only if its supersampled coverage crosses `0.62` ON / `0.38` OFF relative to the prior frame) on slow idle/breathing clips (`idle_breathing`, `sleep`, `unimpressed`).
- **Expected gain**: Eliminates 1-pixel edge flicker on slow sine motion and improves PackBits compression by ~8–15%.

### 4.2 Temporal Hold Curves & Spike Damping
Not all spikes are bugs — `glitch_error` (2,242 px) and `shocked` (6,717 px invert flash) are stylistic. However, several organic clips show accidental 1-frame snaps:
- **`sleepy` (`max=1816 @ 15->16`, 10× avg)**: Add a 2-frame lid-ease interpolation between frames 14–17.
- **`wake_up` (`max=1400 @ 20->21`)**: Replace step jump with an ease-out-cubic lid rise over 4 frames.
- **`happy` (`max=806 @ 1->2`)** & **`shake_no` (`max=915 @ 0->1`)**: Insert 1–2 anticipation/entry frames so frame 0→1 doesn't pop from neutral.
- **`smooth_idle` (`max=780 @ 28->29`)**: Smooth out the late blink/saccade recovery curve.
- **`nod_yes` (`max=892 @ 22->23`)**: Add a 2-frame damped settle at the end of the clip.
- **`shocked` (`max=6717 @ 1->2`)**: Keep the shock flash intentional, *or* offer a soft-flash variant (eye-only flash instead of full 128×64 inversion) for photosensitive / battery-saving builds.

### 4.3 Seamless Loop Wrapping (Priority Fixes)
Every looping clip should satisfy `seam_diff_px <= 1.25 * avg_diff_px` (and ideally `< 120 px`):
1. **`charging` (`seam=552 px`, 10.4× avg)**: Append a 4–6 frame smooth drain/pulse fade or switch the charge bar to a continuous **traveling wave / ping-pong** instead of resetting full → empty in one frame.
2. **`music_dance` (`seam=496 px`)**: Ensure the beat phase covers an integer number of cycles (`2πk`) so frame 47 leads cleanly into frame 0.
3. **`eye_tracking` (`seam=372 px`) & `listening` (`seam=371 px`)**: Use a closed Lissajous/periodic phase (`t = 2π·i/N`) with matching velocity sign at `i=0` and `i=N-1`.
4. **`processing` (`seam=242 px`)**: Align spinner/dot phase modulo `N` so the wrap step equals the normal inter-frame step.
5. **`idle_breathing` (`seam=165 px`, 2.1× avg)**: Fix the `f35 → f00` transition where the blink/breath phase doesn't match `f00`'s radius; target `seam_diff_px < 80 px` (matching `sleep`).
6. **`smooth_idle` (`seam=140 px`)**: Verify blink closure settles 2+ frames before `f35`.

### 4.4 30 FPS vs 24 FPS I2C Bandwidth Trade-Off
A full 128×64 SSD1306 framebuffer is **1,024 bytes** plus ~17 bytes of page-addressing/control overhead ≈ **1,041 bytes** per push (×9 bits/byte including ACK ≈ **9,369 I2C bits**).

| I2C Clock | Raw Wire Time / Frame | Frame Budget @ 24 FPS (41.67 ms) | Frame Budget @ 30 FPS (33.33 ms) | Headroom @ 24 FPS | Headroom @ 30 FPS |
| :---: | :---: | :---: | :---: | :---: | :---: |
| **400 kHz** | **23.4 ms** | 41.67 ms | 33.33 ms | 18.2 ms (44%) | 9.9 ms (30%) |
| **800 kHz** | **11.7 ms** | 41.67 ms | 33.33 ms | 30.0 ms (72%) | 21.6 ms (65%) |
| **1.0 MHz** | **9.4 ms** | 41.67 ms | 33.33 ms | 32.3 ms (78%) | 24.0 ms (72%) |

- **Recommendation**: **Stay at 24 FPS** for the 48-clip pack on 400 kHz I2C. Moving to 30 FPS increases flash storage by **+25%** (~+171 KB RLE, from 668 KB to ~839 KB) and cuts per-frame CPU/sensor headroom in half at 400 kHz.
- **When 30 FPS makes sense**: Only if the bus is bumped to **800 kHz–1 MHz** *and* dirty-page / partial-row OLED transfer is enabled (since most idle frames only modify ~1–4% of pixels, cutting average I2C wire time below 6 ms).

### 4.5 Adaptive Blink-Wipe Transitions
Hard cuts between arbitrary 1-shot clips (e.g., `furious` → `idle`, or `excited` → `sleep`) can cause a 1,000–3,000 px single-frame jump on the OLED.
- **Strategy**: Insert a fast **adaptive blink-wipe** (4–6 frames at 24 FPS, ~170–250 ms) when switching between clips whose end-frame and start-frame Hamming delta exceeds `600 px`:
  - Frames 0–1: Close eyelids downward over the outgoing frame.
  - Frame 2: Hold 1-frame closed bar (swap clip buffer invisibly behind the closed lid).
  - Frames 3–5: Ease-out open revealing the incoming clip's frame 0.
- **Exception**: Skip blink-wipe for direct emotional escalations (`surprised` → `surprise_to_happy`, `sleep` → `wake_up`) where instant continuity is desired.

---

## 5. Verification

Run the audit tool anytime after regenerating headers:
```bash
python3 tools/audit_smoothness.py --sort avg
python3 tools/audit_smoothness.py --sort seam
python3 tools/audit_smoothness.py --json > audit_baseline.json
```

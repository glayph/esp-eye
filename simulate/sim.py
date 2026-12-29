"""
ESP32-Eyes Live Windows Simulator (Optimized Pure Python + Built-in Tkinter)
- Ultra-fast RLE scanline Canvas pool (<1ms/frame, ~2% CPU, zero allocations)
- Camera capped at 320x240 @ 15 FPS (low heat/load) with crisp 320x240 preview
  and fixed 96x96 input for the FOMO 12x12 Lightweight Detection Model
- Smooth non-resetting saccade tracking + bind_all keyboard controls + clean drag return
- Natural behaviour model (same as the firmware): saccade/fixation gaze engine, gamma-timed
  synchronous blinks, pupil micro-saccades. Eyes hold perfectly still between saccades -
  no idle up/down bobbing. "Normal" mode = calm + alive, any event gets a reaction, then it
  settles back to Normal (like Vector / EMO).
"""

import base64
import math
import os
import random
import re
import threading
import time
import tkinter as tk
import traceback
from dataclasses import dataclass

try:
    import numpy as np
except ImportError:
    np = None

try:
    import cv2
except ImportError:
    cv2 = None

Interpreter = None
for _mod in ("ai_edge_litert.interpreter", "tflite_runtime.interpreter", "tensorflow.lite"):
    try:
        _pkg = __import__(_mod, fromlist=["Interpreter"])
        Interpreter = getattr(_pkg, "Interpreter", None)
        if Interpreter is not None:
            break
    except ImportError:
        pass

OLED_W = 128
OLED_H = 64
SCALE = 6

# Crisp preview size, while camera hardware & FOMO stay capped at low resolution (cool device)
CAM_VIEW_W = 320
CAM_VIEW_H = 240
FOMO_INPUT_SIZE = 96
FOMO_GRID = 12

BG_HEX = "#080c10"
FG_HEX = "#d8f6ff"
INACTIVITY_SLEEP_SEC = 40.0


def clamp01(t: float) -> float:
    return 0.0 if t <= 0.0 else (1.0 if t >= 1.0 else t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_in_out_quad(t: float) -> float:
    t = clamp01(t)
    return 2.0 * t * t if t < 0.5 else 1.0 - 2.0 * (1.0 - t) ** 2


def ease_in_out_cubic(t: float) -> float:
    t = clamp01(t)
    if t < 0.5:
        return 4.0 * t * t * t
    u = -2.0 * t + 2.0
    return 1.0 - (u * u * u) * 0.5


def ease_in_out_sine(t: float) -> float:
    t = clamp01(t)
    return 0.5 * (1.0 - math.cos(math.pi * t))


def ease_out_back(t: float) -> float:
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    c1 = 0.7
    c3 = c1 + 1.0
    u = t - 1.0
    return 1.0 + c3 * u * u * u + c1 * u * u


# ---------------------------------------------------------------------------
# Natural motion model (mirrors firmware NaturalMotion.h / LookAssistant.cpp / BlinkAssistant.cpp)
#   Lee, Badler & Badler, "Eyes Alive" (2002): saccade size ~ exp(-A/6.9 deg), mutual-gaze
#   fixation ~3 s, gaze-away ~0.9 s; spontaneous blinks ~15-20/min with gamma-like intervals,
#   bilateral, clustered at large gaze shifts.
# ---------------------------------------------------------------------------
def ease_saccade(t: float) -> float:
    """Minimum-jerk profile (fast peak velocity, soft landing, NO overshoot)."""
    t = clamp01(t)
    w = 1.0 - (1.0 - t) ** 1.35
    return w * w * w * (w * (6.0 * w - 15.0) + 10.0)


def nm_exp(mean: float) -> float:
    return -mean * math.log(max(1e-4, random.random()))


def nm_gamma2(mean: float) -> float:
    return nm_exp(mean * 0.5) + nm_exp(mean * 0.5)


def nm_pick(weights) -> int:
    r = random.random() * sum(weights)
    for i, w in enumerate(weights):
        r -= w
        if r < 0.0:
            return i
    return len(weights) - 1


class GazeEngine:
    """Saccade / fixation state machine: ENGAGED (rest on the home gaze) <-> AWAY (short glance)."""
    DEG = 25.0   # normalised gaze 1.0 ~ 25 degrees
    DIR_W = (1.00, 0.35, 0.40, 0.35, 1.00, 0.35, 0.45, 0.35)
    COS = (1.0, 0.7071, 0.0, -0.7071, -1.0, -0.7071, 0.0, 0.7071)
    SIN = (0.0, 0.7071, 1.0, 0.7071, 0.0, -0.7071, -1.0, -0.7071)

    def __init__(self, app):
        self.app = app
        self.min_i, self.max_i = 1.4, 4.2        # mean mutual-gaze fixation = 2.8 s
        self.activity = 1.0                      # 0.3 subdued .. 1.3 lively
        self.vscale = 0.6                        # vertical travel of autonomous glances
        self.base_x = self.base_y = 0.0
        self.home_x = self.home_y = 0.0
        self.away = False
        self.last_side = 0
        self.chain = 0
        self.next_t = time.perf_counter() + 1.2
        self.saccades = 0

    def engaged_mean(self) -> float:
        return 0.5 * (self.min_i + self.max_i) / math.sqrt(max(0.35, self.activity))

    def _schedule(self, now, mean, lo, hi):
        self.next_t = now + max(lo, min(hi, nm_gamma2(mean)))

    def set_home(self, x, y):
        self.home_x = max(-1.0, min(1.0, x))
        self.home_y = max(-1.0, min(1.0, y))

    def on_scripted(self, x, y, now):
        """An animation looked somewhere on purpose: stay put for a natural fixation first."""
        self.base_x, self.base_y = x, y
        self.away = False
        self.chain = 0
        self._schedule(now, self.engaged_mean() * 0.6, 0.5, 4.0)

    def rearm(self, now):
        self.away = False
        self.chain = 0
        self._schedule(now, self.engaged_mean() * 0.6, 0.5, 4.0)

    def _execute(self, x, y, now):
        x = max(-0.95, min(0.95, x))
        y = max(-0.70, min(0.70, y))
        dx, dy = x - self.base_x, y - self.base_y
        dist = math.hypot(dx, dy)
        if dist < 0.03:
            return
        self.base_x, self.base_y = x, y
        self.saccades += 1
        self.app._apply_look(x, y, 0.060 + 0.140 * dist)
        # people often blink in the middle of a large gaze shift (never a tiny one)
        if dist > 0.38 and self.app.blink_allowed(now):
            if random.random() < min(0.55, (dist - 0.38) * 1.4):
                self.app.blinker.blink_now(now, "quick")

    def _pick(self, now):
        act = max(0.3, min(1.3, self.activity))
        eng = self.engaged_mean()
        min_i = self.min_i * 0.55
        max_i = max(self.max_i, self.min_i) * 1.7
        if self.away:
            if self.chain < 1 and random.random() < 0.16 * act:
                self.chain += 1
                a = (2.5 + nm_exp(5.0)) * act / self.DEG
                w = [self.DIR_W[i] * (0.4 if self.COS[i] * self.last_side > 0.1 else 1.0) for i in range(8)]
                k = nm_pick(w)
                self._execute(self.home_x + self.COS[k] * a, self.home_y + self.SIN[k] * a * self.vscale, now)
                self._schedule(now, 0.45, 0.26, 1.1)
                return
            self.chain = 0
            self.away = False
            self._execute(self.home_x + (random.random() - 0.5) * 0.10,
                          self.home_y + (random.random() - 0.5) * 0.06, now)
            self._schedule(now, eng, min_i, max_i)
            return
        if random.random() < 0.68 * min(act, 1.0):
            a_deg = min(22.0, (3.0 + nm_exp(6.9)) * act)
            a = a_deg / self.DEG
            w = [self.DIR_W[i] * (0.55 if self.COS[i] * self.last_side > 0.1 else 1.0) for i in range(8)]
            k = nm_pick(w)
            self.last_side = 1 if self.COS[k] > 0.1 else (-1 if self.COS[k] < -0.1 else 0)
            self._execute(self.home_x + self.COS[k] * a, self.home_y + self.SIN[k] * a * self.vscale, now)
            self.away = True
            self.chain = 0
            self._schedule(now, max(0.35, min(1.3, eng * 0.32)), 0.26, 2.2)
        else:
            a = (1.5 + nm_exp(2.5)) * act / self.DEG
            ang = random.random() * 2.0 * math.pi
            self._execute(self.home_x + math.cos(ang) * a, self.home_y + math.sin(ang) * a * self.vscale, now)
            self._schedule(now, eng, min_i, max_i)

    def update(self, now):
        if now >= self.next_t:
            self._pick(now)


class BlinkEngine:
    """Spontaneous blinks ONLY in Normal (idle) mode, with strict 2.0s post-animation cooldown."""

    POST_ANIM_COOLDOWN_S = 2.0

    def __init__(self, app):
        self.app = app
        self.lo, self.hi = 2.4, 6.0
        self.kind = "normal"
        self.scale = 1.0
        self.double_chance = 15
        self.variation_chance = 25
        self.pending_t = None
        self.pending_kind = "quick"
        now = time.perf_counter()
        self.suppress_until = now + self.POST_ANIM_COOLDOWN_S
        self.next_t = self.suppress_until + self._interval()
        self.count = 0

    def set_profile(self, kind: str, scale: float = 1.0):
        self.kind = kind
        self.scale = scale

    def _interval(self) -> float:
        lo = self.lo * self.scale
        hi = self.hi * self.scale
        return min(hi * 1.4, lo + nm_gamma2((hi - lo) * 0.55))

    def is_suppressed(self, now: float) -> bool:
        return now < self.suppress_until

    def cancel_pending(self, now: float = None):
        t_now = time.perf_counter() if now is None else now
        self.pending_t = None
        self.next_t = max(t_now, self.suppress_until) + self._interval()

    def suppress_for(self, now: float = None, duration_s: float = None):
        t_now = time.perf_counter() if now is None else now
        dur = self.POST_ANIM_COOLDOWN_S if duration_s is None else float(duration_s)
        self.suppress_until = max(self.suppress_until, t_now + dur)
        self.pending_t = None
        # First blink starts AFTER the full cooldown (never right on frame 1 of Normal mode).
        self.next_t = self.suppress_until + 0.15

    def reset(self, now):
        self.next_t = max(now, self.suppress_until) + self._interval()

    def blink_now(self, now, kind="normal"):
        if not self.app.blink_allowed(now):
            return
        self.app.blink(kind, force=False)
        self.count += 1
        self.reset(now)

    def update(self, now):
        if not self.app.blink_allowed(now):
            self.cancel_pending(now)
            return
        if self.pending_t is not None and now >= self.pending_t:
            self.pending_t = None
            self.app.blink(self.pending_kind, force=False)
            self.count += 1
        if now < self.next_t:
            return
        kind = self.kind
        if random.randint(0, 99) < self.variation_chance:
            kind = ("quick", "half", "slow")[nm_pick((40, 35, 25))]
        self.app.blink(kind, force=False)
        self.count += 1
        if random.randint(0, 99) < self.double_chance:
            self.pending_t = now + 0.26
            self.pending_kind = "quick"
        self.reset(now)


# Emotion -> gaze/blink personality (home gaze, activity, preferred blink, blink-rate scale)
EMO_HOME = {
    "sad": (0.0, -0.30), "shy": (0.30, -0.35), "sleepy": (0.0, -0.20), "drowsy": (0.0, -0.25),
    "thinking": (0.35, 0.45), "bored": (-0.30, -0.10), "annoyed": (-0.35, 0.05),
    "suspicious": (0.50, 0.0), "awe": (0.0, 0.30), "daydreaming": (0.20, 0.30),
    "unimpressed": (-0.30, 0.0), "embarrassed": (0.30, -0.30), "crying": (0.0, -0.30),
}
EMO_SUBDUED = {"sad", "sleepy", "drowsy", "bored", "focused", "cozy", "zen", "crying", "unimpressed",
               "shy", "awe", "listening", "embarrassed"}
EMO_BLINK = {
    "slow": {"sleepy", "drowsy", "sad", "awe", "shy", "pleading", "adoring", "love", "cozy", "zen", "crying", "thinking"},
    "quick": {"focused", "angry", "furious", "frustrated", "playful", "excited", "glee", "eager", "scared", "startled"},
    "half": {"bored", "annoyed", "unimpressed", "suspicious", "skeptic", "squint", "grumpy", "smug"},
}
JOY_EMOS = {"happy", "glee", "excited", "playful", "love", "adoring", "eager", "proud", "silly"}


class FOMODetector:
    """
    FOMO (Faster Objects, More Objects) Lightweight Grid Object Detection Model.
    - Hardware input capped at 320x240 @ 15fps so camera/device stays cool.
    - Model input fixed at 96x96 -> 12x12 spatial grid.
    - Uses TFLite FOMO model if simulate/models/fomo_model.tflite exists;
      otherwise uses a clean foreground+skin/object 12x12 FOMO grid detector
      that ignores static background walls.
    """

    def __init__(self):
        self.available = False
        self.enabled = True
        self.mode_name = "FOMO-Grid-12x12"
        self.latest_frame = None
        self.preview_b64 = None
        self.detections = []
        self.target_x = 0.0
        self.target_y = 0.0
        self.best_conf = 0.0
        self.best_label = "none"
        self._interpreter = None
        self._in_details = None
        self._out_details = None
        self._bg_gray = None
        self._locked_xy = None
        self._locked_ttl = 0
        self.show_skeleton = True
        self._face_cascade = None
        self._smooth_face = None
        self._face_ttl = 0
        self._smooth_hands = {"L": None, "R": None}
        if cv2 is not None:
            try:
                cpath = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
                if os.path.exists(cpath):
                    self._face_cascade = cv2.CascadeClassifier(cpath)
            except Exception:
                self._face_cascade = None
        self._cap = None
        self._running = False
        self.preview_wanted = True      # set by the UI: skip overlay + PNG encode when the window is hidden
        self._frame_no = 0
        self._lock = threading.Lock()
        self._init_model()
        self._start_camera()

    def _init_model(self):
        model_path = os.path.join(os.path.dirname(__file__), "models", "fomo_model.tflite")
        if Interpreter is not None and os.path.exists(model_path):
            try:
                self._interpreter = Interpreter(model_path=model_path)
                self._interpreter.allocate_tensors()
                self._in_details = self._interpreter.get_input_details()
                self._out_details = self._interpreter.get_output_details()
                self.mode_name = "FOMO-TFLite"
            except Exception:
                self._interpreter = None

    def _start_camera(self):
        if cv2 is None or np is None:
            return
        for idx in (0, 1):
            try:
                cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW) if hasattr(cv2, "CAP_DSHOW") else cv2.VideoCapture(idx)
                if cap is not None and cap.isOpened():
                    # Cap hardware resolution & FPS to prevent device heating
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_VIEW_W)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_VIEW_H)
                    cap.set(cv2.CAP_PROP_FPS, 15)
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    ret, _ = cap.read()
                    if ret:
                        self._cap = cap
                        self.available = True
                        break
                if cap is not None:
                    cap.release()
            except Exception:
                pass
        if not self.available:
            return
        self._running = True
        t = threading.Thread(target=self._loop, daemon=True)
        t.start()

    def _infer_tflite_fomo(self, rgb_96):
        inp_info = self._in_details[0]
        h, w = inp_info["shape"][1], inp_info["shape"][2]
        resized = cv2.resize(rgb_96, (w, h))
        if inp_info["dtype"] == np.float32:
            tensor = (resized.astype(np.float32) / 255.0)[None, ...]
        else:
            tensor = resized.astype(inp_info["dtype"])[None, ...]
        self._interpreter.set_tensor(inp_info["index"], tensor)
        self._interpreter.invoke()
        out = self._interpreter.get_tensor(self._out_details[0]["index"])[0]
        gh, gw, nc = out.shape
        dets = []
        for gy in range(gh):
            for gx in range(gw):
                probs = out[gy, gx]
                if nc > 1:
                    cls_idx = int(np.argmax(probs[1:])) + 1
                    conf = float(probs[cls_idx])
                    if conf >= 0.50:
                        cx = (gx + 0.5) / gw
                        cy = (gy + 0.5) / gh
                        dets.append((cx, cy, f"obj_{cls_idx}", conf, gx, gy, "HIGH" if conf >= 0.72 else ("MID" if conf >= 0.58 else "LOW"), 3 if conf >= 0.72 else (2 if conf >= 0.58 else 1)))
        dets.sort(key=lambda d: d[3], reverse=True)
        return dets[:3]

    def _infer_grid_fomo(self, rgb_96):
        """
        Moving-Only Main-Point FOMO 12x12 Grid Detector:
        - Strictly ignores idle/static objects (requires foreground motion!).
        - For a moving person, locks onto the main focal point (Face/Head or moving Hand)
          using skin + motion + upper-body weighting rather than torso/legs.
        - For any other moving object, locks onto its main motion-energy center.
        """
        gray = cv2.cvtColor(rgb_96, cv2.COLOR_RGB2GRAY)
        gray_blur = cv2.GaussianBlur(gray, (5, 5), 0)
        ycrcb = cv2.cvtColor(rgb_96, cv2.COLOR_RGB2YCrCb)

        if self._bg_gray is None:
            self._bg_gray = gray_blur.astype(np.float32)
            return []

        # Gentle background adaptation so a person who pauses briefly stays locked
        bg_alpha = 0.035 if self._locked_xy is not None else 0.07
        cv2.accumulateWeighted(gray_blur, self._bg_gray, bg_alpha)
        fg_diff = cv2.absdiff(gray_blur, cv2.convertScaleAbs(self._bg_gray))
        fg_mask = (fg_diff > 18).astype(np.float32)

        skin = cv2.inRange(ycrcb, (0, 133, 77), (255, 173, 127)).astype(np.float32) / 255.0

        gx = cv2.Sobel(gray_blur, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(gray_blur, cv2.CV_32F, 0, 1, ksize=3)
        mag = np.clip(cv2.magnitude(gx, gy) / 95.0, 0.0, 1.0)

        cell_fg = cv2.resize(fg_mask, (FOMO_GRID, FOMO_GRID), interpolation=cv2.INTER_AREA)
        cell_skin = cv2.resize(skin, (FOMO_GRID, FOMO_GRID), interpolation=cv2.INTER_AREA)
        cell_edge = cv2.resize(mag * fg_mask, (FOMO_GRID, FOMO_GRID), interpolation=cv2.INTER_AREA)

        # Allow moving cells OR strong skin presence near a locked person
        moving_gate = np.maximum((cell_fg >= 0.12).astype(np.float32),
                                 (cell_skin >= 0.32).astype(np.float32) * 0.65)
        score_grid = np.clip(
            moving_gate * (cell_fg * 0.65 + cell_skin * 0.42 + cell_edge * 0.25),
            0.0, 1.0
        )

        active_mask = (score_grid >= 0.22).astype(np.uint8)
        num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(active_mask, connectivity=8)

        ys_96, xs_96 = np.mgrid[0:FOMO_INPUT_SIZE, 0:FOMO_INPUT_SIZE]
        upper_96 = 1.45 - 0.85 * (ys_96.astype(np.float32) / float(FOMO_INPUT_SIZE - 1))

        dets = []
        for i in range(1, num_labels):
            area = int(stats[i, cv2.CC_STAT_AREA])
            if area < 2:
                continue
            cell_mask = (labels == i)
            conf = float(np.mean(score_grid[cell_mask]))
            skin_avg = float(np.mean(cell_skin[cell_mask]))
            is_person = skin_avg >= 0.18

            # Upsample component mask to 96x96 for sub-cell pixel-accurate centroid
            mask_96 = cv2.resize(cell_mask.astype(np.uint8), (FOMO_INPUT_SIZE, FOMO_INPUT_SIZE),
                                 interpolation=cv2.INTER_NEAREST).astype(np.float32)
            if is_person:
                weights = (0.35 + fg_mask) * (0.4 + 3.0 * skin) * upper_96 * mask_96
                bh_g = int(stats[i, cv2.CC_STAT_HEIGHT])
                bw_g = int(stats[i, cv2.CC_STAT_WIDTH])
                label = "hand" if (area <= 8 and bh_g <= 3 and bw_g <= 4) else "face/head"
            else:
                weights = (fg_mask * (0.6 + 0.4 * mag)) * mask_96
                label = "object"

            w_sum = float(np.sum(weights))
            if w_sum > 1e-5:
                cx_n = (float(np.sum(xs_96 * weights)) / w_sum + 0.5) / FOMO_INPUT_SIZE
                cy_n = (float(np.sum(ys_96 * weights)) / w_sum + 0.5) / FOMO_INPUT_SIZE
            else:
                ys_g, xs_g = np.where(cell_mask)
                cx_n = (float(np.mean(xs_g)) + 0.5) / FOMO_GRID
                cy_n = (float(np.mean(ys_g)) + 0.5) / FOMO_GRID

            cx_g = int(max(0, min(FOMO_GRID - 1, round(cx_n * FOMO_GRID - 0.5))))
            cy_g = int(max(0, min(FOMO_GRID - 1, round(cy_n * FOMO_GRID - 0.5))))

            if is_person and (conf >= 0.40 or area >= 4):
                prio = "HIGH"
                prio_rank = 3
            elif is_person or (conf >= 0.38 and area >= 3):
                prio = "MID"
                prio_rank = 2
            else:
                prio = "LOW"
                prio_rank = 1

            # Target-lock hysteresis: prefer target near previous lock
            lock_bonus = 0.0
            if self._locked_xy is not None:
                dist = math.hypot(cx_n - self._locked_xy[0], cy_n - self._locked_xy[1])
                if dist < 0.28:
                    lock_bonus = (0.28 - dist) * 0.85
            dets.append((cx_n, cy_n, label, min(0.99, conf), cx_g, cy_g, prio, prio_rank, lock_bonus))

        dets.sort(key=lambda d: (d[7], d[3] + d[8]), reverse=True)
        cleaned = [d[:8] for d in dets[:3]]
        if cleaned:
            self._locked_xy = (cleaned[0][0], cleaned[0][1])
            self._locked_ttl = 12
        elif self._locked_ttl > 0:
            self._locked_ttl -= 1
        else:
            self._locked_xy = None
        return cleaned

    def _update_face_skeleton(self, frame, dets, detect=True):
        """Fast, sharp face-mask + 9-point upper-body skeleton estimator.
        detect=False reuses the previous (smoothed) face box - the cascade runs every other frame."""
        if detect and self._face_cascade is not None:
            small = cv2.resize(frame, (160, 120), interpolation=cv2.INTER_AREA)
            gray_s = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            faces = self._face_cascade.detectMultiScale(
                gray_s, scaleFactor=1.18, minNeighbors=4, minSize=(18, 18)
            )
            if len(faces) > 0:
                fx, fy, fw, fh = max(faces, key=lambda r: r[2] * r[3])
                cx_n = (fx + fw * 0.5) / 160.0
                cy_n = (fy + fh * 0.48) / 120.0
                w_n = fw / 160.0
                h_n = fh / 120.0
                if self._smooth_face is None:
                    self._smooth_face = (cx_n, cy_n, w_n, h_n)
                else:
                    sf = self._smooth_face
                    self._smooth_face = (
                        lerp(sf[0], cx_n, 0.45),
                        lerp(sf[1], cy_n, 0.45),
                        lerp(sf[2], w_n, 0.35),
                        lerp(sf[3], h_n, 0.35),
                    )
                self._face_ttl = 6
            elif self._face_ttl > 0:
                self._face_ttl -= 1
            else:
                self._smooth_face = None

        if self._smooth_face is None:
            return None, None

        cx, cy, fw, fh = self._smooth_face
        # Promote face eye-line as primary HIGH target for accurate eye tracking
        eye_y = max(0.02, cy - fh * 0.08)
        gx = int(max(0, min(FOMO_GRID - 1, round(cx * FOMO_GRID - 0.5))))
        gy = int(max(0, min(FOMO_GRID - 1, round(eye_y * FOMO_GRID - 0.5))))
        face_det = (cx, eye_y, "face", 0.92, gx, gy, "HIGH", 3)
        dets.insert(0, face_det)
        del dets[3:]

        # Build 9-point sharp upper-body skeleton anchored to the face
        neck = (cx, min(0.97, cy + fh * 0.64))
        sh_w = fw * 1.18
        sh_y = min(0.97, neck[1] + fh * 0.14)
        sh_l = (max(0.03, neck[0] - sh_w), sh_y)
        sh_r = (min(0.97, neck[0] + sh_w), sh_y)
        hip = (cx, min(0.98, neck[1] + fh * 1.45))

        # Snap wrists to detected moving hands on left/right if present
        hand_l, hand_r = None, None
        for d in dets[1:]:
            if d[2] in ("hand", "object") and d[1] > cy + fh * 0.15:
                if d[0] < cx - fw * 0.45 and hand_l is None:
                    hand_l = (d[0], d[1])
                elif d[0] > cx + fw * 0.45 and hand_r is None:
                    hand_r = (d[0], d[1])

        wr_l = hand_l if hand_l else (max(0.03, sh_l[0] - fw * 0.10), min(0.98, sh_l[1] + fh * 1.10))
        wr_r = hand_r if hand_r else (min(0.97, sh_r[0] + fw * 0.10), min(0.98, sh_r[1] + fh * 1.10))
        el_l = ((sh_l[0] + wr_l[0]) * 0.5 - fw * 0.14, (sh_l[1] + wr_l[1]) * 0.5 + fh * 0.08)
        el_r = ((sh_r[0] + wr_r[0]) * 0.5 + fw * 0.14, (sh_r[1] + wr_r[1]) * 0.5 + fh * 0.08)

        skel = {
            "head": (cx, cy), "neck": neck, "hip": hip,
            "sh_l": sh_l, "sh_r": sh_r,
            "el_l": el_l, "el_r": el_r,
            "wr_l": wr_l, "wr_r": wr_r,
        }
        return self._smooth_face, skel

    def _draw_sharp_overlay(self, vis_bgr, face_box, skel):
        """Draws crisp anti-aliased face mask + body skeleton on 320x240 preview."""
        h, w = vis_bgr.shape[:2]

        def pt(p):
            return (int(round(p[0] * w)), int(round(p[1] * h)))

        if skel is not None:
            bone_col = (140, 255, 110)   # sharp mint-green
            joint_col = (90, 230, 255)   # sharp amber-yellow
            bones = [
                ("head", "neck"), ("neck", "hip"),
                ("sh_l", "neck"), ("neck", "sh_r"),
                ("sh_l", "el_l"), ("el_l", "wr_l"),
                ("sh_r", "el_r"), ("el_r", "wr_r"),
            ]
            for a, b in bones:
                cv2.line(vis_bgr, pt(skel[a]), pt(skel[b]), bone_col, 1, cv2.LINE_AA)
            for k, p in skel.items():
                if k == "head":
                    continue
                cv2.circle(vis_bgr, pt(p), 3, joint_col, -1, cv2.LINE_AA)

        if face_box is not None:
            cx, cy, fw, fh = face_box
            px, py = cx * w, cy * h
            rx, ry = fw * w * 0.48, fh * h * 0.54
            mask_col = (220, 245, 0)     # sharp cyan
            eye_col = (255, 255, 255)

            # Sharp 8-point geometric face mask contour
            pts = np.array([
                [px, py - ry],
                [px + rx * 0.72, py - ry * 0.65],
                [px + rx, py],
                [px + rx * 0.68, py + ry * 0.70],
                [px, py + ry],
                [px - rx * 0.68, py + ry * 0.70],
                [px - rx, py],
                [px - rx * 0.72, py - ry * 0.65],
            ], dtype=np.int32)
            cv2.polylines(vis_bgr, [pts], True, mask_col, 1, cv2.LINE_AA)

            # Eye-line, left/right eye crosshairs, nose bridge, mouth tick
            ey = int(round(py - ry * 0.16))
            ex_l = int(round(px - rx * 0.38))
            ex_r = int(round(px + rx * 0.38))
            cv2.line(vis_bgr, (ex_l - 5, ey), (ex_l + 5, ey), eye_col, 1, cv2.LINE_AA)
            cv2.line(vis_bgr, (ex_l, ey - 3), (ex_l, ey + 3), eye_col, 1, cv2.LINE_AA)
            cv2.line(vis_bgr, (ex_r - 5, ey), (ex_r + 5, ey), eye_col, 1, cv2.LINE_AA)
            cv2.line(vis_bgr, (ex_r, ey - 3), (ex_r, ey + 3), eye_col, 1, cv2.LINE_AA)
            cv2.line(vis_bgr, (int(round(px)), ey), (int(round(px)), int(round(py + ry * 0.20))), mask_col, 1, cv2.LINE_AA)
            my = int(round(py + ry * 0.48))
            mw = int(round(rx * 0.34))
            cv2.line(vis_bgr, (int(round(px)) - mw, my), (int(round(px)) + mw, my), mask_col, 1, cv2.LINE_AA)

    def _loop(self):
        # Mild unsharp clarity kernel for crisp preview
        while self._running and self._cap is not None:
            if not self.enabled:
                time.sleep(0.10)
                continue
            ret, frame = self._cap.read()
            if not ret or frame is None:
                time.sleep(0.06)
                continue

            try:
                frame = cv2.flip(frame, 1)
                # Fixed 96x96 input for FOMO
                rgb_96 = cv2.cvtColor(cv2.resize(frame, (FOMO_INPUT_SIZE, FOMO_INPUT_SIZE)), cv2.COLOR_BGR2RGB)

                if self._interpreter is not None:
                    dets = self._infer_tflite_fomo(rgb_96)
                else:
                    dets = self._infer_grid_fomo(rgb_96)

                face_box, skel = (None, None)
                self._frame_no += 1
                if self.show_skeleton:
                    face_box, skel = self._update_face_skeleton(frame, dets, detect=(self._frame_no % 2 == 1))

                b64_png = None
                if self.preview_wanted:
                    # Optimized 320x240 preview (zero heavy filter2D); only built while the window is visible
                    vis_bgr = frame.copy() if (frame.shape[1] == CAM_VIEW_W and frame.shape[0] == CAM_VIEW_H) else cv2.resize(frame, (CAM_VIEW_W, CAM_VIEW_H), interpolation=cv2.INTER_LINEAR)
                    if self.show_skeleton and (face_box is not None or skel is not None):
                        self._draw_sharp_overlay(vis_bgr, face_box, skel)
                    ok_png, buf_png = cv2.imencode(".png", vis_bgr, [cv2.IMWRITE_PNG_COMPRESSION, 1])
                    b64_png = base64.b64encode(buf_png.tobytes()).decode("ascii") if ok_png else None
            except Exception:
                dets = []
                b64_png = None

            with self._lock:
                self.latest_frame = frame
                self.preview_b64 = b64_png
                self.detections = dets
                if dets:
                    cx_n, cy_n, lbl, conf, _, _, prio, _ = dets[0]
                    raw_x = max(-1.0, min(1.0, (0.5 - cx_n) * 2.0))
                    raw_y = max(-1.0, min(1.0, (0.5 - cy_n) * 2.0))
                    # Natural FOV compression + deadzone so side targets don't over-rotate eyes
                    self.target_x = 0.0 if abs(raw_x) < 0.03 else max(-1.0, min(1.0, (raw_x * 0.68) / (1.0 + 0.20 * abs(raw_x))))
                    self.target_y = 0.0 if abs(raw_y) < 0.03 else max(-1.0, min(1.0, (raw_y * 0.62) / (1.0 + 0.20 * abs(raw_y))))
                    self.best_conf = conf
                    self.best_label = lbl
                else:
                    self.best_conf = 0.0
                    self.best_label = "none"

            time.sleep(0.10 if self.preview_wanted else 0.12)  # ~8-10 FPS is plenty to steer two eyes

    def read_fomo(self):
        with self._lock:
            return (self.target_x, self.target_y, self.best_conf,
                    self.best_label, list(self.detections), self.preview_b64)

    def get_latest_frame(self):
        with self._lock:
            return None if self.latest_frame is None else self.latest_frame.copy()

    def close(self):
        self._running = False
        try:
            if self._cap is not None:
                self._cap.release()
        except Exception:
            pass


@dataclass
class EyeConfig:
    OffsetX: float = 0
    OffsetY: float = 0
    Height: float = 40
    Width: float = 40
    Slope_Top: float = 0.0
    Slope_Bottom: float = 0.0
    Radius_Top: float = 8
    Radius_Bottom: float = 8

    def copy(self) -> "EyeConfig":
        return EyeConfig(
            self.OffsetX, self.OffsetY, self.Height, self.Width,
            self.Slope_Top, self.Slope_Bottom, self.Radius_Top, self.Radius_Bottom
        )


PRESETS = {
    "Normal":       (EyeConfig(0, 0, 42, 38, 0, 0, 17, 15), None, 1.0),
    "Angry":        (EyeConfig(-3, 0, 20, 40, 0.3, 0, 2, 12), None, 0.75),
    "Glee":         (EyeConfig(0, 2, 12, 44, 0, 0, 12, 0), None, 1.00),
    "Happy":        (EyeConfig(0, 1, 24, 40, -0.05, -0.18, 12, 6), None, 1.24),
    "Sad":          (EyeConfig(0, 0, 15, 40, -0.5, 0, 1, 10), None, 1.05),
    "Worried":      (EyeConfig(0, 0, 25, 40, -0.1, 0, 6, 10), EyeConfig(0, 0, 35, 40, -0.2, 0, 6, 10), 1.12),
    "Focused":      (EyeConfig(0, 0, 14, 40, 0.2, 0, 3, 1), None, 0.72),
    "Annoyed":      (EyeConfig(0, 0, 12, 40, 0, 0, 0, 10), EyeConfig(0, 0, 5, 40, 0, 0, 0, 4), 0.85),
    "Surprised":    (EyeConfig(0, 0, 50, 42, 0, 0, 22, 22), None, 1.44),
    "Skeptic":      (EyeConfig(0, 0, 42, 38, 0, 0, 16, 14), EyeConfig(0, -6, 26, 40, 0.3, 0, 1, 10), 0.92),
    "Frustrated":   (EyeConfig(0, -3, 15, 42, 0.35, 0.05, 1, 8), None, 0.78),
    "Unimpressed":  (EyeConfig(4, 0, 13, 44, 0, 0, 0, 4), EyeConfig(4, -2, 22, 44, 0, 0, 0, 8), 0.86),
    "Sleepy":       (EyeConfig(0, -3, 16, 40, -0.45, -0.35, 4, 6), EyeConfig(0, -3, 8, 40, -0.45, -0.35, 3, 4), 0.92),
    "Suspicious":   (EyeConfig(0, 0, 28, 40, 0.08, 0, 8, 4), EyeConfig(0, -2, 13, 40, 0.32, 0, 2, 3), 0.74),
    "Squint":       (EyeConfig(-6, -1, 18, 36, 0.16, -0.10, 4, 5), EyeConfig(2, 0, 15, 30, 0.20, -0.10, 4, 5), 0.70),
    "Furious":      (EyeConfig(-2, 1, 28, 44, 0.58, 0.08, 1, 6), None, 0.60),
    "Scared":       (EyeConfig(-1, 2, 42, 34, -0.28, 0.06, 16, 14), None, 0.66),
    "Awe":          (EyeConfig(2, 0, 38, 44, -0.1, 0.1, 17, 15), None, 1.32),
    "Curious":      (EyeConfig(0, 2, 45, 40, -0.12, 0, 17, 15), EyeConfig(0, -1, 36, 36, 0.08, 0, 14, 12), 1.16),
    "Confused":     (EyeConfig(0, 2, 42, 38, -0.15, 0, 16, 14), EyeConfig(0, -4, 22, 38, 0.28, 0, 2, 10), 0.95),
    "Excited":      (EyeConfig(0, 2, 46, 42, 0, 0, 19, 17), None, 1.32),
    "Thinking":     (EyeConfig(0, 3, 32, 40, 0.1, 0, 6, 8), EyeConfig(0, 1, 28, 40, -0.05, 0, 6, 8), 1.06),
    "Listening":    (EyeConfig(0, 1, 44, 40, 0, 0, 17, 15), None, 1.14),
    "Playful":      (EyeConfig(0, 1, 24, 42, -0.08, 0, 10, 4), None, 1.18),
    "Shy":          (EyeConfig(0, -5, 24, 36, -0.25, 0, 8, 10), None, 1.10),
    "Drowsy":       (EyeConfig(0, -4, 10, 42, -0.35, -0.2, 3, 4), EyeConfig(0, -4, 7, 42, -0.35, -0.2, 2, 3), 0.90),
    "Wink":         (EyeConfig(0, -2, 6, 44, 0, 0, 5, 0), EyeConfig(0, 0, 42, 38, 0, 0, 17, 15), 1.15),
    "Attentive":    (EyeConfig(0, 0, 43, 38, 0.05, 0, 17, 15), None, 0.92),
    "Love":         (EyeConfig(0, 2, 34, 42, -0.15, 0.25, 18, 12), None, 1.28),
    "Adoring":      (EyeConfig(0, 2, 46, 40, -0.20, 0.00, 19, 17), None, 1.35),
    "Bored":        (EyeConfig(0, -2, 18, 42, 0.05, 0.00, 6, 10), None, 0.82),
    "Mischievous":  (EyeConfig(0, 0, 28, 40, 0.38, 0.00, 10, 14), EyeConfig(0, 1, 36, 40, 0.15, 0.00, 14, 15), 1.08),
    "Dizzy":        (EyeConfig(0, 4, 30, 34, -0.25, 0.10, 14, 14), EyeConfig(0, -4, 24, 34, 0.25, -0.10, 12, 12), 0.72),
    "Shocked":      (EyeConfig(0, 1, 50, 42, 0.00, 0.00, 20, 20), None, 0.58),
    "Pleading":     (EyeConfig(0, -1, 44, 38, -0.38, 0.00, 18, 16), None, 1.38),
    "Smug":         (EyeConfig(0, 0, 22, 40, 0.22, 0.10, 8, 12), EyeConfig(0, 0, 26, 40, 0.12, 0.10, 10, 12), 0.95),
    "Embarrassed":  (EyeConfig(0, -4, 16, 36, -0.28, 0.00, 8, 10), None, 0.85),
    "Daydreaming":  (EyeConfig(0, 5, 34, 38, -0.10, 0.00, 16, 14), None, 1.22),
    "Alert":        (EyeConfig(0, 0, 46, 36, 0.08, 0.00, 16, 14), None, 0.85),
    "Startled":     (EyeConfig(0, 3, 48, 38, -0.12, 0.00, 18, 18), EyeConfig(0, 2, 42, 38, -0.05, 0.00, 17, 17), 0.68),
    "Grumpy":       (EyeConfig(0, -3, 18, 42, 0.45, 0.00, 4, 10), None, 0.80),
    "Crying":       (EyeConfig(0, -4, 22, 38, -0.45, 0.15, 10, 12), None, 1.12),
    "Nervous":      (EyeConfig(0, 0, 32, 36, -0.22, 0.00, 14, 14), EyeConfig(0, -1, 28, 36, -0.15, 0.00, 13, 13), 0.70),
    "Proud":        (EyeConfig(0, 3, 34, 40, 0.10, 0.25, 14, 10), None, 1.12),
    "Silly":        (EyeConfig(0, 3, 44, 38, 0.00, 0.00, 18, 16), EyeConfig(0, -2, 24, 40, 0.20, 0.00, 10, 12), 1.20),
    "Cozy":         (EyeConfig(0, -2, 14, 42, 0.00, 0.10, 10, 6), None, 1.05),
    "Eager":        (EyeConfig(0, 2, 45, 41, -0.05, 0.10, 18, 16), None, 1.26),
    "Jealous":      (EyeConfig(4, 0, 20, 40, 0.35, 0.00, 6, 10), EyeConfig(4, 0, 20, 40, 0.25, 0.00, 6, 10), 0.82),
    "Relieved":     (EyeConfig(0, -1, 24, 42, -0.12, 0.12, 12, 10), None, 1.05),
    "Zen":          (EyeConfig(0, -2, 8, 44, 0.00, 0.00, 6, 2), None, 1.00),
}


class EyeSim:
    def __init__(self, mirrored: bool):
        self.mirrored = mirrored
        self.config = EyeConfig()
        self.start_cfg = EyeConfig()
        self.dest_cfg = EyeConfig()
        self.trans_start = 0.0
        self.trans_dur = 0.42

        self.move_origin = [0.0, 0.0, 1.0, 1.0]
        self.move_curr = [0.0, 0.0, 1.0, 1.0]
        self.move_dest = [0.0, 0.0, 1.0, 1.0]
        self.move_vel = [0.0, 0.0, 0.0, 0.0]
        self.move_start = 0.0
        self.move_dur = 0.15
        self.smooth_tracking = False
        self.pursuit_mode = False

        # Transient (effect-driven) height, subtracted when deciding if the pupil is shown
        self.transient_h = 0.0

        # Procedural dynamic overlays (speech sync, living emotions, cute pet quirks)
        self.proc_x = 0.0
        self.proc_y = 0.0
        self.proc_h = 0.0
        self.proc_w = 0.0
        self.proc_slope_t = 0.0
        self.proc_pupil = 1.0

        self.blink_active = False
        self.blink_start = 0.0
        self.blink_t0, self.blink_t1, self.blink_t2 = 0.080, 0.020, 0.130
        self.blink_max = 1.0

        self.base_closure = 0.0
        self.base_start = 0.0
        self.base_target = 0.0
        self.base_anim_start = 0.0
        self.base_anim_dur = 0.3

        self.pupil_gaze_x = 0.0
        self.pupil_gaze_y = 0.0
        self.pupil_target_x = 0.0
        self.pupil_target_y = 0.0
        self.pupil_size = 1.0
        self.pupil_expr_size = 1.0
        self.pupil_override = None
        self.pre_blink = EyeConfig()

    # Pupil micro-saccades are conjugate (both eyes share one drift) and tiny
    _micro = {"next": 0.0, "x": 0.0, "y": 0.0}

    def transition_to(self, preset: EyeConfig, now: float, dur: float = 0.42):
        self.start_cfg = self.config.copy()
        d = preset.copy()
        d.OffsetX = -d.OffsetX if self.mirrored else d.OffsetX
        d.OffsetY = -d.OffsetY
        d.Slope_Top = d.Slope_Top if self.mirrored else -d.Slope_Top
        d.Slope_Bottom = d.Slope_Bottom if self.mirrored else -d.Slope_Bottom
        self.dest_cfg = d
        self.trans_start = now
        self.trans_dur = max(0.02, dur)

    def set_move(self, mx: float, my: float, sx: float, sy: float, now: float, dur: float = 0.15, smooth: bool = False, pursuit: bool = False):
        if pursuit:
            self.pursuit_mode = True
            self.move_dest = [mx, my, sx, sy]
            return
        self.pursuit_mode = False
        if (abs(mx - self.move_dest[0]) < 0.8 and
            abs(my - self.move_dest[1]) < 0.8 and
            abs(sx - self.move_dest[2]) < 0.02 and
            abs(sy - self.move_dest[3]) < 0.02):
            return
        self.smooth_tracking = smooth
        self.move_origin = list(self.move_curr)
        self.move_dest = [mx, my, sx, sy]
        self.move_start = now
        self.move_dur = max(0.02, dur)

    def trigger_blink(self, now: float, kind: str = "normal", max_c: float = None):
        timings = {
            "normal": (0.080, 0.020, 0.130, 1.0),
            "quick":  (0.055, 0.000, 0.095, 1.0),
            "slow":   (0.120, 0.060, 0.200, 1.0),
            "half":   (0.065, 0.000, 0.110, 0.55),
            "sleepy": (0.170, 0.120, 0.260, 0.85),
        }
        self.blink_t0, self.blink_t1, self.blink_t2, mc = timings.get(kind, timings["normal"])
        j = random.uniform(0.88, 1.12)      # +-12% per-blink timing jitter (no two blinks identical)
        self.blink_t0 *= j
        self.blink_t1 *= j
        self.blink_t2 *= j
        self.blink_max = mc if max_c is None else clamp01(max_c)
        self.blink_start = now
        self.blink_active = True

    def set_base_closure(self, target: float, now: float, dur: float = 0.3):
        self.base_start = self.base_closure
        self.base_target = clamp01(target)
        self.base_anim_start = now
        self.base_anim_dur = max(0.01, dur)

    def update(self, now: float, dt: float) -> EyeConfig:
        t = ease_in_out_cubic((now - self.trans_start) / self.trans_dur)
        self.config.OffsetX = lerp(self.start_cfg.OffsetX, self.dest_cfg.OffsetX, t)
        self.config.OffsetY = lerp(self.start_cfg.OffsetY, self.dest_cfg.OffsetY, t)
        self.config.Height = lerp(self.start_cfg.Height, self.dest_cfg.Height, t)
        self.config.Width = lerp(self.start_cfg.Width, self.dest_cfg.Width, t)
        self.config.Slope_Top = lerp(self.start_cfg.Slope_Top, self.dest_cfg.Slope_Top, t)
        self.config.Slope_Bottom = lerp(self.start_cfg.Slope_Bottom, self.dest_cfg.Slope_Bottom, t)
        self.config.Radius_Top = lerp(self.start_cfg.Radius_Top, self.dest_cfg.Radius_Top, t)
        self.config.Radius_Bottom = lerp(self.start_cfg.Radius_Bottom, self.dest_cfg.Radius_Bottom, t)

        prev_my = self.move_curr[1]
        if self.pursuit_mode:
            pa = (11.5 * dt) / (1.0 + 11.5 * dt)
            for i in range(4):
                self.move_curr[i] = lerp(self.move_curr[i], self.move_dest[i], pa)
                self.move_vel[i] = 0.0
        elif self.smooth_tracking:
            raw_m = (now - self.move_start) / self.move_dur
            mt = ease_in_out_sine(raw_m)
            for i in range(4):
                self.move_curr[i] = lerp(self.move_origin[i], self.move_dest[i], mt)
                self.move_vel[i] = 0.0
        else:
            # Saccade: minimum-jerk profile, fixed duration, no overshoot. After it lands the
            # eye is perfectly still (the old spring-damper rang for ~0.4 s after every move).
            mt = ease_saccade((now - self.move_start) / self.move_dur)
            for i in range(4):
                self.move_curr[i] = lerp(self.move_origin[i], self.move_dest[i], mt)
                self.move_vel[i] = 0.0

        # Vertical motion squash & stretch (volume preservation)
        vy = (self.move_curr[1] - prev_my) / max(0.004, dt)
        stretch_h = max(0.0, min(1.8, abs(vy) * 0.03))
        stretch_w = -0.55 * stretch_h

        out = EyeConfig(
            OffsetX=self.config.OffsetX + self.move_curr[0] + self.proc_x,
            OffsetY=self.config.OffsetY - self.move_curr[1] + self.proc_y,
            Width=max(6.0, self.config.Width * self.move_curr[2] + self.proc_w + stretch_w),
            Height=max(2.0, self.config.Height * self.move_curr[3] + self.proc_h + stretch_h),
            Slope_Top=self.config.Slope_Top + (self.proc_slope_t if self.mirrored else -self.proc_slope_t),
            Slope_Bottom=self.config.Slope_Bottom,
            Radius_Top=self.config.Radius_Top,
            Radius_Bottom=self.config.Radius_Bottom,
        )

        # (No idle "breathing": it translated the eyes up/down, with a different period per eye.)
        self.transient_h = self.proc_h + stretch_h

        bc_t = ease_in_out_sine((now - self.base_anim_start) / self.base_anim_dur)
        self.base_closure = lerp(self.base_start, self.base_target, bc_t)

        blink_t = 0.0
        if self.blink_active:
            el = now - self.blink_start
            tot = self.blink_t0 + self.blink_t1 + self.blink_t2
            if el > tot:
                self.blink_active = False
            else:
                if el < self.blink_t0:
                    raw = ease_in_out_sine(el / max(0.001, self.blink_t0))      # close: quick
                elif el < self.blink_t0 + self.blink_t1:
                    raw = 1.0
                else:
                    x = (el - self.blink_t0 - self.blink_t1) / max(0.001, self.blink_t2)
                    raw = 1.0 - (1.0 - (1.0 - clamp01(x)) ** 3)                  # open: ease-out
                blink_t = raw * self.blink_max

        comb = max(self.base_closure, blink_t)
        self.pre_blink = out.copy()          # pupil is placed from the open-eye shape
        if comb > 0.001:
            closed_h = min(2.0, out.Height)
            new_h = out.Height + (closed_h - out.Height) * comb
            lost = out.Height - new_h
            out.OffsetY += 0.30 * lost
            out.Height = new_h
            out.Width += 1.6 * math.sin(math.pi * comb)  # Subtle cartoon blink squash
            out.Slope_Top *= (1.0 - comb * 0.75)
            out.Slope_Bottom *= (1.0 - comb * 0.75)

        m = EyeSim._micro
        if now >= m["next"]:
            if random.randint(0, 99) < 65:
                m["x"] = random.randint(-5, 5) / 100.0
                m["y"] = random.randint(-3, 3) / 100.0
            else:
                m["x"] = 0.0
                m["y"] = 0.0
            m["next"] = now + max(0.35, min(2.4, nm_gamma2(0.88)))

        k_g = 18.0 * dt
        ga = k_g / (1.0 + k_g)
        gx = max(-1.0, min(1.0, self.pupil_target_x + m["x"]))
        gy = max(-1.0, min(1.0, self.pupil_target_y + m["y"]))
        self.pupil_gaze_x = lerp(self.pupil_gaze_x, gx, ga)
        self.pupil_gaze_y = lerp(self.pupil_gaze_y, gy, ga)

        k_s = 8.0 * dt
        sa = k_s / (1.0 + k_s)
        base_p = self.pupil_override if self.pupil_override is not None else self.pupil_expr_size
        s_goal = max(0.55, min(1.55, base_p * self.proc_pupil))
        self.pupil_size = lerp(self.pupil_size, s_goal, sa)

        return out


# ---------------------------------------------------------------------------
# Native PackBits RLE Bitmap Animation Loader & Player (mirrors BitmapPlayer.cpp)
#   Parses all src/animations/frames/anim_*.h headers and decodes LSB-first
#   128x64 XBMP buffers directly into horizontal RLE run segments for oled_canvas.
# ---------------------------------------------------------------------------
BMP_FRAME_BUF_SIZE = (OLED_W * OLED_H) // 8  # 1024 bytes

BITMAP_ALIASES = {
    "wake": "wake_up",
    "s2h": "surprise_to_happy",
    "cry": "crying",
    "laugh": "laughing",
    "dance": "music_dance",
    "music": "music_dance",
    "glitch": "glitch_error",
    "error": "glitch_error",
    "nod": "nod_yes",
    "shake": "shake_no",
    "listen": "listening",
    "think": "thinking",
    "scan": "scanning",
    "wink_l": "wink_left",
    "wink_r": "wink_right",
    "blink": "natural_blink",
    "breathe": "idle_breathing",
    "idle_breath": "idle_breathing",
    "daydreaming": "daydream",
    "saccade": "micro_saccade",
    "track": "eye_tracking",
    "tracking": "eye_tracking",
    "process": "processing",
    "looking": "curious_looking",
}


class BitmapClip:
    """One parsed PackBits RLE bitmap animation sequence from anim_*.h."""

    def __init__(self, name: str, fps: int, loop: bool, frames_rle: list, source_path: str):
        self.name = name
        self.fps = max(1, int(fps))
        self.loop = bool(loop)
        self.frames_rle = frames_rle  # list[bytes]
        self.frame_count = len(frames_rle)
        self.source_path = source_path
        self._spans_cache = [None] * self.frame_count

    @property
    def label(self) -> str:
        return self.name.replace("_", " ").title()

    @property
    def duration_ms(self) -> int:
        if self.frame_count <= 0:
            return 0
        return int(round((self.frame_count / float(self.fps)) * 1000.0))

    @staticmethod
    def decode_packbits(src: bytes, dst_size: int = BMP_FRAME_BUF_SIZE) -> bytearray:
        """Exact mirror of BitmapPlayer::DecodePackBits in src/animations/BitmapPlayer.cpp."""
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
        return dst

    @staticmethod
    def xbmp_to_row_spans(buf: bytearray) -> list:
        """Convert 1024-byte LSB-first 128x64 XBMP buffer to per-row (x0, x1) run segments."""
        row_spans = []
        row_bytes = OLED_W // 8  # 16
        for y in range(OLED_H):
            base = y * row_bytes
            spans = []
            x0 = -1
            for bx in range(row_bytes):
                b = buf[base + bx]
                if b == 0:
                    if x0 != -1:
                        spans.append((x0, bx * 8))
                        x0 = -1
                elif b == 0xFF:
                    if x0 == -1:
                        x0 = bx * 8
                else:
                    x_base = bx * 8
                    for bit in range(8):
                        if b & (1 << bit):
                            if x0 == -1:
                                x0 = x_base + bit
                        elif x0 != -1:
                            spans.append((x0, x_base + bit))
                            x0 = -1
            if x0 != -1:
                spans.append((x0, OLED_W))
            row_spans.append(spans)
        return row_spans

    def get_frame_spans(self, idx: int) -> list:
        if idx < 0 or idx >= self.frame_count:
            return [[] for _ in range(OLED_H)]
        cached = self._spans_cache[idx]
        if cached is None:
            buf = self.decode_packbits(self.frames_rle[idx], BMP_FRAME_BUF_SIZE)
            cached = self.xbmp_to_row_spans(buf)
            self._spans_cache[idx] = cached
        return cached


class BitmapHeaderLoader:
    """Scans and parses all src/animations/frames/anim_*.h headers using regex."""

    _RE_ARRAY = re.compile(
        r"static\s+const\s+uint8_t\s+(\w+)\s*\[\s*\]\s*PROGMEM\s*=\s*\{([^}]*)\}\s*;",
        re.DOTALL,
    )
    _RE_HEX = re.compile(r"0[xX][0-9a-fA-F]{1,2}")
    _RE_DESC = re.compile(r"\{\s*(\w+)\s*,\s*(\d+)\s*\}")
    _RE_SEQ = re.compile(
        r"static\s+const\s+BitmapAnimSeq\s+\w+(?:\s+PROGMEM)?\s*=\s*\{\s*(\w+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(true|false)\s*\}\s*;",
        re.DOTALL,
    )
    _RE_TABLE = re.compile(
        r"static\s+const\s+BitmapFrameDesc\s+(\w+)\s*\[\s*\](?:\s+PROGMEM)?\s*=\s*\{(.*?)\}\s*;",
        re.DOTALL,
    )

    def __init__(self, frames_dir: str = None):
        if frames_dir is None:
            frames_dir = os.path.normpath(
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "animations", "frames")
            )
        self.frames_dir = frames_dir
        self.clips = {}
        self.errors = []
        self.load_all()

    def load_all(self):
        self.clips.clear()
        self.errors.clear()
        if not os.path.isdir(self.frames_dir):
            self.errors.append(f"Frames directory not found: {self.frames_dir}")
            return

        for fname in sorted(os.listdir(self.frames_dir)):
            if not (fname.startswith("anim_") and fname.endswith(".h")):
                continue
            fpath = os.path.join(self.frames_dir, fname)
            clip_name = fname[len("anim_"):-2]
            try:
                clip = self._parse_header(clip_name, fpath)
                self.clips[clip_name] = clip
            except Exception as exc:
                self.errors.append(f"{fname}: {exc}")

    def _parse_header(self, clip_name: str, fpath: str) -> BitmapClip:
        with open(fpath, "r", encoding="utf-8") as fh:
            src = fh.read()

        arrays = {}
        for m in self._RE_ARRAY.finditer(src):
            arr_name = m.group(1)
            raw = bytes(int(h, 16) for h in self._RE_HEX.findall(m.group(2)))
            arrays[arr_name] = raw

        seq_m = self._RE_SEQ.search(src)
        if not seq_m:
            raise ValueError("Missing BitmapAnimSeq declaration")
        table_name, frame_count_s, fps_s, loop_s = seq_m.groups()
        frame_count = int(frame_count_s)
        fps = int(fps_s)
        loop = loop_s == "true"

        table_m = None
        for tm in self._RE_TABLE.finditer(src):
            if tm.group(1) == table_name:
                table_m = tm
                break
        if table_m is None:
            raise ValueError(f"Missing BitmapFrameDesc table '{table_name}'")

        frames_rle = []
        for dm in self._RE_DESC.finditer(table_m.group(2)):
            sym, sz_s = dm.groups()
            sz = int(sz_s)
            if sym not in arrays:
                raise ValueError(f"Missing frame array '{sym}'")
            data = arrays[sym]
            if len(data) != sz:
                raise ValueError(f"Frame '{sym}' size mismatch: got {len(data)} bytes, table says {sz}")
            frames_rle.append(data)

        if len(frames_rle) != frame_count:
            raise ValueError(f"Frame count mismatch: table has {len(frames_rle)}, seq says {frame_count}")

        return BitmapClip(clip_name, fps, loop, frames_rle, fpath)

    def resolve_name(self, name: str):
        """Normalize an animation/emotion name or alias to a canonical loaded clip name, or None."""
        if not name:
            return None
        key = name.strip().lower().replace("-", "_").replace(" ", "_")
        if key.startswith("anim_"):
            key = key[5:]
        if key in self.clips:
            return key
        aliased = BITMAP_ALIASES.get(key)
        if aliased and aliased in self.clips:
            return aliased
        return None

    def get(self, name: str):
        resolved = self.resolve_name(name)
        return self.clips.get(resolved) if resolved else None

    def names(self) -> list:
        return list(self.clips.keys())


class BitmapClipPlayer:
    """Playback state machine mirroring src/animations/BitmapPlayer.cpp with drift-free scheduling."""

    def __init__(self):
        self.clip = None
        self.frame_index = 0
        self.next_frame_t = 0.0
        self._last_advance_t = 0.0
        self._playing = False
        self._loop = False
        self.measured_fps = 0.0
        self.reason = ""

    def play(self, clip: BitmapClip, now: float = None, loop_override=None, reason: str = "") -> bool:
        if clip is None or clip.frame_count == 0:
            self.stop()
            return False
        t_now = time.perf_counter() if now is None else now
        self.clip = clip
        self.frame_index = 0
        self._loop = clip.loop if loop_override is None else bool(loop_override)
        interval = (1.0 / float(clip.fps)) if clip.fps > 0 else 0.0
        self.next_frame_t = t_now + interval
        self._last_advance_t = t_now
        self.measured_fps = float(clip.fps) if clip.fps > 0 else 0.0
        self.reason = reason
        self._playing = True
        return True

    def stop(self):
        self.clip = None
        self.frame_index = 0
        self.next_frame_t = 0.0
        self._last_advance_t = 0.0
        self._playing = False
        self._loop = False
        self.measured_fps = 0.0
        self.reason = ""

    def is_playing(self) -> bool:
        return self._playing and (self.clip is not None)

    def progress_pct(self) -> float:
        if not self.is_playing() or self.clip.frame_count <= 0:
            return 0.0
        return ((self.frame_index + 1) / float(self.clip.frame_count)) * 100.0

    def format_status(self) -> str:
        if not self.is_playing():
            return ""
        clip = self.clip
        loop_txt = "loop" if self._loop else "1-shot"
        pct = int(round(self.progress_pct()))
        info = (
            f"[BMP] {clip.label} "
            f"({self.frame_index + 1}/{clip.frame_count}, {pct}%, "
            f"{self.measured_fps:.1f}fps, {loop_txt})"
        )
        return f"{self.reason} — {info}" if self.reason else info

    def update(self, now: float = None) -> bool:
        if not self.is_playing():
            return False
        if self.clip.frame_count <= 1 or self.clip.fps <= 0:
            return True
        t_now = time.perf_counter() if now is None else now
        interval = 1.0 / float(self.clip.fps)
        if t_now >= self.next_frame_t:
            # Advance along absolute deadline grid (zero cumulative drift).
            # If stalled far behind (e.g. window drag), cap catch-up to avoid burst-skipping.
            behind = t_now - self.next_frame_t
            steps = 1 + int(behind / interval)
            if steps > 4:
                self.next_frame_t = t_now + interval
            else:
                self.next_frame_t += steps * interval

            dt = t_now - self._last_advance_t
            if dt > 1e-4:
                inst_fps = steps / dt
                self.measured_fps = (
                    inst_fps if self.measured_fps <= 0.0
                    else (self.measured_fps * 0.8 + inst_fps * 0.2)
                )
            self._last_advance_t = t_now

            if self._loop:
                self.frame_index = (self.frame_index + steps) % self.clip.frame_count
            else:
                next_idx = self.frame_index + steps
                if next_idx >= self.clip.frame_count:
                    self.frame_index = self.clip.frame_count - 1
                    self._playing = False
                    return False
                self.frame_index = next_idx
        return True

    def get_row_spans(self) -> list:
        if not self.is_playing():
            return [[] for _ in range(OLED_H)]
        return self.clip.get_frame_spans(self.frame_index)



class CameraVisionWindow:
    """Lightweight side-by-side Tk Toplevel window showing FOMO 12x12 Grid Detections."""

    def __init__(self, parent: tk.Tk, mode_name: str):
        self.win = tk.Toplevel(parent)
        self.win.title(f"FOMO Vision ({mode_name} | 320x240 Preview, 96x96 Model)")
        self.win.resizable(False, False)
        self.win.configure(bg="#161a20")
        self.win.geometry(f"+{80 + OLED_W * SCALE + 24}+80")
        self.visible = True

        self.canvas = tk.Canvas(
            self.win, width=CAM_VIEW_W, height=CAM_VIEW_H,
            bg="#0c1016", highlightthickness=0
        )
        self.canvas.pack()

        self.photo = None
        self.img_id = self.canvas.create_image(0, 0, anchor="nw")

        cw = CAM_VIEW_W / FOMO_GRID
        ch = CAM_VIEW_H / FOMO_GRID
        for i in range(1, FOMO_GRID):
            self.canvas.create_line(i * cw, 0, i * cw, CAM_VIEW_H, fill="#1f2d38")
            self.canvas.create_line(0, i * ch, CAM_VIEW_W, i * ch, fill="#1f2d38")

        self.markers = []
        for _ in range(3):
            box = self.canvas.create_rectangle(0, 0, 0, 0, outline="#78ffa0", width=2, state="hidden")
            dot = self.canvas.create_oval(0, 0, 0, 0, fill="#ffe066", outline="#080c10", width=1, state="hidden")
            txt = self.canvas.create_text(0, 0, anchor="nw", fill="#ffe066",
                                          font=("Consolas", 8, "bold"), text="", state="hidden")
            self.markers.append((box, dot, txt))

        self.info_var = tk.StringVar(value=f"{mode_name}: Ready")
        self.info_lbl = tk.Label(
            self.win, textvariable=self.info_var, fg="#8ce6ff", bg="#161a20",
            font=("Consolas", 9, "bold"), anchor="w", padx=6, pady=4
        )
        self.info_lbl.pack(fill="x")

        self.win.protocol("WM_DELETE_WINDOW", self.hide)

    def hide(self):
        self.visible = False
        self.win.withdraw()

    def toggle(self):
        if self.visible:
            self.hide()
        else:
            self.visible = True
            self.win.deiconify()

    def update_view(self, mx, my, conf, label, dets, b64_png):
        if not self.visible:
            return
        try:
            if b64_png is not None:
                self.photo = tk.PhotoImage(data=b64_png, format="PNG")
                self.canvas.itemconfig(self.img_id, image=self.photo)
        except Exception:
            pass

        cw = CAM_VIEW_W / FOMO_GRID
        ch = CAM_VIEW_H / FOMO_GRID

        prio_colors = {"HIGH": "#ff5f6d", "MID": "#4dd0e1", "LOW": "#6c7a89"}
        for i, (box, dot, txt) in enumerate(self.markers):
            if i < len(dets):
                cx_n, cy_n, lbl, dconf, gx, gy, prio, _ = dets[i]
                px = int(cx_n * CAM_VIEW_W)
                py = int(cy_n * CAM_VIEW_H)
                col = prio_colors.get(prio, "#78d2ff")
                w_box = 2 if prio == "HIGH" else 1
                self.canvas.coords(box, gx * cw, gy * ch, (gx + 1) * cw, (gy + 1) * ch)
                self.canvas.itemconfig(box, outline=col, width=w_box, state="normal")
                r_dot = 6 if i == 0 else 4
                self.canvas.coords(dot, px - r_dot, py - r_dot, px + r_dot, py + r_dot)
                self.canvas.itemconfig(dot, fill=col, state="normal")
                self.canvas.coords(txt, max(2, px - 28), max(2, py - 20))
                tag = f"[{prio}] {lbl} {int(dconf*100)}%"
                self.canvas.itemconfig(txt, fill=col, text=tag, state="normal")
            else:
                self.canvas.itemconfig(box, state="hidden")
                self.canvas.itemconfig(dot, state="hidden")
                self.canvas.itemconfig(txt, state="hidden")

        if dets:
            top_prio = dets[0][6]
            dir_str = "RIGHT" if mx < -0.15 else ("LEFT" if mx > 0.15 else "CENTER")
            self.info_var.set(f"Focus [{top_prio}]: {label.upper()} ({len(dets)}/3) -> {dir_str}")
        else:
            self.info_var.set("FOMO: Scanning (0/3 targets)")


class TestPanelWindow:
    """Separate interactive window to test every Emotion, Animation, Blink, and Event one by one."""

    def __init__(self, app: "FaceSimulatorApp"):
        self.app = app
        self.win = tk.Toplevel(app.root)
        self.win.title("Miki Test Panel — 48 Bitmap Animations (24 FPS) & Events")
        self.win.configure(bg="#14181f")
        self.win.protocol("WM_DELETE_WINDOW", self.hide)
        self.visible = True
        self.cycling = None  # None | "emotions" | "animations"
        self.cycle_idx = 0
        self.cycle_after_id = None

        top = tk.Frame(self.win, bg="#1d232b", padx=10, pady=8)
        top.pack(fill="x")

        self.cycle_var = tk.StringVar(value="Select any item below or use Auto-Cycle to test one by one")
        tk.Label(
            top, textvariable=self.cycle_var, fg="#ffd166", bg="#1d232b",
            font=("Consolas", 9, "bold"), anchor="w"
        ).pack(side="left", fill="x", expand=True)

        self.btn_normal = tk.Button(
            top, text="\u25cf Normal", command=self._pick_normal,
            bg="#1f7a4d", fg="white", activebackground="#2f9e66",
            font=("Consolas", 9, "bold"), relief="flat", padx=10
        )
        self.btn_normal.pack(side="right", padx=(4, 0))

        self.auto_sleep_var = tk.BooleanVar(value=True)
        self.chk_sleep = tk.Checkbutton(
            top, text="Auto-sleep", variable=self.auto_sleep_var,
            command=lambda: setattr(self.app, "auto_sleep", bool(self.auto_sleep_var.get())),
            fg="#e6edf3", bg="#1d232b", selectcolor="#14181f", activebackground="#1d232b",
            activeforeground="#ffffff", font=("Consolas", 9)
        )
        self.chk_sleep.pack(side="right", padx=(4, 8))



        self.btn_cyc_anim = tk.Button(
            top, text=f"Cycle {len(self.app.bmp_loader.clips)} [BMP]",
            command=lambda: self.toggle_cycle("animations"),
            bg="#2f855a", fg="white", font=("Consolas", 9, "bold"), relief="flat", padx=8
        )
        self.btn_cyc_anim.pack(side="right", padx=(4, 0))

        body = tk.Frame(self.win, bg="#14181f", padx=10, pady=8)
        body.pack(fill="both", expand=True)

        self.emo_names = []

        # 2. All 48 Bitmap Animations (replaces old procedural animation list)
        self.anim_items = [
            (f"[BMP] {clip.label}", clip.name)
            for clip in self.app.bmp_loader.clips.values()
        ]
        self._section_label(
            body,
            f"Bitmap Animations ({len(self.anim_items)}) — PackBits RLE 128x64 from src/animations/frames/"
        )
        anim_grid = tk.Frame(body, bg="#14181f")
        anim_grid.pack(fill="x", pady=(2, 8))
        for i, (label, aid) in enumerate(self.anim_items):
            tk.Button(
                anim_grid, text=label, width=22,
                command=lambda l=label, a=aid: self._pick_anim(a, l),
                bg="#1f2d27", fg="#9be7a8", activebackground="#2f855a",
                font=("Consolas", 8), relief="flat", pady=3, anchor="w", padx=4
            ).grid(row=i // 6, column=i % 6, padx=2, pady=2, sticky="ew")

        # 3. Blinks, Winks & Hardware/System Events
        self._section_label(body, "Blinks, Winks & System Events (Non-Sensor Triggers)")
        evt_grid = tk.Frame(body, bg="#14181f")
        evt_grid.pack(fill="x", pady=(2, 4))
        evt_items = [
            ("Blink: Normal", lambda: self.app.blink("normal")),
            ("Blink: Quick", lambda: self.app.blink("quick")),
            ("Blink: Slow", lambda: self.app.blink("slow")),
            ("Blink: Half", lambda: self.app.blink("half")),
            ("Blink: Sleepy", lambda: self.app.blink("sleepy")),
            ("Wink Left [BMP]", lambda: self.app.play_anim("wink_left", "Event: Wink Left [BMP]")),
            ("Wink Right [BMP]", lambda: self.app.play_anim("wink_right", "Event: Wink Right [BMP]")),
            ("Pet (Ador)", lambda: self.app.on_pet(None)),
            ("Poke", lambda: self.app.trigger_poke()),
            ("Loud Noise", lambda: self.app.play_anim("shocked", "Event: Loud Noise -> Shocked")),
            ("Low Battery", lambda: self.app.play_anim("sad", "Event: Low Battery -> Sad")),
            ("Compliment", lambda: self.app.play_anim("s2h", "Event: Compliment -> S2H")),
            ("Shy Praise", lambda: self.app.play_anim("shy", "Event: Shy Praise -> Shy")),
            ("Motion", lambda: self.app.play_anim("curious", "Event: Motion -> Curious")),
            ("Confusing", lambda: self.app.play_anim("confused", "Event: Confusing -> Confused")),
            ("Music Bounce", lambda: self.app.toggle_music()),
            ("Speak Cadence", lambda: self.app.toggle_speaking()),
        ]
        for i, (label, fn) in enumerate(evt_items):
            tk.Button(
                evt_grid, text=label, width=15, command=fn,
                bg="#2d2438", fg="#e9d8fd", activebackground="#6b46c1",
                font=("Consolas", 8), relief="flat", pady=3
            ).grid(row=i // 6, column=i % 6, padx=2, pady=2, sticky="ew")

    @staticmethod
    def _section_label(parent, text: str):
        tk.Label(
            parent, text=text, fg="#8ce6ff", bg="#14181f",
            font=("Consolas", 9, "bold"), anchor="w"
        ).pack(fill="x", pady=(4, 2))

    def _pick_normal(self):
        self.stop_cycle()
        self.app.enter_normal()
        self.cycle_var.set("Normal: calm & alive - any event gets a reaction, then back to Normal")

    def _pick_emotion(self, name: str):
        self.stop_cycle()
        if name == "Normal":
            self._pick_normal()
            return
        bmp_key = self.app.bmp_loader.resolve_name(name)
        if bmp_key is not None:
            self.app.follow_cooldown_until = time.perf_counter() + 2.5
            self.app.play_anim(bmp_key, f"Emotion [BMP]: {name} -> {bmp_key}")
            self.cycle_var.set(f"Emotion [BMP 24fps]: {name} ({bmp_key})")
        else:
            self.app.preview_emotion(name)
            self.cycle_var.set(f"Emotion [Procedural]: {name}")

    def _pick_anim(self, aid: str, label: str):
        self.stop_cycle()
        self.app.follow_cooldown_until = time.perf_counter() + 2.5
        self.app.play_anim(aid, f"Test: {label}")
        self.cycle_var.set(f"Animation: {label}")

    def toggle_cycle(self, kind: str):
        if self.cycling == kind:
            self.stop_cycle()
            return
        self.stop_cycle()
        self.cycling = kind
        self.cycle_idx = 0
        self.btn_cyc_anim.config(text="Stop Cycle", bg="#9b2c2c")
        self._step_cycle()

    def stop_cycle(self):
        if self.cycle_after_id is not None:
            try:
                self.win.after_cancel(self.cycle_after_id)
            except Exception:
                pass
            self.cycle_after_id = None
        self.cycling = None
        self.btn_cyc_anim.config(text=f"Cycle {len(self.app.bmp_loader.clips)} [BMP]", bg="#2f855a")

    def _step_cycle(self):
        if self.cycling == "emotions":
            if self.cycle_idx >= len(self.emo_names):
                self.stop_cycle()
                self.app.play_anim("idle", "Emotion Cycle Done -> Idle")
                self.cycle_var.set("Finished cycling all 50 Emotions!")
                return
            name = self.emo_names[self.cycle_idx]
            bmp_key = self.app.bmp_loader.resolve_name(name)
            step_ms = 1500
            if bmp_key is not None:
                clip = self.app.bmp_loader.get(bmp_key)
                if clip is not None:
                    step_ms = max(1200, min(2600, clip.duration_ms + 250))
                self.app.follow_cooldown_until = time.perf_counter() + (step_ms / 1000.0) + 0.4
                self.app.play_anim(bmp_key, f"Cycling Emotion [BMP] {self.cycle_idx + 1}/{len(self.emo_names)}: {name}")
                self.cycle_var.set(f"Cycling [BMP 24fps] {self.cycle_idx + 1}/{len(self.emo_names)}: {name}")
            else:
                self.app.preview_emotion(name)
                self.cycle_var.set(f"Cycling [Procedural] {self.cycle_idx + 1}/{len(self.emo_names)}: {name}")
            self.cycle_idx += 1
            self.cycle_after_id = self.win.after(step_ms, self._step_cycle)
        elif self.cycling == "animations":
            if self.cycle_idx >= len(self.anim_items):
                self.stop_cycle()
                self.app.play_anim("idle", "Bitmap Cycle Done -> Idle")
                self.cycle_var.set(f"Finished cycling all {len(self.anim_items)} [BMP] Animations!")
                return
            label, aid = self.anim_items[self.cycle_idx]
            clip = self.app.bmp_loader.get(aid)
            step_ms = 2000
            if clip is not None:
                step_ms = max(1200, min(2600, clip.duration_ms + 250))
            self.app.follow_cooldown_until = time.perf_counter() + (step_ms / 1000.0) + 0.4
            self.app.play_anim(aid, f"Cycle {self.cycle_idx + 1}/{len(self.anim_items)}: {label}")
            self.cycle_var.set(f"Cycling {self.cycle_idx + 1}/{len(self.anim_items)}: {label}")
            self.cycle_idx += 1
            self.cycle_after_id = self.win.after(step_ms, self._step_cycle)

    def hide(self):
        self.stop_cycle()
        self.win.withdraw()
        self.visible = False

    def toggle(self):
        if self.visible:
            self.hide()
        else:
            self.win.deiconify()
            self.visible = True


class FaceSimulatorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("ESP32-Eyes Live Python Simulator (128x64 OLED)")
        self.root.resizable(False, False)
        self.root.configure(bg="#161a20")
        self.root.geometry("+80+80")

        self.canvas = tk.Canvas(
            root, width=OLED_W * SCALE, height=OLED_H * SCALE,
            bg=BG_HEX, highlightthickness=0
        )
        self.canvas.pack()

        self.rect_pool = [
            self.canvas.create_rectangle(0, 0, 0, 0, fill=FG_HEX, outline="", state="hidden")
            for _ in range(640)
        ]
        self.prev_active_rects = 0
        self._rect_geo = [None] * len(self.rect_pool)   # last coords per pooled rect (skip no-op Tk calls)
        self._last_key = None                           # frame fingerprint (skip identical frames)
        self._last_draw_t = 0.0
        self.frames_drawn = 0
        self.frames_skipped = 0

        self.bmp_loader = BitmapHeaderLoader()
        self.bmp_player = BitmapClipPlayer()

        self.cam = FOMODetector()
        self.ai_hold_until = 0.0
        self.last_vision_ai_t = 0.0
        self.cam_win = CameraVisionWindow(root, self.cam.mode_name) if self.cam.available else None
        self.test_win = None

        self.status_var = tk.StringVar(value="Event: Boot -> Startup")
        self.status_lbl = tk.Label(
            root, textvariable=self.status_var, fg="#8ce6ff", bg="#161a20",
            font=("Consolas", 10, "bold"), anchor="w", padx=10
        )
        self.status_lbl.pack(fill="x", pady=(4, 0))

        self.sensor_var = tk.StringVar(value="")
        self.sensor_lbl = tk.Label(
            root, textvariable=self.sensor_var, fg="#9be7a8", bg="#161a20",
            font=("Consolas", 9), anchor="w", padx=10
        )
        self.sensor_lbl.pack(fill="x")

        help_txt = (
            "1:Startup 2:Idle 3:Listen 4:Think 5:Scan 6:Sleep 7:Wake 8:S2H 9:Curious 0:Confused\n"
            "Q:Excited W:Playful E:Shy R:Suspicious T:Shocked Y:Sad U:Happy I:Surprised\n"
            "G:Yawn J:Nod N:Shake B:DoubleTake L:Charge H:Music K:Cam V:CamWin P:TestPanel Z/X:Wink Space:Blink S:Speak\n"
            "M:Normal (calm + alive, reacts to events, auto-sleep off)"
        )
        self.help_lbl = tk.Label(
            root, text=help_txt, fg="#c3cdd7", bg="#161a20",
            font=("Consolas", 9), justify="left", anchor="w", padx=10, pady=4
        )
        self.help_lbl.pack(fill="x")



        self.left_eye = EyeSim(mirrored=True)
        self.right_eye = EyeSim(mirrored=False)
        self.gaze_x = 0.0
        self.gaze_y = 0.0
        self.speaking = False
        self.music_mode = False
        self.was_following_high = False
        self.pre_sleep_yawned = False
        self.anim = "startup"
        self.step = 0
        self.step_end = 0.0
        self.next_look = 0.0
        self.next_blink = 0.0
        self.next_sub = 0.0
        self.auto_sleep = True
        self.gaze = GazeEngine(self)
        self.blinker = BlinkEngine(self)
        self.next_joy = time.perf_counter() + 3.0
        self.joy_start = -99.0
        self.last_t = time.perf_counter()
        self.last_interaction = self.last_t
        self.poke_count = 0
        self.last_poke = 0.0
        self.pet_count = 0
        self.drag_moved = False
        self.down_pos = (0, 0)
        self.mic_listening = False
        self.last_voice_t = 0.0
        self.last_loud_t = 0.0
        self.last_cam_notice_t = 0.0
        self.last_cam_look_t = 0.0
        self.follow_hold_until = 0.0
        self.follow_cooldown_until = 0.0
        self.follow_target_x = 0.0
        self.follow_target_y = 0.0
        self.next_follow_glance = 0.0
        self.last_cam_ui_t = 0.0
        self.next_pet_quirk = time.perf_counter() + 4.5
        self.next_dream_twitch = time.perf_counter() + 3.0
        self.speak_smooth_amp = 0.0
        self.speak_smooth_pitch = 0.5
        self.speak_last_onset_t = 0.0
        self.speak_pause_blink_t = 0.0

        # bind_all ensures keyboard animations ALWAYS react even if CameraVisionWindow has focus
        self.root.bind_all("<KeyPress>", self.on_key)
        self.canvas.bind("<ButtonPress-1>", self.on_left_down)
        self.canvas.bind("<B1-Motion>", self.on_left_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_left_up)
        self.canvas.bind("<ButtonPress-3>", self.on_pet)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.test_win = TestPanelWindow(self)
        self.play_anim("startup", "Boot -> Startup")
        self.tick()

    def on_close(self):
        self.cam.close()
        self.root.destroy()

    def preview_emotion(self, name: str):
        bmp_key = self.bmp_loader.resolve_name(name) if hasattr(self, "bmp_loader") else None
        if bmp_key is not None:
            self.play_anim(bmp_key, f"Emotion [BMP]: {name}")
            return

        if name == "Normal":
            self.enter_normal()
            return
        self.bmp_player.stop()
        self._last_key = None
        now = time.perf_counter()
        self.last_interaction = now
        self.follow_cooldown_until = now + 3.0
        self.anim = f"emo:{name}"
        self.left_eye.set_base_closure(0.0, now, 0.24)
        self.right_eye.set_base_closure(0.0, now, 0.24)
        self.set_expression(name, 0.34)
        hx, hy = EMO_HOME.get(name.lower(), (0.0, 0.0))
        self.look_at(hx, hy, 0.20)
        bmp_tag = " [BMP clip available]" if self.bmp_loader.resolve_name(name) is not None else " [procedural]"
        self.status_var.set(f"Preview Emotion: {name}{bmp_tag}")

    def enter_normal(self, reason: str = "Normal mode: calm & alive, reacts to events, auto-sleep OFF"):
        """Neutral face with autonomous gaze / blink / micro-saccades. Any event interrupts it with a
        reaction, after which the pet settles back here (every reaction ends in idle)."""
        self.auto_sleep = False
        if self.test_win is not None:
            try:
                self.test_win.auto_sleep_var.set(False)
            except Exception:
                pass
        self.pre_sleep_yawned = False
        self.play_anim("idle", reason)

    def blink_allowed(self, now: float = None) -> bool:
        if self.bmp_player.is_playing():
            return False
        if self.anim != "idle":
            return False
        t_now = time.perf_counter() if now is None else now
        if self.blinker.is_suppressed(t_now):
            return False
        return True

    def apply_emotion_profile(self, name: str):
        """Gaze/blink personality of an emotion: where the eyes rest, how lively, how they blink."""
        n = (name or "Normal").lower()
        self.gaze.activity = 0.4 if n in EMO_SUBDUED else 1.0
        self.gaze.set_home(*EMO_HOME.get(n, (0.0, 0.0)))
        kind = "normal"
        for k, group in EMO_BLINK.items():
            if n in group:
                kind = k
                break
        scale = 1.4 if n in ("sleepy", "drowsy", "zen", "cozy") else (0.6 if n in ("nervous", "scared", "worried", "startled") else 1.0)
        self.blinker.set_profile(kind, scale)

    def play_wink(self, side: str):
        now = time.perf_counter()
        self.last_interaction = now
        if side == "left":
            self.left_eye.trigger_blink(now, "normal", 1.0)
            self.status_var.set("Event: Wink Left")
        else:
            self.right_eye.trigger_blink(now, "normal", 1.0)
            self.status_var.set("Event: Wink Right")

    def trigger_poke(self):
        self.on_left_up(None)

    def toggle_music(self):
        self.last_interaction = time.perf_counter()
        self.music_mode = not self.music_mode
        self.status_var.set(f"Event: Music Bounce {'ON' if self.music_mode else 'OFF'}")

    def toggle_speaking(self):
        self.last_interaction = time.perf_counter()
        self.speaking = not self.speaking
        self.status_var.set(f"Event: Speak Cadence {'ON' if self.speaking else 'OFF'}")

    def set_expression(self, name: str, dur: float = 0.42):
        now = time.perf_counter()
        r_cfg, l_cfg, p_size = PRESETS[name]
        if l_cfg is None:
            l_cfg = r_cfg
        self.right_eye.transition_to(r_cfg, now, dur)
        self.left_eye.transition_to(l_cfg, now, dur)
        self.right_eye.pupil_expr_size = p_size
        self.left_eye.pupil_expr_size = p_size
        self.apply_emotion_profile(name)

    def look_at(self, x: float, y: float, dur: float = 0.18, smooth: bool = False, pursuit: bool = False):
        """Scripted look (animations, tracking, keys). Restarts the autonomous gaze cycle."""
        now = time.perf_counter()
        x = max(-1.0, min(1.0, x))
        y = max(-1.0, min(1.0, y))
        if pursuit:
            self.gaze.base_x, self.gaze.base_y = x, y
            self.gaze.away = False
            self.gaze.next_t = now + 1.5
        else:
            self.gaze.on_scripted(x, y, now)
        self._apply_look(x, y, dur, smooth, pursuit)

    def _apply_look(self, x: float, y: float, dur: float = 0.18, smooth: bool = False, pursuit: bool = False):
        now = time.perf_counter()
        self.gaze_x = max(-1.0, min(1.0, x))
        self.gaze_y = max(-1.0, min(1.0, y))
        mx = -14.5 * self.gaze_x
        my = 9.5 * self.gaze_y
        sy_y = 1.0 - abs(self.gaze_y) * 0.18
        self.right_eye.set_move(mx, my, 1.0, (1.0 - self.gaze_x * 0.08) * sy_y, now, dur, smooth, pursuit)
        self.left_eye.set_move(mx, my, 1.0, (1.0 + self.gaze_x * 0.08) * sy_y, now, dur, smooth, pursuit)
        self.right_eye.pupil_target_x = self.gaze_x
        self.right_eye.pupil_target_y = self.gaze_y
        self.left_eye.pupil_target_x = self.gaze_x
        self.left_eye.pupil_target_y = self.gaze_y

    def blink(self, kind: str = "normal", force: bool = True):
        now = time.perf_counter()
        if not force and not self.blink_allowed(now):
            return
        if self.bmp_player.is_playing():
            return
        self.left_eye.trigger_blink(now, kind)
        self.right_eye.trigger_blink(now, kind)

    def play_anim(self, name: str, reason: str = ""):
        now = time.perf_counter()
        if name != "sleep":
            self.last_interaction = now
        self.step = 0

        clip = self.bmp_loader.get(name)
        if clip is not None:
            self.blinker.cancel_pending(now)
            self.left_eye.blink_active = False
            self.right_eye.blink_active = False
            self.anim = clip.name
            self.bmp_player.play(clip, now, reason=reason)
            self._last_key = None
            self.status_var.set(self.bmp_player.format_status())
            return

        was_non_idle = self.bmp_player.is_playing() or (self.anim != "idle")
        self.bmp_player.stop()
        self._last_key = None
        self.anim = name
        if name == "idle" and was_non_idle:
            # Strict 2.0s grace period before spontaneous blink resumes in Normal mode.
            self.left_eye.blink_active = False
            self.right_eye.blink_active = False
            self.blinker.suppress_for(now, 2.0)
        elif name != "idle":
            self.blinker.cancel_pending(now)
            self.left_eye.blink_active = False
            self.right_eye.blink_active = False
        if name not in ("sleep", "startup", "charging"):
            self.left_eye.set_base_closure(0.0, now, 0.26)
            self.right_eye.set_base_closure(0.0, now, 0.26)

        if name == "idle":
            self.set_expression("Normal")
            self.look_at(0.0, 0.0, 0.24)
        elif name in ("annoyed", "angry"):
            self.set_expression("Angry" if name == "angry" else "Annoyed", 0.28)
            self.look_at(0.0, 0.0, 0.14)
            self.step_end = now + 1.40

        if reason:
            self.status_var.set(f"Event: {reason}")

    def update_sensors(self, now: float):
        cam_txt = "FOMO: Not Found"
        if self.cam.available:
            self.cam.preview_wanted = bool(self.cam_win is not None and self.cam_win.visible)
            if self.cam.enabled:
                mx, my, conf, label, dets, b64_png = self.cam.read_fomo()
                cam_txt = f"{self.cam.mode_name}: {label} ({int(conf*100)}%)"
                if self.cam_win is not None and (now - self.last_cam_ui_t) >= 0.095:
                    self.last_cam_ui_t = now
                    self.cam_win.update_view(mx, my, conf, label, dets, b64_png)

                if now >= self.follow_cooldown_until:
                    top_prio = dets[0][6] if dets else "LOW"
                    should_track = bool(dets) and (top_prio in ("HIGH", "MID"))
                    if should_track and self.anim in ("idle", "listen", "curious", "searching"):
                        self.last_interaction = now
                        self.pre_sleep_yawned = False
                        was_new_high = (not self.was_following_high) and (top_prio == "HIGH") and (abs(mx) > 0.35)
                        self.was_following_high = (top_prio == "HIGH")
                        diff = abs(mx - self.follow_target_x) + abs(my - self.follow_target_y)
                        alpha = 0.35 if diff > 0.25 else 0.18
                        self.follow_target_x = lerp(self.follow_target_x, mx, alpha)
                        self.follow_target_y = lerp(self.follow_target_y, my, alpha)
                        self.follow_hold_until = now + 2.4
                        if was_new_high and (now - self.last_cam_notice_t) > 6.0:
                            self.last_cam_notice_t = now
                            self.play_anim("double_take", f"FOMO [{top_prio}]: {label} -> Double-Take!")
                        else:
                            if self.anim != "idle":
                                self.play_anim("idle")
                            self.look_at(self.follow_target_x, self.follow_target_y, 0.14, smooth=False, pursuit=True)
                            self.status_var.set(f"FOMO [{top_prio}]: {label} -> Tracking")
                    elif (not should_track) and (self.follow_hold_until > 0.0) and (now > self.follow_hold_until):
                        self.follow_hold_until = 0.0
                        self.was_following_high = False
                        if self.anim == "idle":
                            self.play_anim("searching", "Target Lost -> Searching...")
            else:
                cam_txt = "FOMO: OFF"
        self.sensor_var.set(cam_txt)

    def update_anim(self, now: float):
        a = self.anim

        if a == "idle" and not self.speaking and not self.music_mode and self.auto_sleep:
            idle_sec = now - self.last_interaction
            if idle_sec >= (INACTIVITY_SLEEP_SEC - 6.0) and not self.pre_sleep_yawned:
                self.pre_sleep_yawned = True
                self.play_anim("yawn", "Getting Sleepy -> Yawn!")
                return
            if idle_sec >= INACTIVITY_SLEEP_SEC:
                self.play_anim("sleep", "Inactivity Timeout -> Sleep Mode")
                return

        if a == "startup" and now >= self.step_end:
            if self.step == 0:
                self.left_eye.set_base_closure(0.0, now, 0.65)
                self.right_eye.set_base_closure(0.0, now, 0.65)
                self.step, self.step_end = 1, now + 0.75
            elif self.step == 1:
                self.look_at(0.65, 0.1, 0.22)
                self.step, self.step_end = 2, now + 0.55
            elif self.step == 2:
                self.look_at(-0.65, 0.1, 0.26)
                self.step, self.step_end = 3, now + 0.55
            elif self.step == 3:
                self.look_at(0.0, 0.0, 0.20)
                self.blink("normal")
                self.step, self.step_end = 4, now + 0.40
            else:
                self.play_anim("idle", "Idle (Living Baseline)")
        elif a == "sleep":
            if self.step == 0 and now >= self.step_end:
                self.left_eye.set_base_closure(0.92, now, 0.90)
                self.right_eye.set_base_closure(0.92, now, 0.90)
                self.step, self.next_sub = 1, now + random.uniform(2.6, 5.0)
            elif self.step == 1 and now >= self.next_sub:
                self.left_eye.set_base_closure(0.76, now, 0.34)
                self.right_eye.set_base_closure(0.76, now, 0.34)
                self.step, self.step_end = 2, now + 0.48
            elif self.step == 2 and now >= self.step_end:
                self.left_eye.set_base_closure(0.93, now, 0.55)
                self.right_eye.set_base_closure(0.93, now, 0.55)
                self.step, self.next_sub = 1, now + random.uniform(3.0, 6.0)
            if now >= self.next_dream_twitch:
                # Cute dreaming REM micro-drift under closed lids
                self.look_at(random.uniform(-0.28, 0.28), random.uniform(-0.35, -0.15), 0.16, smooth=True)
                self.next_dream_twitch = now + random.uniform(2.8, 5.4)
        elif a == "wake" and now >= self.step_end:
            if self.step == 0:
                self.set_expression("Normal")
                self.left_eye.set_base_closure(0.0, now, 0.55)
                self.right_eye.set_base_closure(0.0, now, 0.55)
                self.look_at(0.0, 0.0, 0.26)
                self.step, self.step_end = 1, now + 0.65
            elif self.step == 1:
                self.blink("slow")
                self.step, self.step_end = 2, now + 0.45
            else:
                self.play_anim("idle", "Awake -> Idle")
        elif a == "listen" and now >= self.next_sub:
            self.look_at(random.uniform(-0.08, 0.08), 0.05 + random.uniform(-0.05, 0.07), 0.18)
            self.next_sub = now + random.uniform(0.65, 1.45)
        elif a == "think" and now >= self.next_sub:
            gx = random.choice([-1, 1]) * random.uniform(0.20, 0.55)
            gy = random.uniform(0.45, 0.78)
            self.look_at(gx, gy, 0.24)
            self.next_sub = now + random.uniform(0.75, 1.45)
        elif a == "scan" and now >= self.step_end:
            if self.step == 0:
                self.look_at(-0.85, 0.0, 0.38)
                self.step, self.step_end = 1, now + 0.75
            elif self.step == 1:
                self.look_at(0.0, -0.15, 0.22)
                self.step, self.step_end = 2, now + 0.45
            elif self.step == 2:
                self.look_at(0.65, 0.25, 0.26)
                self.step, self.step_end = 3, now + 0.55
            else:
                self.play_anim("idle", "Scan Complete -> Idle")
        elif a == "s2h" and now >= self.step_end:
            if self.step == 0:
                self.set_expression("Happy", 0.30)
                self.look_at(0.0, 0.0, 0.20)
                self.step, self.step_end = 1, now + 0.90
            elif self.step == 1:
                self.blink("normal")
                self.step, self.step_end = 2, now + 0.35
            else:
                self.play_anim("idle", "Idle")
        elif a == "excited" and now >= self.step_end:
            if self.step == 0:
                self.look_at(0.35, 0.25, 0.12)
                self.step, self.step_end = 1, now + 0.38
            elif self.step == 1:
                self.look_at(-0.35, 0.25, 0.12)
                self.blink("quick")
                self.step, self.step_end = 2, now + 0.48
            else:
                self.play_anim("idle", "Idle")
        elif a == "playful" and now >= self.step_end:
            if self.step == 0:
                self.right_eye.trigger_blink(now, "quick", 1.0)
                self.left_eye.trigger_blink(now, "half", 0.22)
                self.look_at(-0.35, 0.15, 0.16)
                self.step, self.step_end = 1, now + 0.60
            else:
                self.play_anim("idle", "Idle")
        elif a in ("curious", "confused", "shy", "suspicious") and now >= self.step_end:
            if self.step == 0:
                if a == "curious":
                    self.look_at(-0.40, 0.25, 0.22)
                elif a == "confused":
                    self.look_at(0.45, -0.05, 0.22)
                elif a == "shy":
                    self.look_at(0.55, -0.55, 0.24)
                elif a == "suspicious":
                    self.look_at(0.75, 0.0, 0.26)
                self.step, self.step_end = 1, now + 0.85
            else:
                self.play_anim("idle", "Idle")
        elif a == "yawn" and now >= self.step_end:
            if self.step == 0:
                self.left_eye.set_base_closure(0.92, now, 0.50)
                self.right_eye.set_base_closure(0.92, now, 0.50)
                self.step, self.step_end = 1, now + 0.95
            elif self.step == 1:
                self.set_expression("Normal")
                self.left_eye.set_base_closure(0.0, now, 0.55)
                self.right_eye.set_base_closure(0.0, now, 0.55)
                self.look_at(0.0, 0.0, 0.30)
                self.step, self.step_end = 2, now + 0.60
            elif self.step == 2:
                self.blink("slow")
                self.step, self.step_end = 3, now + 0.40
            else:
                self.play_anim("idle", "Idle")
        elif a == "nod" and now >= self.step_end:
            if self.step == 0:
                self.look_at(0.0, -0.45, 0.12); self.step, self.step_end = 1, now + 0.18
            elif self.step == 1:
                self.look_at(0.0, 0.40, 0.12); self.step, self.step_end = 2, now + 0.18
            elif self.step == 2:
                self.look_at(0.0, -0.35, 0.12); self.step, self.step_end = 3, now + 0.18
            else:
                self.play_anim("idle", "Idle")
        elif a == "shake" and now >= self.step_end:
            if self.step == 0:
                self.look_at(-0.55, 0.0, 0.12); self.step, self.step_end = 1, now + 0.18
            elif self.step == 1:
                self.look_at(0.50, 0.0, 0.12); self.step, self.step_end = 2, now + 0.18
            elif self.step == 2:
                self.look_at(-0.40, 0.0, 0.12); self.step, self.step_end = 3, now + 0.18
            else:
                self.play_anim("idle", "Idle")
        elif a == "double_take" and now >= self.step_end:
            if self.step == 0:
                self.set_expression("Curious", 0.25)
                self.blink("quick")
                self.step, self.step_end = 1, now + 0.90
            else:
                self.play_anim("idle", "Idle")
        elif a == "searching" and now >= self.step_end:
            if self.step == 0:
                self.look_at(max(-1.0, min(1.0, self.follow_target_x - 0.30)), self.follow_target_y + 0.10, 0.24)
                self.step, self.step_end = 1, now + 0.65
            elif self.step == 1:
                self.look_at(max(-1.0, min(1.0, self.follow_target_x + 0.30)), self.follow_target_y - 0.05, 0.26)
                self.step, self.step_end = 2, now + 0.65
            else:
                self.play_anim("idle", "Search Ended -> Idle")
        elif a in ("shocked", "sad", "happy", "surprised", "annoyed", "angry") and now >= self.step_end:
            self.play_anim("idle", "Idle")

        # Alive layers (idle "Normal" and emotion previews): the eyes rest, glance, blink.
        # Nothing here oscillates - between saccades the eye body is perfectly still.
        if self.anim == "idle" or self.anim.startswith("emo:"):
            if now >= self.follow_hold_until:
                self.gaze.update(now)
        if self.blink_allowed(now):
            self.blinker.update(now)
        else:
            self.blinker.cancel_pending(now)

        # Reset procedural targets each frame and blend smoothly
        l_py = l_ph = l_pw = l_ps = 0.0
        r_py = r_ph = r_pw = r_ps = 0.0
        l_pp = r_pp = 1.0

        # Emotion secondary motion. Nothing oscillates continuously and nothing moves the two eyes in
        # opposite vertical directions: only pupil size differs per mood, and joyful moods make an
        # occasional single, symmetric "hop" (both eyes together) every few seconds.
        cur_emo = self.anim.split(":", 1)[1] if self.anim.startswith("emo:") else self.anim
        emo_l = (cur_emo or "").lower()
        if self.anim not in ("sleep", "startup"):
            if emo_l in JOY_EMOS:
                l_pp = r_pp = 1.08
                if now >= self.next_joy:
                    self.joy_start = now
                    self.next_joy = now + random.uniform(5.5, 10.0)
                u = (now - self.joy_start) / 0.9
                if 0.0 <= u < 1.0:
                    hop = abs(math.sin(2.0 * math.pi * u))
                    l_py -= 1.8 * hop; r_py -= 1.8 * hop
                    l_ph += 1.0 * hop; r_ph += 1.0 * hop
            elif emo_l in ("shy", "embarrassed", "pleading"):
                l_pp = r_pp = 0.92
            elif emo_l in ("angry", "annoyed", "furious", "grumpy", "jealous", "nervous", "dizzy"):
                l_pp = r_pp = 0.84

        # Dynamic & Procedural Speech-Synced Choreography
        t_active, t_amp, t_pitch, t_onset, t_emo = (False, 0.0, 0.5, False, self.anim)
        if not t_active and self.speaking and self.anim not in ("sleep", "startup"):
            # Fallback organic cadence when manually toggled via 'S' key
            t_active = True
            t_amp = 0.45 + 0.45 * max(0.0, math.sin(now * 11.0) * math.cos(now * 4.3))
            t_pitch = 0.5 + 0.35 * math.sin(now * 5.7)
            t_onset = (int(now * 6.0) != int((now - 0.042) * 6.0))
            t_emo = cur_emo

        if t_active and self.anim not in ("sleep", "startup"):
            self.speak_smooth_amp = lerp(self.speak_smooth_amp, t_amp, 0.48)
            self.speak_smooth_pitch = lerp(self.speak_smooth_pitch, t_pitch, 0.38)
            amp = self.speak_smooth_amp
            pitch = self.speak_smooth_pitch

            # Emotion-aware 3-phase speech choreography (synced with AnimationManager.cpp)
            e_sp = (t_emo or "Normal").lower()
            joyful = e_sp in ("happy", "excited", "glee", "playful", "eager")
            stern = e_sp in ("angry", "furious", "frustrated", "jealous")
            calm = e_sp in ("sad", "worried", "sleepy", "shy", "cozy", "zen", "crying")
            curious = e_sp in ("curious", "confused", "skeptic", "smug", "mischievous")

            if joyful:
                energy, brow_bias = 1.32, -0.06
            elif stern:
                energy, brow_bias = 1.08, 0.14
            elif calm:
                energy, brow_bias = 0.62, 0.04
            else:
                energy, brow_bias = 1.0, 0.0

            # Phase 1: Syllable onset sparkle & micro brow lift
            if t_onset:
                self.speak_last_onset_t = now
            onset_boost = max(0.0, 1.0 - (now - self.speak_last_onset_t) / 0.12)
            l_pp *= (1.0 + (0.20 if joyful else 0.14) * onset_boost)
            r_pp *= (1.0 + (0.20 if joyful else 0.14) * onset_boost)

            # Phase 2: Cadence-synced symmetric posture (zero opposite-phase vertical seesaw)
            pitch_lift = -(pitch - 0.5) * (2.8 if joyful else 1.8)
            bounce_y = -amp * 2.2 * energy
            stretch_h = (amp * 2.8 - 0.35) * energy
            squash_w = -amp * 0.9 * energy
            slope_t = brow_bias + (pitch - 0.5) * 0.10 - 0.05 * onset_boost

            l_py += bounce_y + pitch_lift
            r_py += bounce_y + pitch_lift
            l_ph += stretch_h; r_ph += stretch_h
            l_pw += squash_w; r_pw += squash_w
            if curious:
                # Subtle asymmetric brow curiosity while keeping eyes vertically aligned
                asym_s = 0.09 * math.sin(now * 2.8)
                l_ps += slope_t - asym_s
                r_ps += slope_t + asym_s
            else:
                l_ps += slope_t
                r_ps += slope_t

            # Phase 3: Conversational blink during inter-phrase pauses
            if amp < 0.08 and (now - self.speak_pause_blink_t) > 1.65:
                self.speak_pause_blink_t = now
                self.blink("slow" if calm else "quick")
        else:
            self.speak_smooth_amp = lerp(self.speak_smooth_amp, 0.0, 0.25)

        if self.music_mode and self.anim not in ("sleep", "startup"):
            # symmetric beat: both eyes pulse together
            if int(now * 4) % 2 == 0:
                l_py -= 1.6; r_py -= 1.6
                l_ph += 3.0; r_ph += 3.0

        for eye, py, ph, pw, ps, pp in (
            (self.left_eye, l_py, l_ph, l_pw, l_ps, l_pp),
            (self.right_eye, r_py, r_ph, r_pw, r_ps, r_pp),
        ):
            eye.proc_y = lerp(eye.proc_y, py, 0.42)
            eye.proc_h = lerp(eye.proc_h, ph, 0.42)
            eye.proc_w = lerp(eye.proc_w, pw, 0.42)
            eye.proc_slope_t = lerp(eye.proc_slope_t, ps, 0.35)
            eye.proc_pupil = lerp(eye.proc_pupil, pp, 0.40)

    def compute_eye_spans(self, cx: int, cy: int, cfg: EyeConfig, eye: EyeSim, row_spans):
        """Column-scanline renderer, identical algorithm to the firmware EyeDrawer.h:
        float geometry, pixel-centre sampling, one span per column, sub-pixel pupil."""
        if cfg.Width < 1.0 or cfg.Height < 1.0:
            return
        ex = cx + cfg.OffsetX
        ey = cy + cfg.OffsetY
        d_top = cfg.Height * cfg.Slope_Top * 0.5
        d_bot = cfg.Height * cfg.Slope_Bottom * 0.5
        left = ex - cfg.Width * 0.5
        right = ex + cfg.Width * 0.5
        y_tl = ey - cfg.Height * 0.5 - d_top
        y_tr = ey - cfg.Height * 0.5 + d_top
        y_bl = ey + cfg.Height * 0.5 - d_bot
        y_br = ey + cfg.Height * 0.5 + d_bot
        h_avg = 0.5 * ((y_bl - y_tl) + (y_br - y_tr))
        if h_avg < 1.0:
            return
        rt = max(0.0, cfg.Radius_Top)
        rb = max(0.0, cfg.Radius_Bottom)
        if rt + rb > h_avg:
            k = h_avg / (rt + rb)
            rt *= k
            rb *= k
        hw = cfg.Width * 0.5
        rt = min(rt, hw)
        rb = min(rb, hw)

        def arc(r, dx):
            v = r * r - dx * dx
            return math.sqrt(v) if v > 0 else 0.0

        def top_edge(x):
            line = y_tl + (y_tr - y_tl) * ((x - left) / (right - left))
            cl, cr = left + rt, right - rt
            if rt > 0 and x < cl:
                return line + (rt - arc(rt, cl - x))
            if rt > 0 and x > cr:
                return line + (rt - arc(rt, x - cr))
            return line

        def bot_edge(x):
            line = y_bl + (y_br - y_bl) * ((x - left) / (right - left))
            cl, cr = left + rb, right - rb
            if rb > 0 and x < cl:
                return line - (rb - arc(rb, cl - x))
            if rb > 0 and x > cr:
                return line - (rb - arc(rb, x - cr))
            return line

        rows = {}
        col_span = {}
        for x in range(int(math.floor(left)), int(math.ceil(right))):
            xc = x + 0.5
            if xc < left or xc > right or x < 0 or x >= OLED_W:
                continue
            top = int(math.ceil(top_edge(xc) - 0.5))
            bot = int(math.ceil(bot_edge(xc) - 0.5))
            if bot <= top:
                continue
            col_span[x] = (top, bot)
            for y in range(max(0, top), min(OLED_H, bot)):
                row = rows.get(y)
                if row is None:
                    row = rows[y] = bytearray(OLED_W)
                row[x] = 1

        # ---- pupil: placed from the pre-blink shape, covered by the lid ----
        b = eye.pre_blink
        if b.Width >= 14.0:
            ecx = cx + b.OffsetX
            ecy = cy + b.OffsetY
            lft = ecx - b.Width * 0.5
            dt_ = b.Height * b.Slope_Top * 0.5
            db_ = b.Height * b.Slope_Bottom * 0.5
            tl = ecy - b.Height * 0.5 - dt_
            tr = ecy - b.Height * 0.5 + dt_
            bl = ecy + b.Height * 0.5 - db_
            br = ecy + b.Height * 0.5 + db_
            eff_h = 0.5 * ((bl + br) - (tl + tr))
            # The pupil never POPS in or out: it grows continuously with the emotion's own eye height
            # (transient pulses / speech stretch are subtracted) - identical to firmware EyeDrawer.h.
            ramp = clamp01(((eff_h - eye.transient_h) - 10.0) * 0.5)
            if ramp > 0.0:
                margin = 3.0
                min_dim = min(b.Width, eff_h)
                r = min_dim * 0.235 * eye.pupil_size
                r = min(r, min_dim * 0.5 - margin - 0.5) * ramp
                if r >= 1.0:
                    gx, gy = eye.pupil_gaze_x, eye.pupil_gaze_y
                    m = gx * gx + gy * gy
                    if m > 1.0:
                        k = 1.0 / math.sqrt(m)
                        gx *= k
                        gy *= k
                    trav_x = max(0.0, b.Width * 0.5 - r - margin)
                    px = ecx - gx * trav_x
                    u = max(0.0, min(1.0, (px - lft) / b.Width))
                    top_y = tl + (tr - tl) * u
                    bot_y = bl + (br - bl) * u
                    local_h = bot_y - top_y
                    if local_h < 2 * r + 2 * margin:
                        r = (local_h - 2 * margin) * 0.5
                    if r >= 1.0:
                        trav_y = max(0.0, local_h * 0.5 - r - margin)
                        py = (top_y + bot_y) * 0.5 - gy * trav_y
                        px = round(px * 2.0) * 0.5
                        py = round(py * 2.0) * 0.5
                        for y in range(int(math.floor(py - r)), int(math.ceil(py + r))):
                            row = rows.get(y)
                            if row is None:
                                continue
                            v = r * r - ((y + 0.5) - py) ** 2
                            if v <= 0:
                                continue
                            half = math.sqrt(v)
                            xa = int(math.ceil(px - half - 0.5))
                            xb = int(math.ceil(px + half - 0.5))
                            for x in range(max(0, xa), min(OLED_W, xb)):
                                row[x] = 0
                        if r >= 3.0:
                            hs = 2 if r >= 6.0 else 1
                            hx = int(math.floor(px - r * 0.45 - hs * 0.5 + 0.5))
                            hy = int(math.floor(py - r * 0.45 - hs * 0.5 + 0.5))
                            for yy in range(hs):
                                for xx in range(hs):
                                    x, y = hx + xx, hy + yy
                                    cs = col_span.get(x)
                                    if cs and cs[0] <= y < cs[1] and y in rows:
                                        rows[y][x] = 1

        for y, row in rows.items():
            x = 0
            while x < OLED_W:
                if row[x]:
                    x0 = x
                    while x < OLED_W and row[x]:
                        x += 1
                    row_spans[y].append((x0, x))
                else:
                    x += 1

    @staticmethod
    def _eye_key(eye, cfg):
        pb = eye.pre_blink
        return (round(cfg.OffsetX, 2), round(cfg.OffsetY, 2), round(cfg.Width, 2), round(cfg.Height, 2),
                round(cfg.Slope_Top, 3), round(cfg.Slope_Bottom, 3), round(cfg.Radius_Top, 2), round(cfg.Radius_Bottom, 2),
                round(pb.OffsetX, 2), round(pb.OffsetY, 2), round(pb.Width, 2), round(pb.Height, 2),
                round(pb.Slope_Top, 3), round(pb.Slope_Bottom, 3),
                round(eye.pupil_gaze_x, 3), round(eye.pupil_gaze_y, 3), round(eye.pupil_size, 3),
                round(eye.transient_h, 2))

    def _draw_row_spans(self, row_spans):
        idx = 0
        pool_len = len(self.rect_pool)
        for y in range(OLED_H):
            spans = row_spans[y]
            if not spans:
                continue
            y0 = y * SCALE
            y1 = y0 + SCALE
            for x0, x1 in spans:
                if x1 <= x0:
                    continue
                if idx >= pool_len:
                    rid = self.canvas.create_rectangle(0, 0, 0, 0, fill=FG_HEX, outline="", state="hidden")
                    self.rect_pool.append(rid)
                    self._rect_geo.append(None)
                    pool_len += 1
                rid = self.rect_pool[idx]
                geo = (x0 * SCALE, y0, x1 * SCALE, y1)
                if self._rect_geo[idx] != geo:
                    self.canvas.coords(rid, *geo)
                    self._rect_geo[idx] = geo
                if idx >= self.prev_active_rects:
                    self.canvas.itemconfig(rid, state="normal")
                idx += 1

        for hide_i in range(idx, self.prev_active_rects):
            self.canvas.itemconfig(self.rect_pool[hide_i], state="hidden")
        self.prev_active_rects = idx

    def tick(self):
        try:
            now = time.perf_counter()
            dt = min(0.05, max(0.001, now - self.last_t))
            self.last_t = now

            self.update_sensors(now)

            if self.bmp_player.is_playing():
                clip = self.bmp_player.clip
                still_playing = self.bmp_player.update(now)
                if not still_playing:
                    finished_label = clip.label if clip is not None else "Bitmap"
                    self.bmp_player.stop()
                    self.play_anim("idle", f"[BMP] {finished_label} Done -> Idle")
                    return
                key = ("bmp", clip.name, self.bmp_player.frame_index)
                if key == self._last_key and (now - self._last_draw_t) < 2.0:
                    self.frames_skipped += 1
                    return
                self._last_key = key
                self._last_draw_t = now
                self.frames_drawn += 1
                self.status_var.set(self.bmp_player.format_status())
                self._draw_row_spans(self.bmp_player.get_row_spans())
                return

            self.update_anim(now)
            l_cfg = self.left_eye.update(now, dt)
            r_cfg = self.right_eye.update(now, dt)

            # Identical frame (eyes at rest) -> nothing to recompute or redraw. A full redraw is still
            # forced every 2 s as a safety net (same policy as the firmware's partial display update).
            key = (self._eye_key(self.left_eye, l_cfg), self._eye_key(self.right_eye, r_cfg))
            if key == self._last_key and (now - self._last_draw_t) < 2.0:
                self.frames_skipped += 1
                return
            self._last_key = key
            self._last_draw_t = now
            self.frames_drawn += 1

            row_spans = [[] for _ in range(OLED_H)]
            self.compute_eye_spans(64 - 20 - 4, 32, l_cfg, self.left_eye, row_spans)
            self.compute_eye_spans(64 + 20 + 4, 32, r_cfg, self.right_eye, row_spans)
            self._draw_row_spans(row_spans)
        except Exception:
            traceback.print_exc()
        finally:
            # 24 fps on an absolute time grid (no drift)
            period = 1.0 / 24.0
            self._next_frame = getattr(self, "_next_frame", time.perf_counter()) + period
            late = time.perf_counter() - self._next_frame
            if late > period:
                self._next_frame = time.perf_counter()
            self.root.after(max(1, int((self._next_frame - time.perf_counter()) * 1000)), self.tick)

    def on_pet(self, _ev):
        self.pet_count += 1
        self.poke_count = 0
        self.follow_cooldown_until = time.perf_counter() + 1.8
        if self.anim == "sleep":
            self.play_anim("wake", "Petted while sleeping -> Wake Up!")
        elif self.pet_count % 3 == 0:
            self.play_anim("playful", "Petting (Ador) -> Playful Wink!")
        elif self.pet_count % 2 == 0:
            self.play_anim("excited", "Petting (Ador) -> Excited!")
        else:
            self.play_anim("happy", "Petting (Ador) -> Happy!")

    def on_left_down(self, ev):
        self.down_pos = (ev.x, ev.y)
        self.drag_moved = False

    def on_left_drag(self, ev):
        if abs(ev.x - self.down_pos[0]) > 6 or abs(ev.y - self.down_pos[1]) > 6:
            self.bmp_player.stop()
            self._last_key = None
            self.drag_moved = True
            self.anim = "track"
            now = time.perf_counter()
            self.last_interaction = now
            self.follow_cooldown_until = now + 1.5
            nx = 1.0 - 2.0 * (ev.x / (OLED_W * SCALE))
            ny = 1.0 - 2.0 * (ev.y / (OLED_H * SCALE))
            self.set_expression("Attentive", 0.20)
            self.look_at(nx, ny, 0.08)
            self.status_var.set(f"Event: Eye Tracking ({nx:.2f}, {ny:.2f})")

    def on_left_up(self, _ev):
        now = time.perf_counter()
        if self.drag_moved:
            self.follow_cooldown_until = now + 1.5
            self.play_anim("idle", "Returned to Center (Idle)")
            return
        if self.anim == "sleep":
            self.play_anim("wake", "Poked while sleeping -> Wake Up!")
            return
        self.follow_cooldown_until = now + 1.8
        if (now - self.last_poke) > 6.0:
            self.poke_count = 0
        self.last_poke = now
        self.poke_count += 1
        if self.poke_count == 1:
            self.play_anim("surprised", "Poked (1x) -> Surprised!")
        elif self.poke_count == 2:
            self.play_anim("annoyed", "Poked (2x) -> Annoyed!")
        else:
            self.play_anim("angry", "Poked (3x+) -> Angry!")

    def on_key(self, ev):
        k = ev.keysym.lower()
        now = time.perf_counter()
        mapping = {
            "1": ("startup", "Boot -> Startup"),
            "2": ("idle", "Idle (Living Baseline)"),
            "3": ("listen", "Wake Word -> Listening"),
            "4": ("think", "Query -> Processing / Thinking"),
            "5": ("scan", "Scan Request -> Scanning"),
            "6": ("sleep", "Sleep Command -> Sleep Mode"),
            "7": ("wake", "Wake Command -> Wake Up"),
            "8": ("s2h", "Compliment -> Surprise to Happy"),
            "9": ("curious", "Motion Detected -> Curious"),
            "0": ("confused", "Confusing Input -> Confused"),
            "q": ("excited", "Reward -> Excited"),
            "w": ("playful", "Playful Trigger -> Playful"),
            "e": ("shy", "Shy Praise -> Shy"),
            "r": ("suspicious", "Unusual Sound -> Suspicious"),
            "t": ("shocked", "Loud Noise -> Shocked"),
            "y": ("sad", "Low Battery / Neglect -> Sad"),
            "u": ("happy", "Petting -> Happy"),
            "i": ("surprised", "Sudden Event -> Surprised"),
            "g": ("yawn", "Tired -> Yawn"),
            "j": ("nod", "Agreement -> Nod Yes"),
            "n": ("shake", "Disagreement -> Shake No"),
            "b": ("double_take", "Sudden Sight -> Double-Take"),
            "escape": ("idle", "Returned to Idle"),
        }
        if k in mapping:
            self.follow_cooldown_until = now + 1.8
            anim_id, reason = mapping[k]
            self.play_anim(anim_id, reason)
        elif k == "m":
            self.follow_cooldown_until = now + 0.5
            self.enter_normal()
        elif k == "k":
            self.cam.enabled = not self.cam.enabled
        elif k == "v":
            if self.cam_win is not None:
                self.cam_win.toggle()
        elif k == "p":
            if self.test_win is not None:
                self.test_win.toggle()
        elif k == "f":
            self.cam.show_skeleton = not self.cam.show_skeleton
            self.status_var.set(f"Face Mask & Skeleton: {'ON' if self.cam.show_skeleton else 'OFF'}")
        elif k == "z":
            self.last_interaction = now
            self.left_eye.trigger_blink(now, "slow", 1.0)
            self.right_eye.trigger_blink(now, "half", 0.22)
            self.status_var.set("Event: Wink Left")
        elif k == "x":
            self.last_interaction = now
            self.right_eye.trigger_blink(now, "slow", 1.0)
            self.left_eye.trigger_blink(now, "half", 0.22)
            self.status_var.set("Event: Wink Right")
        elif k == "space":
            self.last_interaction = now
            self.blink("normal")
            self.status_var.set("Action: Manual Blink")
        elif k == "l":
            if self.anim == "charging":
                self.play_anim("idle", "Unplugged -> Idle")
            else:
                self.play_anim("charging", "Charger Connected -> Peaceful Mode")
        elif k == "h":
            self.last_interaction = now
            self.music_mode = not self.music_mode
            self.status_var.set(f"Event: Music Bounce {'ON' if self.music_mode else 'OFF'}")
        elif k == "s":
            self.last_interaction = now
            self.speaking = not self.speaking
            self.status_var.set(f"Event: Speaking Mode {'ON' if self.speaking else 'OFF'}")
        elif k == "left":
            self.last_interaction = now
            self.follow_cooldown_until = now + 2.0
            self.look_at(1.0, 0.0)
        elif k == "right":
            self.last_interaction = now
            self.follow_cooldown_until = now + 2.0
            self.look_at(-1.0, 0.0)
        elif k == "up":
            self.last_interaction = now
            self.follow_cooldown_until = now + 2.0
            self.look_at(0.0, 1.0)
        elif k == "down":
            self.last_interaction = now
            self.follow_cooldown_until = now + 2.0
            self.look_at(0.0, -1.0)
        elif k == "c":
            self.last_interaction = now
            self.follow_cooldown_until = now + 1.5
            self.look_at(0.0, 0.0)
        elif k in ("plus", "equal", "kp_add"):
            cur = self.left_eye.pupil_override or 1.0
            nxt = min(1.6, cur + 0.15)
            self.left_eye.pupil_override = nxt
            self.right_eye.pupil_override = nxt
            self.status_var.set(f"Pupil Size: {nxt:.2f}x")
        elif k in ("minus", "kp_subtract"):
            cur = self.left_eye.pupil_override or 1.0
            nxt = max(0.45, cur - 0.15)
            self.left_eye.pupil_override = nxt
            self.right_eye.pupil_override = nxt
            self.status_var.set(f"Pupil Size: {nxt:.2f}x")
        elif k == "p":
            self.left_eye.pupil_override = None
            self.right_eye.pupil_override = None
            self.status_var.set("Pupil Size: Reset (Auto)")


if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = FaceSimulatorApp(root)
        root.mainloop()
    except Exception:
        traceback.print_exc()
        input("Press Enter to exit...")

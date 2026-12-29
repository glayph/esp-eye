/***************************************************
Copyright (c) 2023 Alastair Aitchison, Playful Technology, (c) 2020 Luis Llamas
(www.luisllamas.es)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or (at your option) any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program.  If not, see <http://www.gnu.org/licenses
****************************************************/

#ifndef _EYEDRAWER_h
#define _EYEDRAWER_h

#include <Arduino.h>
#include <math.h>
#include "Common.h"
#include "EyeConfig.h"
#include "Pupil.h"

/**
 * Pixel-exact eye renderer for a 128x64 monochrome OLED (0.96" SSD1306).
 *
 * The old renderer stacked boxes, triangles and quarter-ellipses (dozens of
 * overlapping draw calls, integer-truncated geometry, 1px seams on mirrored
 * corners). This one is a column scanline renderer:
 *   - every column gets exactly ONE vertical line (no overdraw, ~40 calls/eye)
 *   - geometry stays float until the last step and every pixel is sampled at
 *     its centre, so shapes are perfectly left/right symmetric and sub-pixel
 *     motion shows up as clean 1px edge steps instead of truncation jitter
 *   - the pupil is a sub-pixel disc (0.5px steps), and the eyelid covers it
 *     naturally instead of the pupil popping in and out
 */
class EyeDrawer {
  public:
    static void Draw(int16_t centerX, int16_t centerY, const EyeConfig *config) {
      Draw(centerX, centerY, config, nullptr, config);
    }
    static void Draw(int16_t centerX, int16_t centerY, const EyeConfig *config, const PupilState *pupil) {
      Draw(centerX, centerY, config, pupil, config);
    }

    // config  = final eye shape (lids/blink applied)
    // base    = eye shape BEFORE the blink; the pupil is placed from this one so
    //           the lid slides over a pupil that stays where it is.
    static void Draw(int16_t centerX, int16_t centerY, const EyeConfig *config,
                     const PupilState *pupil, const EyeConfig *base, float transientHeight = 0.0f) {
      if (config == nullptr || config->Width < 1.0f || config->Height < 1.0f) return;

      Shape s;
      if (!BuildShape(centerX, centerY, config, s)) return;

      ColBuf &cb = Buf();               // one guarded-static lookup per eye, not one per column
      int16_t x0 = (int16_t)floorf(s.left);
      int16_t x1 = (int16_t)ceilf(s.right);
      cb.min = kCols;
      cb.max = 0;
      u8g2.setDrawColor(1);
      for (int16_t x = x0; x < x1; x++) {
        float xc = x + 0.5f;
        if (xc < s.left || xc > s.right) continue;
        int16_t top, bot;
        ColumnSpan(s, xc, top, bot);
        if (x >= 0 && x < kCols) {
          cb.top[x] = top;
          cb.bot[x] = bot;
          if (x < cb.min) cb.min = x;
          if (x + 1 > cb.max) cb.max = x + 1;
        }
        if (bot > top) u8g2.drawVLine(x, top, bot - top);
      }

      if (pupil != nullptr && pupil->Enabled) {
        if (base == nullptr) base = config;
        DrawPupil(cb, centerX, centerY, base, pupil, transientHeight);
      }
      u8g2.setDrawColor(1);
    }

    // Pixel bounds an eye can touch (used by Face to send only the changed part of the display).
    static void Bounds(int16_t centerX, int16_t centerY, const EyeConfig *c,
                       int16_t &bx0, int16_t &by0, int16_t &bx1, int16_t &by1) {
      float ex = centerX + c->OffsetX, ey = centerY + c->OffsetY;
      float dT = fabsf(c->Height * c->Slope_Top * 0.5f);
      float dB = fabsf(c->Height * c->Slope_Bottom * 0.5f);
      bx0 = (int16_t)floorf(ex - c->Width * 0.5f) - 1;
      bx1 = (int16_t)ceilf(ex + c->Width * 0.5f) + 1;
      by0 = (int16_t)floorf(ey - c->Height * 0.5f - dT) - 1;
      by1 = (int16_t)ceilf(ey + c->Height * 0.5f + dB) + 1;
    }

  private:
    static const int16_t kCols = 128;
    // Per-column visible span of the eye being drawn (used to clip the pupil and catchlight).
    // A function-local static keeps this header-only and C++11 friendly (ESP32 core).
    struct ColBuf { int16_t top[kCols]; int16_t bot[kCols]; int16_t min; int16_t max; };
    static ColBuf& Buf() { static ColBuf b; return b; }

    struct Shape {
      float left, right;
      float yTL, yTR, yBL, yBR;   // outline corner heights (before rounding)
      float mT, mB;               // top / bottom lid-line slope per pixel (hoisted out of the column loop)
      float rt, rb;               // corner radii
    };

    static bool BuildShape(int16_t cx, int16_t cy, const EyeConfig *c, Shape &s) {
      float w = c->Width, h = c->Height;
      float ex = cx + c->OffsetX, ey = cy + c->OffsetY;
      float dTop = h * c->Slope_Top * 0.5f;
      float dBot = h * c->Slope_Bottom * 0.5f;
      s.left = ex - w * 0.5f;  s.right = ex + w * 0.5f;
      s.yTL = ey - h * 0.5f - dTop;  s.yTR = ey - h * 0.5f + dTop;
      s.yBL = ey + h * 0.5f - dBot;  s.yBR = ey + h * 0.5f + dBot;

      float rt = c->Radius_Top < 0 ? 0 : c->Radius_Top;
      float rb = c->Radius_Bottom < 0 ? 0 : c->Radius_Bottom;
      float hAvg = 0.5f * ((s.yBL - s.yTL) + (s.yBR - s.yTR));
      if (hAvg < 1.0f) return false;
      // Radii can never exceed the eye: fit them to height and width.
      if (rt + rb > hAvg) { float k = hAvg / (rt + rb); rt *= k; rb *= k; }
      float hw = w * 0.5f;
      if (rt > hw) rt = hw;
      if (rb > hw) rb = hw;
      s.rt = rt; s.rb = rb;
      s.mT = (s.yTR - s.yTL) / w;
      s.mB = (s.yBR - s.yBL) / w;
      return true;
    }

    static inline float Arc(float r, float dx) {
      float v = r * r - dx * dx;
      return v > 0 ? sqrtf(v) : 0.0f;
    }

    // Upper / lower outline at pixel-centre x.
    // The sloped lid line runs across the full width; corner rounding is an INSET
    // measured from that line (not an arc anchored at a fixed height), so the arc
    // is always tangent to the slanted edge - no bumps on sloped expressions.
    static inline float TopEdge(const Shape &s, float x) {
      float line = s.yTL + s.mT * (x - s.left);
      float cl = s.left + s.rt, cr = s.right - s.rt;
      if (s.rt > 0 && x < cl) return line + (s.rt - Arc(s.rt, cl - x));
      if (s.rt > 0 && x > cr) return line + (s.rt - Arc(s.rt, x - cr));
      return line;
    }
    static inline float BotEdge(const Shape &s, float x) {
      float line = s.yBL + s.mB * (x - s.left);
      float cl = s.left + s.rb, cr = s.right - s.rb;
      if (s.rb > 0 && x < cl) return line - (s.rb - Arc(s.rb, cl - x));
      if (s.rb > 0 && x > cr) return line - (s.rb - Arc(s.rb, x - cr));
      return line;
    }
    static inline void ColumnSpan(const Shape &s, float xc, int16_t &top, int16_t &bot) {
      top = (int16_t)ceilf(TopEdge(s, xc) - 0.5f);
      bot = (int16_t)ceilf(BotEdge(s, xc) - 0.5f);   // exclusive
    }

    // Sub-pixel filled disc clipped to the visible eye columns/eyelids.
    static void FillDisc(const ColBuf &cb, float cx, float cy, float r, uint8_t color) {
      if (r <= 0.0f || cb.min >= cb.max) return;
      u8g2.setDrawColor(color);
      int16_t x0 = (int16_t)floorf(cx - r), x1 = (int16_t)ceilf(cx + r);
      if (x0 < cb.min) x0 = cb.min;
      if (x1 > cb.max) x1 = cb.max;
      float r2 = r * r;
      for (int16_t x = x0; x < x1; x++) {
        float dx = (x + 0.5f) - cx;
        float v = r2 - dx * dx;
        if (v <= 0) continue;
        float half = sqrtf(v);
        int16_t ya = (int16_t)ceilf(cy - half - 0.5f);
        int16_t yb = (int16_t)ceilf(cy + half - 0.5f);
        if (ya < cb.top[x]) ya = cb.top[x];
        if (yb > cb.bot[x]) yb = cb.bot[x];
        if (yb > ya) u8g2.drawVLine(x, ya, yb - ya);
      }
    }

    static void DrawPupil(const ColBuf &cb, int16_t centerX, int16_t centerY, const EyeConfig *b, const PupilState *p, float transientH) {
      float eyeW = b->Width, eyeH = b->Height;
      if (eyeW < 14.0f) return;                   // sliver-wide eyes have no pupil

      float eyeCX = centerX + b->OffsetX;
      float eyeCY = centerY + b->OffsetY;
      float left = eyeCX - eyeW * 0.5f;
      float dTop = eyeH * b->Slope_Top * 0.5f, dBot = eyeH * b->Slope_Bottom * 0.5f;
      float tl = eyeCY - eyeH * 0.5f - dTop, tr = eyeCY - eyeH * 0.5f + dTop;
      float bl = eyeCY + eyeH * 0.5f - dBot, br = eyeCY + eyeH * 0.5f + dBot;
      float effH = 0.5f * ((bl + br) - (tl + tr));

      // The pupil never POPS in or out. Thin "happy-arc" / squinting eyes (< ~10px, e.g. the joyful arc of Glee) are drawn
      // without one, but as the eye height crosses 10..12px the pupil grows/shrinks continuously
      // (ramp) instead of switching on a hard threshold - so an eye hovering around the
      // threshold can no longer make its eyeball flicker or vanish.
      // The gate looks at the emotion's own eye height, with transient effects (pulse, bounce,
      // speech stretch) subtracted - a short pulse can therefore never make a pupil pop in or out.
      float ramp = Clamp01(((effH - transientH) - 10.0f) * 0.5f);
      if (ramp <= 0.0f) return;

      const float kMargin = 3.0f;                  // sclera kept around the pupil
      float minDim = min(eyeW, effH);
      float r = minDim * 0.235f * p->Size;
      float maxR = minDim * 0.5f - kMargin - 0.5f;
      if (r > maxR) r = maxR;
      r *= ramp;
      if (r < 1.0f) return;

      // Gaze -> position. Limit the combined vector to an ellipse so the pupil
      // never drives into a rounded corner.
      float gx = p->GazeX, gy = p->GazeY;
      float m = gx * gx + gy * gy;
      if (m > 1.0f) { float k = 1.0f / sqrtf(m); gx *= k; gy *= k; }

      float travelX = eyeW * 0.5f - r - kMargin; if (travelX < 0) travelX = 0;
      float px = eyeCX - gx * travelX;                       // +GazeX = left
      float u = (px - left) / eyeW; u = u < 0 ? 0 : (u > 1 ? 1 : u);
      float topY = tl + (tr - tl) * u, botY = bl + (br - bl) * u;
      float localH = botY - topY;
      if (localH < 2 * r + 2 * kMargin) { r = (localH - 2 * kMargin) * 0.5f; if (r < 1.0f) return; }
      float travelY = localH * 0.5f - r - kMargin; if (travelY < 0) travelY = 0;
      float py = (topY + botY) * 0.5f - gy * travelY;        // +GazeY = up

      // Snap the centre to the half-pixel grid -> 0.5px motion resolution
      px = roundf(px * 2.0f) * 0.5f;
      py = roundf(py * 2.0f) * 0.5f;

      if (p->ShowIrisRing && r >= 6.0f) {
        FillDisc(cb, px, py, r, 0);
        FillDisc(cb, px, py, r - 1.0f, 1);
        FillDisc(cb, px, py, r - 2.0f, 0);
      } else {
        FillDisc(cb, px, py, r, 0);
      }

      if (p->ShowHighlight && r >= 3.0f) {
        // Catchlight: upper-left of the pupil, only where the lid has not covered it
        int16_t hs = (r >= 6.0f) ? 2 : 1;
        int16_t hx = (int16_t)floorf(px - r * 0.45f - hs * 0.5f + 0.5f);
        int16_t hy = (int16_t)floorf(py - r * 0.45f - hs * 0.5f + 0.5f);
        u8g2.setDrawColor(1);
        for (int16_t yy = 0; yy < hs; yy++)
          for (int16_t xx = 0; xx < hs; xx++) {
            int16_t x = hx + xx, y = hy + yy;
            if (x >= cb.min && x < cb.max && y >= cb.top[x] && y < cb.bot[x]) u8g2.drawPixel(x, y);
          }
      }
    }
};

#endif

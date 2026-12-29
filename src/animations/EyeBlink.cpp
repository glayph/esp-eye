/***************************************************
Copyright (c) 2020 Luis Llamas
(www.luisllamas.es)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or (at your option) any later version. 

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program.  If not, see <http://www.gnu.org/licenses 
****************************************************/

#include "EyeBlink.h"

// Natural human blink (spontaneous): the UPPER lid does ~80% of the travel,
// closing is fast and accelerating (~80ms), re-opening is slower and eases out
// (~130ms+). Timings below are (close, hold, open) in ms and are tuned for a
// 24 fps display: ~2 frames closing, 0-1 frame closed, ~3 frames opening.
EyeBlink::EyeBlink()
	: _baseClosureAnim(350), Animation(80, 20, 130) {
	Animation.IsActive = false; // Don't blink immediately on construction unless triggered
}

void EyeBlink::Trigger(eBlinkType type, float customClosure) {
	_isFlutter = false;
	switch (type) {
		case BLINK_QUICK:
		case BLINK_DOUBLE:
		case BLINK_TRIPLE:
			Animation.SetTimings(55, 0, 95);
			_maxClosure = 1.0f;
			break;
		case BLINK_SLOW:
			Animation.SetTimings(120, 60, 200);
			_maxClosure = 1.0f;
			break;
		case BLINK_HALF:
			Animation.SetTimings(65, 0, 110);
			_maxClosure = 0.55f;
			break;
		case BLINK_SLEEPY:
			Animation.SetTimings(170, 120, 260);
			_maxClosure = 0.85f;
			break;
		case BLINK_FLUTTER:
			Animation.SetTimings(140, 80, 160);
			_maxClosure = 0.62f;
			_isFlutter = true;
			break;
		case BLINK_ATTENTION:
			Animation.SetTimings(50, 10, 85);
			_maxClosure = 0.78f;
			break;
		case BLINK_SURPRISE:
			Animation.SetTimings(45, 0, 140);
			_maxClosure = 0.88f;
			break;
		case BLINK_RECOVERY:
			Animation.SetTimings(110, 50, 210);
			_maxClosure = 0.95f;
			break;
		case BLINK_ASYMMETRIC:
		case BLINK_NORMAL:
		default:
			Animation.SetTimings(80, 20, 130);
			_maxClosure = 1.0f;
			break;
	}
	// No two blinks are identical: +-~12% natural variation in speed
	if (!_isFlutter) {
		float f = 0.90f + (float)random(0, 26) / 100.0f;
		Animation.SetTimings((unsigned long)((float)Animation._t0 * f),
		                     (unsigned long)((float)Animation._t1 * f),
		                     (unsigned long)((float)Animation._t2 * f));
	}
	if (customClosure >= 0.0f) {
		_maxClosure = Clamp01(customClosure);
	}
	Animation.Restart();
}

void EyeBlink::SetBaseClosure(float closure, unsigned long transitionMs) {
	float clamped = Clamp01(closure);
	_startBaseClosure = _baseClosure;
	_targetBaseClosure = clamped;
	if (transitionMs == 0) {
		_baseClosure = clamped;
		_baseClosureAnim.SetInterval(1);
	} else {
		_baseClosureAnim.SetInterval(transitionMs);
	}
	_baseClosureAnim.Restart();
}

bool EyeBlink::IsBlinking() {
	return Animation.IsActive && (Animation.GetElapsed() <= Animation.Interval);
}

// 0 = lid fully open, 1 = fully closed (before scaling by _maxClosure)
float EyeBlink::LidCurve(unsigned long e) const {
	if (_isFlutter && Animation.Interval > 0) {
		float u = Clamp01((float)e / (float)Animation.Interval);
		// 3 rapid partial closures within one flutter window
		return 0.5f * (1.0f - cosf(6.0f * 3.14159265f * u));
	}
	unsigned long t0 = Animation._t0, t1 = Animation._t1, t2 = Animation._t2;
	if (e < t0) {
		float x = (t0 == 0) ? 1.0f : (float)e / (float)t0;
		return EaseInOutSine(x);                     // close: smooth, quick
	}
	if (e < t0 + t1) return 1.0f;                    // closed
	if (t2 == 0) return 0.0f;
	float x = (float)(e - t0 - t1) / (float)t2;
	return 1.0f - EaseOutCubic(x);                   // open: fast start, soft landing
}

void EyeBlink::Update() {
	if (_baseClosureAnim.IsActive) {
		float bt = EaseInOutSine(_baseClosureAnim.GetValue());
		_baseClosure = LerpFloat(_startBaseClosure, _targetBaseClosure, bt);
	}

	float blinkT = 0.0f;
	if (Animation.IsActive) {
		unsigned long e = Animation.GetElapsed();
		if (e > Animation.Interval) {
			Animation.IsActive = false;
			_isFlutter = false;
		} else {
			blinkT = LidCurve(e) * _maxClosure;
		}
	}

	// Combine persistent eyelid closure, effect lid closure, and transient blink
	float combined = _baseClosure;
	if (_effectClosure > combined) combined = _effectClosure;
	if (blinkT > combined) combined = blinkT;
	Apply(combined);
}

void EyeBlink::Apply(float t) {
	if (Input == nullptr) return;
	t = Clamp01(t);

	float H = Input->Height;
	float closedH = (BlinkHeight < H) ? (float)BlinkHeight : H;
	float h = H + (closedH - H) * t;
	float lost = H - h;

	Output.OffsetX = Input->OffsetX;
	// Upper lid dominates: top edge moves down 80% of the lost height, the lower
	// lid rises 20% -> the eye centre sinks by 0.3 * lost.
	Output.OffsetY = Input->OffsetY + 0.30f * lost;
	Output.Height = h;
	Output.Width = Input->Width;          // no cartoon widening - the eyes stay separate

	// Emotion slope fades as the lid takes over; radii are kept (the drawer fits
	// them to the shrinking height, which gives a natural lens/stadium shape).
	float slopeKeep = 1.0f - t * 0.75f;
	Output.Slope_Top = Input->Slope_Top * slopeKeep;
	Output.Slope_Bottom = Input->Slope_Bottom * slopeKeep;
	Output.Radius_Top = Input->Radius_Top;
	Output.Radius_Bottom = Input->Radius_Bottom;
	Output.Inverse_Radius_Top = Input->Inverse_Radius_Top;
	Output.Inverse_Radius_Bottom = Input->Inverse_Radius_Bottom;
	Output.Inverse_Offset_Top = Input->Inverse_Offset_Top;
	Output.Inverse_Offset_Bottom = Input->Inverse_Offset_Bottom;
}

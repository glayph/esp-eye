/***************************************************
 * Pupil.cpp - Animated Pupil & Iris System for ESP32-Eyes
 * Optimized with fast rational damping (no expf per frame).
 ****************************************************/

#include "Pupil.h"
#include "src/animations/NaturalMotion.h"

static inline float ClampPupilRange(float v, float lo, float hi) {
	if (v < lo) return lo;
	if (v > hi) return hi;
	return v;
}

EyePupil::EyePupil() {
	_lastUpdateMs = millis();
	_nextMicroMs = _lastUpdateMs + 400;
}

void EyePupil::SetTargetGaze(float x, float y) {
	TargetGazeX = ClampPupilRange(x, -1.0f, 1.0f);
	TargetGazeY = ClampPupilRange(y, -1.0f, 1.0f);
}

void EyePupil::SetExpressionSize(float size) {
	ExpressionSize = ClampPupilRange(size, 0.4f, 1.6f);
	if (!HasSizeOverride) {
		TargetSize = ExpressionSize;
	}
}

void EyePupil::SetSizeOverride(float size) {
	HasSizeOverride = true;
	SizeOverride = ClampPupilRange(size, 0.35f, 1.7f);
	TargetSize = SizeOverride;
}

void EyePupil::ClearSizeOverride() {
	HasSizeOverride = false;
	TargetSize = ExpressionSize;
}

void EyePupil::SetEnabled(bool enabled) {
	State.Enabled = enabled;
}

void EyePupil::SetIrisRing(bool enabled) {
	State.ShowIrisRing = enabled;
}

void EyePupil::SetHighlight(bool enabled) {
	State.ShowHighlight = enabled;
}

void EyePupil::TriggerMicroSaccade(float dx, float dy) {
	_microOffsetX = ClampPupilRange(dx, -0.14f, 0.14f);
	_microOffsetY = ClampPupilRange(dy, -0.14f, 0.14f);
}

void EyePupil::SetEffectOffsets(float gazeDx, float gazeDy, float sizeScale) {
	_effectGazeX = ClampPupilRange(gazeDx, -0.6f, 0.6f);
	_effectGazeY = ClampPupilRange(gazeDy, -0.6f, 0.6f);
	_effectSizeScale = ClampPupilRange(sizeScale, 0.5f, 1.7f);
}

void EyePupil::Update() {
	unsigned long now = millis();
	unsigned long dtMs = now - _lastUpdateMs;
	if (dtMs == 0) return;
	if (dtMs > 100) dtMs = 100;
	_lastUpdateMs = now;

	if (MicroSaccadesEnabled && (long)(now - _nextMicroMs) >= 0) {
		// Involuntary micro-saccades: tiny (<= ~1 degree) jumps of the pupil only, roughly once a
		// second, with the pupil drifting back to rest in between. Mostly horizontal; the vertical
		// component is halved so the pupil never looks like it is bobbing.
		if (random(100) < 65) {
			_microOffsetX = random(-5, 6) / 100.0f;
			_microOffsetY = random(-3, 4) / 100.0f;
		} else {
			_microOffsetX = 0.0f;
			_microOffsetY = 0.0f;
		}
		float next = NmGamma2(880.0f);
		_nextMicroMs = now + (unsigned long)NmClamp(next, 350.0f, 2400.0f);
	} else if (!MicroSaccadesEnabled) {
		_microOffsetX = 0.0f;
		_microOffsetY = 0.0f;
	}

	float dt = static_cast<float>(dtMs) * 0.001f;

	// Fast rational damping (avoids software expf() on ESP32)
	float kGaze = 18.0f * dt;
	float gazeAlpha = kGaze / (1.0f + kGaze);
	float goalX = ClampPupilRange(TargetGazeX + _microOffsetX + _effectGazeX, -1.0f, 1.0f);
	float goalY = ClampPupilRange(TargetGazeY + _microOffsetY + _effectGazeY, -1.0f, 1.0f);
	State.GazeX = LerpFloat(State.GazeX, goalX, gazeAlpha);
	State.GazeY = LerpFloat(State.GazeY, goalY, gazeAlpha);

	float kSize = 8.0f * dt;
	float sizeAlpha = kSize / (1.0f + kSize);
	float baseGoal = HasSizeOverride ? SizeOverride : ExpressionSize;
	float sizeGoal = ClampPupilRange(baseGoal * _effectSizeScale, 0.35f, 1.75f);
	State.Size = LerpFloat(State.Size, sizeGoal, sizeAlpha);
}

/***************************************************
 * Pupil.h - Animated Pupil & Iris System for ESP32-Eyes
 * Renders and smoothly animates pupils, iris rings, highlights,
 * dilation/contraction, and micro-saccades within eye bounds.
 ****************************************************/

#ifndef _PUPIL_h
#define _PUPIL_h

#include <Arduino.h>
#include "src/animations/Animations.h"

struct PupilState {
	bool Enabled = true;
	float GazeX = 0.0f;   // Normalized [-1.0 .. 1.0], +1 = left, -1 = right (matches LookAssistant)
	float GazeY = 0.0f;   // Normalized [-1.0 .. 1.0], +1 = up, -1 = down (matches LookAssistant)
	float Size = 1.0f;    // Multiplier: 1.0 = normal, <1.0 = contracted, >1.0 = dilated
	bool ShowIrisRing = false;   // clean pupil + catchlight reads best on 0.96" OLED
	bool ShowHighlight = true;
};

class EyePupil {
public:
	EyePupil();

	PupilState State;

	// Target values for smooth non-blocking interpolation
	float TargetGazeX = 0.0f;
	float TargetGazeY = 0.0f;
	float TargetSize = 1.0f;

	// Expression-driven default pupil size vs explicit API override
	float ExpressionSize = 1.0f;
	bool HasSizeOverride = false;
	float SizeOverride = 1.0f;

	// Micro-saccade parameters
	bool MicroSaccadesEnabled = true;

	void SetTargetGaze(float x, float y);
	void SetExpressionSize(float size);
	void SetSizeOverride(float size);
	void ClearSizeOverride();
	void SetEnabled(bool enabled);
	void SetIrisRing(bool enabled);
	void SetHighlight(bool enabled);
	void TriggerMicroSaccade(float dx, float dy);
	void SetEffectOffsets(float gazeDx, float gazeDy, float sizeScale);

	void Update();

private:
	unsigned long _lastUpdateMs = 0;
	unsigned long _nextMicroMs = 0;
	float _microOffsetX = 0.0f;
	float _microOffsetY = 0.0f;
	float _effectGazeX = 0.0f;
	float _effectGazeY = 0.0f;
	float _effectSizeScale = 1.0f;
};

#endif

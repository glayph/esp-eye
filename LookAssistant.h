/***************************************************
Copyright (c) 2020 Luis Llamas
(www.luisllamas.es)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or (at your option) any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program.  If not, see <http://www.gnu.org/licenses
****************************************************/

#ifndef _LOOKASSISTANT_h
#define _LOOKASSISTANT_h

#include <Arduino.h>
#include "src/animations/EyeTransformation.h"
#include "src/animations/NaturalMotion.h"

class Face;

/**
 * Autonomous gaze: a saccade / fixation state machine.
 *
 * A living eye alternates between two states (Lee, Badler & Badler, "Eyes Alive"):
 *   ENGAGED - resting on the "primary position" (the user / straight ahead), long fixations
 *   AWAY    - a short glance somewhere else, then back
 * Fixation times are gamma distributed, glance sizes exponentially distributed (mostly small,
 * occasionally large), directions favour horizontal over diagonal, and the side just visited
 * is less likely to be chosen again (inhibition of return). Large glances are often
 * accompanied by a blink. Nothing here oscillates: between saccades the eye body is still;
 * only the pupil makes its tiny involuntary micro-saccades (see Pupil.cpp).
 */
class LookAssistant
{
 protected:
	Face&  _face;
	float _baseX = 0.0f;      // gaze currently commanded, -1..1 (+x = left, +y = up)
	float _baseY = 0.0f;
	float _homeX = 0.0f;      // resting gaze ("primary position"), biased by the emotion
	float _homeY = 0.0f;

	enum eGazeState : uint8_t { GAZE_ENGAGED = 0, GAZE_AWAY = 1 };
	eGazeState _state = GAZE_ENGAGED;
	unsigned long _nextSaccadeMs = 0;
	int8_t _lastSide = 0;     // horizontal side of the last glance (-1 / 0 / +1)
	uint8_t _chain = 0;       // glances already chained in this "away" episode

	void Apply(float x, float y, unsigned long moveMs);
	void Execute(float x, float y);                  // autonomous saccade (auto duration)
	void PickTarget(unsigned long now);
	void Schedule(unsigned long now, float meanMs, float minMs, float maxMs);
	float EngagedMeanMs() const;

 public:
	LookAssistant(Face& face);

	Transformation transformation;

	// Mean mutual-gaze fixation is (MinInterval + MaxInterval) / 2 ms; individual fixations
	// are gamma distributed around it (never uniform, never instantly repeated).
	uint16_t MinInterval = 900;
	uint16_t MaxInterval = 3800;
	// Pupil micro-saccades (tiny involuntary drifts of the pupil inside the eye)
	bool MicroMovements = true;

	// 0.3 .. 1.3: scales glance size and rate. 1 = lively, <1 = subdued (sad, sleepy, focused)
	float Activity = 1.0f;
	// Autonomous glances use only this fraction of the vertical travel (landscape display)
	float VerticalScale = 0.6f;

	// Where the eyes rest between glances. moveNow = also look there immediately.
	void SetHome(float x, float y, bool moveNow = false, unsigned long moveMs = 260);

	// Explicit look command from an animation. moveMs = 0 -> duration from the saccade main sequence.
	void LookAt(float x, float y, unsigned long moveMs = 0);
	void TrackAt(float x, float y);
	float GetGazeX() const { return _baseX; }
	float GetGazeY() const { return _baseY; }
	// Restart autonomy after a scripted sequence (eyes stay where they are, next glance is a while away)
	void Rearm();
	void Update();
};

#endif

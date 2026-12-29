/***************************************************
Copyright (c) 2020 Luis Llamas
(www.luisllamas.es)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or (at your option) any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program.  If not, see <http://www.gnu.org/licenses
****************************************************/

#include "LookAssistant.h"
#include "Face.h"
#include "src/animations/EyeTransformation.h"

// Normalised gaze 1.0 ~ 25 degrees: the largest glance a person makes without turning the head
static const float kDegPerUnit = 25.0f;

LookAssistant::LookAssistant(Face& face) : _face(face)
{
	_nextSaccadeMs = millis() + 1200;
}

// Moves both eyes to (x, y), each in the range -1.0 .. 1.0.  moveMs == 0 -> main-sequence duration.
void LookAssistant::LookAt(float x, float y, unsigned long moveMs)
{
	x = NmClamp(x, -1.0f, 1.0f);
	y = NmClamp(y, -1.0f, 1.0f);

	// A scripted look restarts the autonomous cycle: stay put for a natural fixation first
	_state = GAZE_ENGAGED;
	_chain = 0;
	unsigned long now = millis();
	Schedule(now, EngagedMeanMs() * 0.6f, 500.0f, 4000.0f);

	if (fabsf(x - _baseX) < 0.03f && fabsf(y - _baseY) < 0.03f) {
		return;
	}
	if (moveMs == 0) {
		float dx = x - _baseX, dy = y - _baseY;
		float dist = sqrtf(dx * dx + dy * dy);
		moveMs = (unsigned long)(60.0f + 140.0f * dist);
	}
	_baseX = x;
	_baseY = y;
	Apply(x, y, moveMs);
}

void LookAssistant::Rearm()
{
	_state = GAZE_ENGAGED;
	_chain = 0;
	Schedule(millis(), EngagedMeanMs() * 0.6f, 500.0f, 4000.0f);
}

void LookAssistant::SetHome(float x, float y, bool moveNow, unsigned long moveMs)
{
	_homeX = NmClamp(x, -1.0f, 1.0f);
	_homeY = NmClamp(y, -1.0f, 1.0f);
	if (moveNow) {
		LookAt(_homeX, _homeY, moveMs);
	}
}

void LookAssistant::Apply(float x, float y, unsigned long moveMs)
{
	int16_t moveX_x;
	int16_t moveY_y;
	float scaleY_x;
	float scaleY_y;

	// Body travel kept moderate so body + pupil never over-rotate on side targets
	moveX_x = (int16_t)lroundf(-14.5f * x);
	moveY_y = (int16_t)lroundf(9.5f * y);
	scaleY_x = 1.0f - x * 0.08f;
	scaleY_y = 1.0f - (y > 0 ? y : -y) * 0.18f;

	transformation.MoveX = moveX_x;
	transformation.MoveY = moveY_y;
	transformation.ScaleX = 1.0f;
	transformation.ScaleY = scaleY_x * scaleY_y;
	_face.RightEye.Transformation.SmoothPursuit = false;
	_face.RightEye.Transformation.SetDestin(transformation);
	_face.RightEye.Transformation.Animation.SetInterval(moveMs);

	scaleY_x = 1.0f + x * 0.08f;
	transformation.MoveX = moveX_x;
	transformation.MoveY = moveY_y;
	transformation.ScaleX = 1.0f;
	transformation.ScaleY = scaleY_x * scaleY_y;
	_face.LeftEye.Transformation.SmoothPursuit = false;
	_face.LeftEye.Transformation.SetDestin(transformation);
	_face.LeftEye.Transformation.Animation.SetInterval(moveMs);

	_face.RightEye.Transformation.Animation.Restart();
	_face.LeftEye.Transformation.Animation.Restart();

	// Synchronize pupil gaze targets so pupils lead and stay coordinated
	_face.RightEye.Pupil.SetTargetGaze(x, y);
	_face.LeftEye.Pupil.SetTargetGaze(x, y);
}

void LookAssistant::TrackAt(float x, float y)
{
	x = NmClamp(x, -1.0f, 1.0f);
	y = NmClamp(y, -1.0f, 1.0f);
	_baseX = x;
	_baseY = y;

	float moveX = -14.5f * x;
	float moveY = 9.5f * y;
	float scaleY_y = 1.0f - (y > 0 ? y : -y) * 0.18f;

	_face.RightEye.Transformation.SmoothPursuit = true;
	_face.RightEye.Transformation.Destin.MoveX = moveX;
	_face.RightEye.Transformation.Destin.MoveY = moveY;
	_face.RightEye.Transformation.Destin.ScaleX = 1.0f;
	_face.RightEye.Transformation.Destin.ScaleY = (1.0f - x * 0.08f) * scaleY_y;

	_face.LeftEye.Transformation.SmoothPursuit = true;
	_face.LeftEye.Transformation.Destin.MoveX = moveX;
	_face.LeftEye.Transformation.Destin.MoveY = moveY;
	_face.LeftEye.Transformation.Destin.ScaleX = 1.0f;
	_face.LeftEye.Transformation.Destin.ScaleY = (1.0f + x * 0.08f) * scaleY_y;

	_face.RightEye.Pupil.SetTargetGaze(x, y);
	_face.LeftEye.Pupil.SetTargetGaze(x, y);

	// While following a target the autonomous cycle is paused; it restarts afterwards
	_state = GAZE_ENGAGED;
	Schedule(millis(), 1500.0f, 800.0f, 4000.0f);
}

// ---------------------------------------------------------------------------
// Autonomous saccade / fixation cycle
// ---------------------------------------------------------------------------

float LookAssistant::EngagedMeanMs() const
{
	float lo = (float)MinInterval;
	float hi = (MaxInterval > MinInterval) ? (float)MaxInterval : lo;
	float a = (Activity < 0.35f) ? 0.35f : Activity;
	// A subdued eye also fixates for longer
	return 0.5f * (lo + hi) / sqrtf(a);
}

// Arm the timer for the next saccade: gamma distributed, clamped to a sane range
void LookAssistant::Schedule(unsigned long now, float meanMs, float minMs, float maxMs)
{
	float d = NmGamma2(meanMs);
	d = NmClamp(d, minMs, maxMs);
	_nextSaccadeMs = now + (unsigned long)d;
}

// Execute an autonomous saccade with a duration from the main sequence
// (D = 25 + 2.4 * A ms, stretched ~2.4x so 24 fps shows 2-4 distinct frames of motion).
void LookAssistant::Execute(float x, float y)
{
	x = NmClamp(x, -0.95f, 0.95f);
	y = NmClamp(y, -0.70f, 0.70f);
	float dx = x - _baseX, dy = y - _baseY;
	float dist = sqrtf(dx * dx + dy * dy);
	if (dist < 0.03f) return;

	unsigned long moveMs = (unsigned long)(60.0f + 140.0f * dist);
	_baseX = x;
	_baseY = y;
	Apply(x, y, moveMs);

	// People often blink in the middle of a large gaze shift (never a tiny one)
	if (_face.RandomBlink && !_face.AnimManager.BlocksRandomBlink() && !_face.Blink.IsSuppressed() && dist > 0.38f) {
		float p = NmClamp((dist - 0.38f) * 1.4f, 0.0f, 0.55f);
		if (NmRand01() < p) {
			_face.Blink.Blink(BLINK_QUICK);
		}
	}
}

void LookAssistant::PickTarget(unsigned long now)
{
	// Direction weights, 45 degree steps starting at +x (left). Horizontal beats vertical beats diagonal.
	static const float kDirW[8] = { 1.00f, 0.35f, 0.40f, 0.35f, 1.00f, 0.35f, 0.45f, 0.35f };
	static const float kCos[8]  = { 1.0f, 0.7071f, 0.0f, -0.7071f, -1.0f, -0.7071f, 0.0f, 0.7071f };
	static const float kSin[8]  = { 0.0f, 0.7071f, 1.0f, 0.7071f, 0.0f, -0.7071f, -1.0f, -0.7071f };

	float act = NmClamp(Activity, 0.3f, 1.3f);
	float engagedMean = EngagedMeanMs();
	float minI = (float)MinInterval * 0.55f;
	float maxI = (float)((MaxInterval > MinInterval) ? MaxInterval : MinInterval) * 1.7f;

	if (_state == GAZE_AWAY) {
		// A quick second look (dart-dart-return) now and then, otherwise back to the primary position
		if (_chain < 1 && NmRand01() < 0.16f * act) {
			_chain++;
			float a = (2.5f + NmExp(5.0f)) * act / kDegPerUnit;
			float w[8];
			for (uint8_t i = 0; i < 8; i++) w[i] = kDirW[i] * ((kCos[i] * _lastSide > 0.1f) ? 0.4f : 1.0f);
			uint8_t k = NmPickWeighted(w, 8);
			Execute(_homeX + kCos[k] * a, _homeY + kSin[k] * a * VerticalScale);
			Schedule(now, 450.0f, 260.0f, 1100.0f);
			return;
		}
		_chain = 0;
		_state = GAZE_ENGAGED;
		Execute(_homeX + (NmRand01() - 0.5f) * 0.10f, _homeY + (NmRand01() - 0.5f) * 0.06f);
		Schedule(now, engagedMean, minI, maxI);
		return;
	}

	// ENGAGED: either glance away or make a small re-fixation near the primary position
	float pAway = 0.68f * NmClamp(act, 0.0f, 1.0f);
	if (NmRand01() < pAway) {
		float aDeg = (3.0f + NmExp(6.9f)) * act;           // exponential glance size, mean ~7 deg
		if (aDeg > 22.0f) aDeg = 22.0f;
		float a = aDeg / kDegPerUnit;
		float w[8];
		for (uint8_t i = 0; i < 8; i++) w[i] = kDirW[i] * ((kCos[i] * _lastSide > 0.1f) ? 0.55f : 1.0f);
		uint8_t k = NmPickWeighted(w, 8);
		_lastSide = (kCos[k] > 0.1f) ? 1 : ((kCos[k] < -0.1f) ? -1 : 0);
		Execute(_homeX + kCos[k] * a, _homeY + kSin[k] * a * VerticalScale);
		_state = GAZE_AWAY;
		_chain = 0;
		float awayMean = NmClamp(engagedMean * 0.32f, 350.0f, 1300.0f);
		Schedule(now, awayMean, 260.0f, 2200.0f);
	} else {
		float a = (1.5f + NmExp(2.5f)) * act / kDegPerUnit;
		float ang = NmRand01() * 6.2831853f;
		Execute(_homeX + cosf(ang) * a, _homeY + sinf(ang) * a * VerticalScale);
		Schedule(now, engagedMean, minI, maxI);
	}
}

void LookAssistant::Update()
{
	unsigned long now = millis();
	if ((long)(now - _nextSaccadeMs) < 0) return;
	PickTarget(now);
}

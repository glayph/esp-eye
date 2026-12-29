/***************************************************
Copyright (c) 2020 Luis Llamas
(www.luisllamas.es)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or (at your option) any later version. 

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program.  If not, see <http://www.gnu.org/licenses 
****************************************************/

#include "BlinkAssistant.h"
#include "../../Face.h"
#include "NaturalMotion.h"

BlinkAssistant::BlinkAssistant(Face& face) : _face(face), Timer(3500) {
	Timer.Start();
}

void BlinkAssistant::SetPreferredProfile(eBlinkType type, uint16_t minMs, uint16_t maxMs) {
	_preferredType = type;
	if (minMs >= 400) MinInterval = minMs;
	if (maxMs >= MinInterval) MaxInterval = maxMs;
}

void BlinkAssistant::CancelPending() {
	_pendingBlinks = 0;
	_rightPending = false;
	_doubleWinkPending = false;
	Timer.Reset();
}

void BlinkAssistant::SuppressFor(unsigned long durationMs) {
	unsigned long now = millis();
	unsigned long target = now + durationMs;
	if (_suppressUntilMs == 0 || (long)(target - _suppressUntilMs) > 0) {
		_suppressUntilMs = target;
	}
	CancelPending();
}

bool BlinkAssistant::IsSuppressed() const {
	if (_suppressUntilMs == 0) return false;
	return (long)(millis() - _suppressUntilMs) < 0;
}

bool BlinkAssistant::CanAutoBlink() const {
	if (_face.AnimManager.BlocksRandomBlink()) return false;
	if (_face.AnimManager.IsSleeping()) return false;
	if (IsSuppressed()) return false;
	return true;
}

// Time to the next spontaneous blink. A real blink rhythm is not uniform: there is a
// refractory floor (you cannot blink again straight away) and a long tail of "stares".
// floor = MinInterval, gamma-distributed excess above it, capped at 1.4 * MaxInterval.
unsigned long BlinkAssistant::NextIntervalMs() const {
	float lo = (float)MinInterval;
	float hi = (MaxInterval > MinInterval) ? (float)MaxInterval : lo + 1.0f;
	float d = lo + NmGamma2((hi - lo) * 0.55f);
	float cap = hi * 1.4f;
	return (unsigned long)((d > cap) ? cap : d);
}

void BlinkAssistant::Update() {
	// Hard guard: never let spontaneous or orphan pending blinks corrupt active animations.
	if (!CanAutoBlink()) {
		if (_pendingBlinks > 0 || _rightPending || _doubleWinkPending) {
			CancelPending();
		} else {
			Timer.Reset();
		}
		return;
	}

	Timer.Update();
	unsigned long now = millis();

	// Delayed right-eye blink for asymmetric blink
	if (_rightPending && (long)(now - _rightAt) >= 0) {
		_rightPending = false;
		_face.RightEye.BlinkTransformation.Trigger(_rightType);
	}

	// Second half of double wink (left -> right -> settle)
	if (_doubleWinkPending && (long)(now - _doubleWinkAt) >= 0) {
		_doubleWinkPending = false;
		WinkRight(BLINK_QUICK);
	}

	// Subsequent blinks in a Double / Triple sequence
	if (_pendingBlinks > 0 && (long)(now - _nextPendingAt) >= 0) {
		_pendingBlinks--;
		_nextPendingAt = now + _pendingGapMs;
		_face.LeftEye.BlinkTransformation.Trigger(_pendingType);
		_face.RightEye.BlinkTransformation.Trigger(_pendingType);
		return;
	}

	if (Timer.IsExpired()) {
		eBlinkType type = _preferredType;
		if (random(100) < VariationChance) {
			int r = random(100);
			if (r < 38) type = BLINK_QUICK;
			else if (r < 68) type = BLINK_HALF;
			else if (r < 88) type = BLINK_SLOW;
			else type = BLINK_ASYMMETRIC;
		}
		Blink(type);

		if (type != BLINK_SLOW && type != BLINK_SLEEPY &&
		    type != BLINK_DOUBLE && type != BLINK_TRIPLE &&
		    random(100) < DoubleBlinkChance) {
			_pendingBlinks = 1;
			_nextPendingAt = now + 230;
			_pendingGapMs = 220;
			_pendingType = BLINK_QUICK;
		}
	}
}

void BlinkAssistant::Blink() {
	Blink(BLINK_NORMAL);
}

void BlinkAssistant::Blink(eBlinkType type) {
	// Never interrupt sleep, active non-idle bitmap animations, or mid-blink state
	if (!CanAutoBlink()) {
		return;
	}
	if (_face.LeftEye.BlinkTransformation.IsBlinking() &&
	    _face.RightEye.BlinkTransformation.IsBlinking()) {
		return;
	}

	unsigned long now = millis();

	if (type == BLINK_ASYMMETRIC) {
		AsymmetricBlink();
		return;
	}

	if (type == BLINK_DOUBLE) {
		_face.LeftEye.BlinkTransformation.Trigger(BLINK_QUICK);
		_face.RightEye.BlinkTransformation.Trigger(BLINK_QUICK);
		_pendingBlinks = 1;
		_pendingGapMs = 210;
		_nextPendingAt = now + _pendingGapMs;
		_pendingType = BLINK_QUICK;
	} else if (type == BLINK_TRIPLE) {
		_face.LeftEye.BlinkTransformation.Trigger(BLINK_QUICK);
		_face.RightEye.BlinkTransformation.Trigger(BLINK_QUICK);
		_pendingBlinks = 2;
		_pendingGapMs = 175;
		_nextPendingAt = now + _pendingGapMs;
		_pendingType = BLINK_QUICK;
	} else {
		_face.LeftEye.BlinkTransformation.Trigger(type);
		_face.RightEye.BlinkTransformation.Trigger(type);
	}

	if (MaxInterval > MinInterval) {
		Timer.SetIntervalMillis(NextIntervalMs());
	}
	Timer.Reset();
}

void BlinkAssistant::WinkLeft(eBlinkType type) {
	if (_face.AnimManager.IsSleeping() || _face.AnimManager.BlocksRandomBlink()) return;
	_face.LeftEye.BlinkTransformation.Trigger(type, 1.0f);
	// Subtle sympathetic squint on right eye
	_face.RightEye.BlinkTransformation.Trigger(BLINK_HALF, 0.22f);
	Timer.Reset();
}

void BlinkAssistant::WinkRight(eBlinkType type) {
	if (_face.AnimManager.IsSleeping() || _face.AnimManager.BlocksRandomBlink()) return;
	_face.RightEye.BlinkTransformation.Trigger(type, 1.0f);
	// Subtle sympathetic squint on left eye
	_face.LeftEye.BlinkTransformation.Trigger(BLINK_HALF, 0.22f);
	Timer.Reset();
}

void BlinkAssistant::Wink(eWinkType type, unsigned long reactiveCooldownMs) {
	if (_face.AnimManager.IsSleeping() || _face.AnimManager.BlocksRandomBlink()) return;
	unsigned long now = millis();

	switch (type) {
		case WINK_LEFT:
			WinkLeft(BLINK_SLOW);
			break;
		case WINK_RIGHT:
			WinkRight(BLINK_SLOW);
			break;
		case WINK_PLAYFUL:
			WinkRight(BLINK_QUICK);
			break;
		case WINK_SHY:
			WinkLeft(BLINK_SLOW);
			break;
		case WINK_SMUG: {
			_face.LeftEye.BlinkTransformation.Trigger(BLINK_HALF, 0.42f);
			_rightPending = true;
			_rightAt = now + 120;
			_rightType = BLINK_SLOW;
			Timer.Reset();
			break;
		}
		case WINK_DOUBLE:
			WinkLeft(BLINK_QUICK);
			_doubleWinkPending = true;
			_doubleWinkAt = now + 260;
			break;
		case WINK_REACTIVE:
			if ((unsigned long)(now - _lastReactiveWinkMs) < reactiveCooldownMs) return;
			_lastReactiveWinkMs = now;
			if (random(2) == 0) WinkLeft(BLINK_QUICK);
			else WinkRight(BLINK_QUICK);
			break;
	}
}

void BlinkAssistant::AsymmetricBlink() {
	if (!CanAutoBlink()) return;
	_face.LeftEye.BlinkTransformation.Trigger(BLINK_NORMAL);
	_rightPending = true;
	_rightAt = millis() + 45;
	_rightType = BLINK_QUICK;
	Timer.Reset();
}

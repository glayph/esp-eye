/***************************************************
Copyright (c) 2020 Luis Llamas
(www.luisllamas.es)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or (at your option) any later version. 

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program.  If not, see <http://www.gnu.org/licenses 
****************************************************/

#ifndef _EYEBLINK_h
#define _EYEBLINK_h

#include <Arduino.h>
#include "Animations.h"
#include "../../EyeConfig.h"

enum eBlinkType {
	BLINK_NORMAL = 0,
	BLINK_QUICK,
	BLINK_SLOW,
	BLINK_HALF,
	BLINK_SLEEPY,
	BLINK_DOUBLE,
	BLINK_TRIPLE,
	BLINK_ASYMMETRIC,
	BLINK_FLUTTER,
	BLINK_ATTENTION,
	BLINK_SURPRISE,
	BLINK_RECOVERY
};

class EyeBlink {
 protected:
	float _maxClosure = 1.0f;
	float _baseClosure = 0.0f;
	float _effectClosure = 0.0f;
	float _startBaseClosure = 0.0f;
	float _targetBaseClosure = 0.0f;
	bool _isFlutter = false;
	RampAnimation _baseClosureAnim;

public:
	EyeBlink();

	EyeConfig* Input;
	EyeConfig Output;

	TrapeziumAnimation Animation;

	int32_t BlinkWidth = 56;   // legacy, unused (blink no longer widens the eye)
	int32_t BlinkHeight = 2;

	void Trigger(eBlinkType type = BLINK_NORMAL, float customClosure = -1.0f);
	void SetBaseClosure(float closure, unsigned long transitionMs = 350);
	void SetEffectClosure(float closure) { _effectClosure = Clamp01(closure); }
	float GetBaseClosure() const { return _baseClosure; }
	float GetTargetBaseClosure() const { return _targetBaseClosure; }
	bool IsBlinking();

	void Update();
	void Apply(float t);
	float LidCurve(unsigned long elapsedMs) const;
};

#endif

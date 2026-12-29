/***************************************************
Copyright (c) 2020 Luis Llamas
(www.luisllamas.es)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or (at your option) any later version. 

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program.  If not, see <http://www.gnu.org/licenses 
****************************************************/

#ifndef _BLINKASSISTANT_h
#define _BLINKASSISTANT_h

#include <Arduino.h>
#include "Animations.h"
#include "../../AsyncTimer.h"
#include "EyeBlink.h"

class Face;

enum eWinkType : uint8_t {
	WINK_LEFT = 0,
	WINK_RIGHT,
	WINK_PLAYFUL,
	WINK_SHY,
	WINK_SMUG,
	WINK_DOUBLE,
	WINK_REACTIVE
};

class BlinkAssistant {
 protected:
	Face&  _face;
	uint8_t _pendingBlinks = 0;
	unsigned long _nextPendingAt = 0;
	unsigned long _pendingGapMs = 220;
	eBlinkType _pendingType = BLINK_QUICK;

	bool _rightPending = false;
	unsigned long _rightAt = 0;
	eBlinkType _rightType = BLINK_NORMAL;

	bool _doubleWinkPending = false;
	unsigned long _doubleWinkAt = 0;

	unsigned long _lastReactiveWinkMs = 0;
	unsigned long _suppressUntilMs = 0;
	eBlinkType _preferredType = BLINK_NORMAL;

	bool CanAutoBlink() const;

 public:
	BlinkAssistant(Face& face);

	AsyncTimer Timer;

	// Time to the next blink is random, between MinInterval and MaxInterval ms.
	// (Set MaxInterval = 0 to use the fixed Timer interval instead.)
	uint16_t MinInterval = 2200;
	uint16_t MaxInterval = 6000;
	// Chance (0-100 %) that a blink is immediately followed by a second one
	uint8_t DoubleBlinkChance = 15;
	// Chance (0-100 %) of subtle blink style variation (quick / half / slow / asymmetric)
	uint8_t VariationChance = 25;

	void SetPreferredProfile(eBlinkType type, uint16_t minMs, uint16_t maxMs);
	unsigned long NextIntervalMs() const;

	// Animation coordination guards (prevent blink from ruining active expressions)
	void CancelPending();
	void SuppressFor(unsigned long durationMs);
	bool IsSuppressed() const;

	void Update();
	void Blink();
	void Blink(eBlinkType type);
	void WinkLeft(eBlinkType type = BLINK_SLOW);
	void WinkRight(eBlinkType type = BLINK_SLOW);
	void Wink(eWinkType type, unsigned long reactiveCooldownMs = 2500);
	void AsymmetricBlink();
};

#endif

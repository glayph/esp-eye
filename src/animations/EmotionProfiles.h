/***************************************************
 * EmotionProfiles.h - 50 Expressive Emotion Profiles
 * Maps every eEmotions ID to entry, micro-expression, idle,
 * gaze bias, blink behavior, and interruption policy.
 ****************************************************/

#ifndef _EMOTION_PROFILES_H
#define _EMOTION_PROFILES_H

#include <Arduino.h>
#include "../../FaceEmotions.hpp"
#include "EyeBlink.h"

struct EmotionProfile {
	eEmotions Emotion;
	eBlinkType DefaultBlink;
	uint16_t BlinkMinMs;
	uint16_t BlinkMaxMs;
	uint16_t MicroIntervalMs;
	uint16_t TransitionMs;
	float Intensity;
	float GazeBiasX;
	float GazeBiasY;
	bool AllowRandomLook;
	bool AllowMicroSaccade;
	bool Interruptible;
};

const EmotionProfile& GetEmotionProfile(eEmotions emotion);

#endif

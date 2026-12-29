/***************************************************
 * SoundDetector.cpp - Non-blocking Loud-Sound Wake Detector
 ****************************************************/

#include "SoundDetector.h"
#include <math.h>

void SoundDetector::Begin(uint8_t pin) {
	Pin = pin;
	_initialized = true;
	_calibrated = false;
	_startMs = millis();
	_lastSampleMs = _startMs;
	_hitCount = 0;
	_latched = false;
#if defined(ARDUINO_ARCH_ESP32)
	pinMode(Pin, INPUT);
#endif
}

void SoundDetector::Update(Face& face) {
	if (!Enabled) return;
	if (!_initialized) Begin(Pin);

	unsigned long now = millis();
	if ((unsigned long)(now - _lastSampleMs) < SampleIntervalMs) return;
	_lastSampleMs = now;

#if defined(ARDUINO_ARCH_ESP32)
	uint16_t raw = (uint16_t)analogRead(Pin);
	if (FeedSample(raw, now)) {
		if (!WakeOnlyDuringSleep || face.AnimManager.IsSleeping()) {
			face.TriggerEvent(EVT_LOUD_NOISE);
		}
	}
#else
	(void)face;
#endif
}

bool SoundDetector::FeedSample(uint16_t rawSample, unsigned long nowMs) {
	if (!_initialized) {
		_initialized = true;
		_startMs = nowMs;
		_dcMean = (float)rawSample;
	}

	float x = (float)rawSample;
	// Track slow DC baseline (supports both biased mics ~2048 and 0-based envelope sensors)
	_dcMean = _dcMean * 0.96f + x * 0.04f;
	float energy = fabsf(x - _dcMean);
	_lastEnergy = energy;

	if (!_calibrated) {
		_noiseFloor = _noiseFloor * 0.85f + energy * 0.15f;
		if ((unsigned long)(nowMs - _startMs) >= CalibrationMs) {
			_calibrated = true;
		}
		return false;
	}

	float dynamicThresh = _noiseFloor * NoiseFloorMultiplier;
	float triggerThresh = (dynamicThresh > MinAbsoluteDelta) ? dynamicThresh : MinAbsoluteDelta;
	float releaseThresh = triggerThresh * HysteresisRatio;

	// Hysteresis reset once sound subsides
	if (_latched) {
		if (energy < releaseThresh) {
			_latched = false;
		}
		return false;
	}

	// Only adapt ambient noise floor during quiet periods so loud sounds don't raise the floor
	if (energy < triggerThresh * 0.8f) {
		_noiseFloor = _noiseFloor * 0.985f + energy * 0.015f;
		if (_noiseFloor < 8.0f) _noiseFloor = 8.0f;
	}

	// Cooldown check
	if (_lastTriggerMs != 0 && (unsigned long)(nowMs - _lastTriggerMs) < CooldownMs) {
		return false;
	}

	// Validation window + spike rejection
	if (energy >= triggerThresh) {
		if (_hitCount == 0 || (unsigned long)(nowMs - _firstHitMs) > ValidationWindowMs) {
			_firstHitMs = nowMs;
			_hitCount = 1;
		} else {
			_hitCount++;
		}

		if (_hitCount >= RequiredHits) {
			_hitCount = 0;
			_latched = true;
			_lastTriggerMs = nowMs;
			return true;
		}
	} else if (_hitCount > 0 && (unsigned long)(nowMs - _firstHitMs) > ValidationWindowMs) {
		_hitCount = 0;
	}

	return false;
}

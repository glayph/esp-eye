/***************************************************
 * SoundDetector.h - Non-blocking Loud-Sound Wake Detector
 * Estimates ambient DC baseline & noise floor, rejects isolated
 * electrical spikes via a validation window, and applies hysteresis
 * and cooldown before emitting EVT_LOUD_NOISE.
 *
 * Hardware note: Requires an amplified analog microphone or analog
 * sound sensor module wired to an ADC1-capable ESP32 pin (e.g. GPIO 34).
 * Bare unamplified mic capsules cannot reliably drive an ADC pin directly.
 ****************************************************/

#ifndef _SOUND_DETECTOR_H
#define _SOUND_DETECTOR_H

#include <Arduino.h>
#include "../../Common.h"
#include "../../Face.h"

class SoundDetector {
public:
	bool Enabled = (ENABLE_SOUND_WAKE != 0);
	uint8_t Pin = SOUND_SENSOR_PIN;

	// Sampling & calibration
	unsigned long SampleIntervalMs = 10;     // 100 Hz non-blocking poll
	unsigned long CalibrationMs = 800;       // Initial baseline settling time

	// Detection thresholds (12-bit ADC scale 0..4095)
	float MinAbsoluteDelta = 260.0f;         // Minimum AC deviation above DC baseline
	float NoiseFloorMultiplier = 3.2f;       // Must exceed noiseFloor * multiplier
	float HysteresisRatio = 0.65f;           // Release below threshold * HysteresisRatio

	// Spike rejection & cooldown
	uint8_t RequiredHits = 3;                // Consecutive/windowed hits needed
	unsigned long ValidationWindowMs = 90;   // Window for RequiredHits
	unsigned long CooldownMs = 3000;         // Minimum ms between triggers
	bool WakeOnlyDuringSleep = false;        // If true, only emits EVT_LOUD_NOISE while sleeping

	void Begin(uint8_t pin = SOUND_SENSOR_PIN);
	void Update(Face& face);

	// Host-testable / external-ADC entry point; returns true if loud sound triggered
	bool FeedSample(uint16_t rawSample, unsigned long nowMs);

	float GetDcBaseline() const { return _dcMean; }
	float GetNoiseFloor() const { return _noiseFloor; }
	float GetLastEnergy() const { return _lastEnergy; }
	bool IsCalibrated() const { return _calibrated; }

private:
	bool _initialized = false;
	bool _calibrated = false;
	unsigned long _startMs = 0;
	unsigned long _lastSampleMs = 0;
	unsigned long _lastTriggerMs = 0;
	unsigned long _firstHitMs = 0;
	uint8_t _hitCount = 0;
	bool _latched = false;

	float _dcMean = 2048.0f;
	float _noiseFloor = 25.0f;
	float _lastEnergy = 0.0f;
};

#endif

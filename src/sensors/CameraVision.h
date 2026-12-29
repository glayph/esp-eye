/***************************************************
 * CameraVision.h - Zero-Heap Multi-Target 2D Kalman
 * Filter & Attention Engine for ESP32 Eyes
 *
 * Backward-compatible API:
 *   - eFOMOPriority (LOW=1, MID=2, HIGH=3)
 *   - FOMODetection
 *   - CameraVision::OnFOMODetections(Face&, const FOMODetection*, uint8_t)
 *
 * Redesign highlights:
 *   - Fixed zero-heap pool of MAX_TRACKS = 4 tracks
 *   - Per-track decoupled 2D constant-velocity Kalman filter
 *     [x, y, vx, vy] with exact 2x2 coupled covariance per axis
 *   - Clamped dt (0.01s .. 0.25s) via micros() + millis() timeouts
 *   - Predict(dt) runs even on missing-detection frames for smooth coasting
 *   - Greedy nearest-neighbor association with GATE_DIST = 0.42f
 *   - Multi-factor Attention Scoring Engine (priority, confidence,
 *     center bias, motion/novelty bonus, +0.55f lock hysteresis)
 *   - Expressive triggers: Double-Take, Searching (lost >= 800ms),
 *     Wake-on-Presence, Soft-Knee FOV gaze tracking
 *   - Full diagnostics getters (track count, lock ID, vx/vy, etc.)
 ****************************************************/

#ifndef _CAMERA_VISION_H
#define _CAMERA_VISION_H

#include <Arduino.h>
#include <math.h>
#include <stdint.h>
#include "../../Common.h"
#include "../../Face.h"

enum eFOMOPriority : uint8_t {
	FOMO_PRIO_LOW  = 1,
	FOMO_PRIO_MID  = 2,
	FOMO_PRIO_HIGH = 3
};

struct FOMODetection {
	float X = 0.0f;          // Normalized centroid [-1.0 (right) .. +1.0 (left)]
	float Y = 0.0f;          // Normalized centroid [-1.0 (down)  .. +1.0 (up)]
	float Confidence = 0.0f; // [0.0 .. 1.0]
	eFOMOPriority Priority = FOMO_PRIO_LOW;
	uint8_t ClassId = 0;
	const char* Label = "object";
};

class CameraVision {
public:
	static constexpr uint8_t MAX_TRACKS = 4;
	static constexpr uint8_t MAX_TRACKED_TARGETS = MAX_TRACKS; // Legacy alias
	static constexpr float GATE_DIST = 0.42f;
	static constexpr float MIN_DT_SEC = 0.01f;
	static constexpr float MAX_DT_SEC = 0.25f;
	static constexpr float LOCK_HYSTERESIS_BONUS = 0.55f;
	static constexpr unsigned long SEARCH_LOCK_MIN_MS = 800;

	// Configuration parameters
	bool Enabled = (ENABLE_CAMERA != 0);
	float MinConfidence = 0.34f;
	float LowPrioMinConfidence = 0.55f;
	float GazeGainX = 0.68f;        // Prevents excessive side-eye at frame edges
	float GazeGainY = 0.62f;
	float Deadzone = 0.03f;         // Suppresses tiny center jitter
	unsigned long LostTimeoutMs = 1500;
	unsigned long NoticeCooldownMs = 6000;

	// Kalman tuning parameters
	float ProcessAccelVar = 1.8f;   // Acceleration noise variance (rad/s^2)^2 equiv
	float MeasNoiseBase = 0.028f;   // Base centroid measurement variance
	float CoastVelocityDamp = 0.90f;// Per-second velocity damping when missing
	float MaxSpeed = 2.5f;          // Normalized units / second clamp

	// Presence-based wake from sleep (not eye-contact detection)
	bool WakeOnPresence = true;
	float WakeConfidence = 0.58f;
	uint8_t WakeFramesRequired = 3;
	unsigned long WakeCooldownMs = 4000;

	// Feed simultaneous FOMO detections; supports nullptr/0 for coasting frames
	void OnFOMODetections(Face& face, const FOMODetection* detections, uint8_t count) {
		if (!Enabled) {
			_wakeConsecutiveFrames = 0;
			return;
		}

		unsigned long nowMs = millis();
		uint32_t nowUs = micros();
		float dt = ComputeDtSeconds(nowUs);

		// 1. Predict all active tracks smoothly (even when detections are missing)
		for (uint8_t i = 0; i < MAX_TRACKS; ++i) {
			if (!_tracks[i].active) continue;
			_tracks[i].matchedThisFrame = false;
			_tracks[i].kf.Predict(dt, ProcessAccelVar, MaxSpeed);
			_tracks[i].ageMs = (unsigned long)(nowMs - _tracks[i].createdMs);
		}

		// 2. Filter valid incoming detections (zero heap, fixed stack array)
		uint8_t validIdx[MAX_TRACKS];
		uint8_t validCount = 0;
		bool matchedDet[MAX_TRACKS] = {};

		if (detections != nullptr && count > 0) {
			uint8_t limit = (count > MAX_TRACKS) ? MAX_TRACKS : count;
			for (uint8_t i = 0; i < limit; ++i) {
				const FOMODetection& d = detections[i];
				if (d.Confidence < MinConfidence) continue;
				if (d.Priority == FOMO_PRIO_LOW && d.Confidence < LowPrioMinConfidence) continue;
				if (validCount < MAX_TRACKS) {
					validIdx[validCount++] = i;
				}
			}
		}

		// 3. Greedy nearest-neighbor track association with gate distance
		AssociateDetections(detections, validIdx, validCount, matchedDet, nowMs);

		// 4. Mark unmatched tracks as missed, apply gentle coast damping, and expire stale ones
		ExpireAndMaintainTracks(face, nowMs, dt);

		// 5. Spawn new tracks for unmatched valid detections
		if (detections != nullptr && validCount > 0) {
			for (uint8_t v = 0; v < validCount; ++v) {
				if (matchedDet[v]) continue;
				const FOMODetection& d = detections[validIdx[v]];
				SpawnTrack(d, nowMs);
			}
		}

		// 6. Sleep wake-up state machine (requires multi-frame high-confidence presence)
		if (face.AnimManager.IsSleeping()) {
			HandleSleepPresence(face, detections, validIdx, validCount, nowMs);
			return;
		}
		_wakeConsecutiveFrames = 0;

		// 7. Attention Scoring Engine across confirmed active tracks
		int8_t bestSlot = SelectBestConfirmedTrack();
		if (bestSlot < 0) {
			_isTracking = false;
			return;
		}

		Track& locked = _tracks[bestSlot];
		bool newlyLocked = (!_isTracking || locked.id != _lockedTrackId);
		if (newlyLocked) {
			_lockedTrackId = locked.id;
			_lockStartMs = nowMs;
		}

		float predX = ClampF(locked.kf.x, -1.0f, 1.0f);
		float predY = ClampF(locked.kf.y, -1.0f, 1.0f);

		// Soft-knee FOV gaze compression so edge targets don't cause extreme side-eye
		float mappedX = MapNaturalGaze(predX, GazeGainX);
		float mappedY = MapNaturalGaze(predY, GazeGainY);

		// Subtle adaptive smoothing over Kalman estimate for silky OLED output
		float diff = fabsf(mappedX - _smoothX) + fabsf(mappedY - _smoothY);
		float alpha = (diff > 0.25f) ? 0.45f : 0.28f;
		_smoothX = _smoothX * (1.0f - alpha) + mappedX * alpha;
		_smoothY = _smoothY * (1.0f - alpha) + mappedY * alpha;

		_velX = locked.kf.vx;
		_velY = locked.kf.vy;
		_lastConf = locked.confidence;
		_lastPrio = locked.priority;
		_isTracking = true;

		// 8. Expressive state machine triggers
		if (newlyLocked && locked.priority == FOMO_PRIO_HIGH &&
		    (_lastNoticeMs == 0 || (unsigned long)(nowMs - _lastNoticeMs) >= NoticeCooldownMs)) {
			_lastNoticeMs = nowMs;
			face.PlayDoubleTakeAnimation(_smoothX, _smoothY);
		} else {
			face.PlayEyeTrackingAnimation(_smoothX, _smoothY);
		}
	}

	// Reset all tracking state cleanly
	void Reset() {
		for (uint8_t i = 0; i < MAX_TRACKS; ++i) {
			_tracks[i] = Track{};
		}
		_lockedTrackId = 0;
		_lockStartMs = 0;
		_smoothX = 0.0f;
		_smoothY = 0.0f;
		_velX = 0.0f;
		_velY = 0.0f;
		_lastConf = 0.0f;
		_lastPrio = FOMO_PRIO_LOW;
		_wakeConsecutiveFrames = 0;
		_isTracking = false;
		_hasTimestamp = false;
	}

	// ---------------------------------------------------------------
	// Diagnostics Getters
	// ---------------------------------------------------------------
	uint8_t GetActiveTrackCount() const {
		uint8_t n = 0;
		for (uint8_t i = 0; i < MAX_TRACKS; ++i) {
			if (_tracks[i].active) ++n;
		}
		return n;
	}

	uint16_t GetLockedTrackId() const { return _lockedTrackId; }
	float GetVelocityX() const { return _velX; }
	float GetVelocityY() const { return _velY; }
	bool IsTracking() const { return _isTracking; }
	float GetLastX() const { return _smoothX; }
	float GetLastY() const { return _smoothY; }
	float GetLastConfidence() const { return _lastConf; }
	eFOMOPriority GetLastPriority() const { return _lastPrio; }

private:
	// Decoupled 2D Constant-Velocity Kalman Filter with exact 2x2 coupled covariance per axis
	struct Kalman2D {
		// State: [x, y, vx, vy]
		float x = 0.0f;
		float y = 0.0f;
		float vx = 0.0f;
		float vy = 0.0f;

		// Coupled 2x2 covariance for X-axis: [[px, pxvx], [pxvx, pvx]]
		float px = 0.08f;
		float pvx = 0.60f;
		float pxvx = 0.0f;

		// Coupled 2x2 covariance for Y-axis: [[py, pyvy], [pyvy, pvy]]
		float py = 0.08f;
		float pvy = 0.60f;
		float pyvy = 0.0f;

		void Init(float initX, float initY) {
			x = initX;
			y = initY;
			vx = 0.0f;
			vy = 0.0f;
			px = 0.08f;
			pvx = 0.60f;
			pxvx = 0.0f;
			py = 0.08f;
			pvy = 0.60f;
			pyvy = 0.0f;
		}

		void Predict(float dt, float accelVar, float maxSpeed) {
			float dt2 = dt * dt;
			float dt3 = dt2 * dt;
			float dt4 = dt2 * dt2;

			// Constant-velocity process noise matrix Q for white-noise acceleration
			float qPos = 0.25f * dt4 * accelVar;
			float qCross = 0.50f * dt3 * accelVar;
			float qVel = dt2 * accelVar;

			// X axis state & covariance prediction
			x = ClampF(x + vx * dt, -1.2f, 1.2f);
			vx = ClampF(vx, -maxSpeed, maxSpeed);
			float newPx = px + 2.0f * dt * pxvx + dt2 * pvx + qPos;
			float newPxvx = pxvx + dt * pvx + qCross;
			float newPvx = pvx + qVel;
			px = newPx;
			pxvx = newPxvx;
			pvx = newPvx;

			// Y axis state & covariance prediction
			y = ClampF(y + vy * dt, -1.2f, 1.2f);
			vy = ClampF(vy, -maxSpeed, maxSpeed);
			float newPy = py + 2.0f * dt * pyvy + dt2 * pvy + qPos;
			float newPyvy = pyvy + dt * pvy + qCross;
			float newPvy = pvy + qVel;
			py = newPy;
			pyvy = newPyvy;
			pvy = newPvy;
		}

		void Update(float measX, float measY, float rMeas, float maxSpeed) {
			UpdateAxis(measX, rMeas, maxSpeed, x, vx, px, pxvx, pvx);
			UpdateAxis(measY, rMeas, maxSpeed, y, vy, py, pyvy, pvy);
		}

		void DampVelocity(float factor) {
			vx *= factor;
			vy *= factor;
		}

	private:
		static void UpdateAxis(float meas, float rMeas, float maxSpeed,
		                       float& pos, float& vel,
		                       float& p00, float& p01, float& p11) {
			float innov = meas - pos;
			float s = p00 + rMeas;
			if (s < 1e-6f) s = 1e-6f;

			float k0 = p00 / s;
			float k1 = p01 / s;

			pos = ClampF(pos + k0 * innov, -1.2f, 1.2f);
			vel = ClampF(vel + k1 * innov, -maxSpeed, maxSpeed);

			float newP00 = (1.0f - k0) * p00;
			float newP01 = (1.0f - k0) * p01;
			float newP11 = p11 - k1 * p01;

			p00 = (newP00 > 1e-5f) ? newP00 : 1e-5f;
			p01 = newP01;
			p11 = (newP11 > 1e-5f) ? newP11 : 1e-5f;
		}
	};

	struct Track {
		bool active = false;
		bool confirmed = false;
		bool matchedThisFrame = false;
		uint16_t id = 0;
		uint8_t classId = 0;
		eFOMOPriority priority = FOMO_PRIO_LOW;
		float confidence = 0.0f;
		uint16_t hits = 0;
		uint16_t misses = 0;
		unsigned long createdMs = 0;
		unsigned long lastSeenMs = 0;
		unsigned long ageMs = 0;
		Kalman2D kf;
	};

	Track _tracks[MAX_TRACKS];
	uint16_t _nextTrackId = 1;
	uint16_t _lockedTrackId = 0;
	unsigned long _lockStartMs = 0;

	float _smoothX = 0.0f;
	float _smoothY = 0.0f;
	float _velX = 0.0f;
	float _velY = 0.0f;
	float _lastConf = 0.0f;
	eFOMOPriority _lastPrio = FOMO_PRIO_LOW;

	unsigned long _lastNoticeMs = 0;
	unsigned long _lastWakeMs = 0;
	uint32_t _lastUpdateUs = 0;
	bool _hasTimestamp = false;
	uint8_t _wakeConsecutiveFrames = 0;
	bool _isTracking = false;

	static float ClampF(float v, float lo, float hi) {
		if (v < lo) return lo;
		if (v > hi) return hi;
		return v;
	}

	float ComputeDtSeconds(uint32_t nowUs) {
		if (!_hasTimestamp) {
			_hasTimestamp = true;
			_lastUpdateUs = nowUs;
			return MIN_DT_SEC;
		}
		uint32_t deltaUs = (uint32_t)(nowUs - _lastUpdateUs);
		_lastUpdateUs = nowUs;
		float dt = (float)deltaUs * 1e-6f;
		return ClampF(dt, MIN_DT_SEC, MAX_DT_SEC);
	}

	void AssociateDetections(const FOMODetection* detections,
	                         const uint8_t* validIdx, uint8_t validCount,
	                         bool* matchedDet, unsigned long nowMs) {
		if (detections == nullptr || validCount == 0) return;

		bool matchedTrack[MAX_TRACKS] = {};

		// Greedy global nearest-neighbor matching inside GATE_DIST
		while (true) {
			int8_t bestTrack = -1;
			int8_t bestValid = -1;
			float bestDist = GATE_DIST;

			for (uint8_t t = 0; t < MAX_TRACKS; ++t) {
				if (!_tracks[t].active || matchedTrack[t]) continue;
				for (uint8_t v = 0; v < validCount; ++v) {
					if (matchedDet[v]) continue;
					const FOMODetection& d = detections[validIdx[v]];
					float dx = d.X - _tracks[t].kf.x;
					float dy = d.Y - _tracks[t].kf.y;
					float dist = sqrtf(dx * dx + dy * dy);
					if (dist <= bestDist) {
						bestDist = dist;
						bestTrack = (int8_t)t;
						bestValid = (int8_t)v;
					}
				}
			}

			if (bestTrack < 0 || bestValid < 0) break;

			matchedTrack[bestTrack] = true;
			matchedDet[bestValid] = true;

			Track& tr = _tracks[bestTrack];
			const FOMODetection& det = detections[validIdx[bestValid]];
			float rMeas = MeasNoiseBase / fmaxf(0.25f, det.Confidence);

			tr.kf.Update(det.X, det.Y, rMeas, MaxSpeed);
			tr.confidence = tr.confidence * 0.4f + det.Confidence * 0.6f;
			tr.priority = det.Priority;
			tr.classId = det.ClassId;
			if (tr.hits < 65535) tr.hits++;
			tr.misses = 0;
			tr.confirmed = (tr.hits >= 2);
			tr.matchedThisFrame = true;
			tr.lastSeenMs = nowMs;
			tr.ageMs = (unsigned long)(nowMs - tr.createdMs);
		}
	}

	void ExpireAndMaintainTracks(Face& face, unsigned long nowMs, float dt) {
		float damp = ClampF(1.0f - (1.0f - CoastVelocityDamp) * dt * 4.0f, 0.70f, 1.0f);

		for (uint8_t i = 0; i < MAX_TRACKS; ++i) {
			Track& tr = _tracks[i];
			if (!tr.active) continue;

			if (!tr.matchedThisFrame) {
				if (tr.misses < 65535) tr.misses++;
				tr.kf.DampVelocity(damp);
			}

			if ((unsigned long)(nowMs - tr.lastSeenMs) > LostTimeoutMs) {
				bool wasLocked = (_isTracking && tr.id == _lockedTrackId);
				unsigned long lockedDurationMs = (unsigned long)(nowMs - _lockStartMs);
				tr.active = false;
				tr.confirmed = false;
				if (wasLocked) {
					float lastX = _smoothX;
					float lastY = _smoothY;
					_lockedTrackId = 0;
					_velX = 0.0f;
					_velY = 0.0f;
					_isTracking = false;
					if (!face.AnimManager.IsSleeping() && lockedDurationMs >= SEARCH_LOCK_MIN_MS) {
						face.PlaySearchingAnimation(lastX, lastY);
					}
				}
			}
		}
	}

	void SpawnTrack(const FOMODetection& d, unsigned long nowMs) {
		int8_t slot = -1;
		for (uint8_t i = 0; i < MAX_TRACKS; ++i) {
			if (!_tracks[i].active) {
				slot = (int8_t)i;
				break;
			}
		}

		// If pool is full, evict lowest-value non-locked track (prefer unconfirmed or high misses)
		if (slot < 0) {
			float worstScore = 1e9f;
			for (uint8_t i = 0; i < MAX_TRACKS; ++i) {
				if (_tracks[i].id == _lockedTrackId) continue;
				float s = (float)_tracks[i].priority * 1.6f
				        + (_tracks[i].confirmed ? 0.8f : 0.0f)
				        - (float)_tracks[i].misses * 0.1f;
				if (s < worstScore) {
					worstScore = s;
					slot = (int8_t)i;
				}
			}
		}
		if (slot < 0) return;

		uint16_t id = _nextTrackId++;
		if (_nextTrackId == 0) _nextTrackId = 1; // Reserve 0 for "no track"

		Track& tr = _tracks[slot];
		tr.active = true;
		tr.confirmed = false;
		tr.matchedThisFrame = true;
		tr.id = id;
		tr.classId = d.ClassId;
		tr.priority = d.Priority;
		tr.confidence = d.Confidence;
		tr.hits = 1;
		tr.misses = 0;
		tr.createdMs = nowMs;
		tr.lastSeenMs = nowMs;
		tr.ageMs = 0;
		tr.kf.Init(d.X, d.Y);
	}

	int8_t SelectBestConfirmedTrack() const {
		int8_t bestSlot = -1;
		float bestScore = -1e9f;

		for (uint8_t i = 0; i < MAX_TRACKS; ++i) {
			const Track& tr = _tracks[i];
			if (!tr.active || !tr.confirmed) continue;

			float centerDist = sqrtf(tr.kf.x * tr.kf.x + tr.kf.y * tr.kf.y);
			float centerBias = (1.0f - fminf(1.0f, centerDist)) * 0.35f;

			float speed = sqrtf(tr.kf.vx * tr.kf.vx + tr.kf.vy * tr.kf.vy);
			float motionBonus = fminf(1.0f, speed / 1.5f) * 0.45f;

			float missPenalty = fminf(0.40f, (float)tr.misses * 0.05f);

			float score = (float)tr.priority * 1.6f
			            + tr.confidence
			            + centerBias
			            + motionBonus
			            - missPenalty;

			// Lock hysteresis prevents ping-ponging between similar targets
			if (tr.id == _lockedTrackId) {
				score += LOCK_HYSTERESIS_BONUS;
			}

			if (score > bestScore) {
				bestScore = score;
				bestSlot = (int8_t)i;
			}
		}

		return bestSlot;
	}

	void HandleSleepPresence(Face& face, const FOMODetection* detections,
	                         const uint8_t* validIdx, uint8_t validCount,
	                         unsigned long nowMs) {
		bool highPresence = false;
		if (WakeOnPresence && detections != nullptr && validCount > 0) {
			for (uint8_t v = 0; v < validCount; ++v) {
				const FOMODetection& d = detections[validIdx[v]];
				if (d.Priority >= FOMO_PRIO_MID && d.Confidence >= WakeConfidence) {
					highPresence = true;
					break;
				}
			}
		}

		if (highPresence) {
			_wakeConsecutiveFrames++;
			if (_wakeConsecutiveFrames >= WakeFramesRequired &&
			    (_lastWakeMs == 0 || (unsigned long)(nowMs - _lastWakeMs) >= WakeCooldownMs)) {
				_wakeConsecutiveFrames = 0;
				_lastWakeMs = nowMs;
				face.TriggerEvent(EVT_WAKE_UP);
			}
		} else {
			_wakeConsecutiveFrames = 0;
		}
	}

	float MapNaturalGaze(float v, float gain) const {
		if (fabsf(v) < Deadzone) return 0.0f;
		float compressed = (v * gain) / (1.0f + 0.20f * fabsf(v));
		return ClampF(compressed, -1.0f, 1.0f);
	}
};

#endif

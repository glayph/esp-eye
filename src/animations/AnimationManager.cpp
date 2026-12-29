/***************************************************
 * AnimationManager.cpp - Zero-Heap Bitmap Animation Coordinator
 * Delegates all animation playback directly to BitmapPlayer using
 * the PackBits RLE sequences registered in BitmapRegistry.h.
 * Includes adaptive blink-wipe transitions and strict blink suppression
 * so spontaneous blinks never interrupt active expressions.
 ****************************************************/

#include "AnimationManager.h"
#include "BitmapRegistry.h"
#include "../../Face.h"

AnimationManager::AnimationManager(Face& face) : _face(face) {}

bool AnimationManager::IsIdleAnimation(eAnimationId id) {
	return id == ANIM_NONE || id == ANIM_SMOOTH_IDLE || id == ANIM_IDLE_BREATHING;
}

eAnimationPriority AnimationManager::DefaultPriorityFor(eAnimationId id) const {
	switch (id) {
		case ANIM_NONE:
		case ANIM_SMOOTH_IDLE:
			return ANIM_PRIORITY_BACKGROUND;
		case ANIM_IDLE_BREATHING:
		case ANIM_NATURAL_BLINK:
		case ANIM_MICRO_SACCADE:
		case ANIM_CURIOUS_LOOKING:
		case ANIM_EYE_TRACKING:
			return ANIM_PRIORITY_NATURAL;
		case ANIM_STARTUP:
		case ANIM_WAKE_UP:
		case ANIM_SLEEP:
			return ANIM_PRIORITY_WAKE_STARTUP;
		case ANIM_SHOCKED:
		case ANIM_SURPRISED:
		case ANIM_SURPRISE_TO_HAPPY:
		case ANIM_DOUBLE_TAKE:
		case ANIM_EXCITED:
		case ANIM_PLAYFUL:
		case ANIM_WINK_LEFT:
		case ANIM_WINK_RIGHT:
			return ANIM_PRIORITY_INTERACTION;
		case ANIM_GLITCH_ERROR:
			return ANIM_PRIORITY_EMERGENCY;
		default:
			return ANIM_PRIORITY_EMOTION;
	}
}

bool AnimationManager::ShouldWipeBetween(eAnimationId from, eAnimationId to) const {
	if (from == ANIM_NONE || from == to) return false;
	// Skip wipe for direct emotional/state continuations or blinks
	if (to == ANIM_NATURAL_BLINK || from == ANIM_NATURAL_BLINK) return false;
	if (from == ANIM_SLEEP && to == ANIM_WAKE_UP) return false;
	if (from == ANIM_WAKE_UP && IsIdleAnimation(to)) return false;
	if (from == ANIM_SURPRISED && to == ANIM_SURPRISE_TO_HAPPY) return false;
	if (from == ANIM_STARTUP && IsIdleAnimation(to)) return false;
	return true;
}

void AnimationManager::SetBaseEmotion(eEmotions emotion, bool applyProfile) {
	_baseEmotion = emotion;
	if (applyProfile) {
		ApplyEmotionProfile(emotion);
	}
}

void AnimationManager::ApplyEmotionProfile(eEmotions emotion) {
	const EmotionProfile& prof = GetEmotionProfile(emotion);
	_face.Blink.SetPreferredProfile(prof.DefaultBlink, prof.BlinkMinMs, prof.BlinkMaxMs);
	const bool micro = _face.Look.MicroMovements && prof.AllowMicroSaccade;
	_face.LeftEye.Pupil.MicroSaccadesEnabled = micro;
	_face.RightEye.Pupil.MicroSaccadesEnabled = micro;
	_face.Look.Activity = prof.AllowRandomLook ? 1.0f : 0.4f;
	_face.Look.SetHome(prof.GazeBiasX, prof.GazeBiasY);
}

bool AnimationManager::Play(eAnimationId id, float intensity, float speedScale, bool force) {
	AnimationOptions opts;
	opts.Intensity = intensity;
	opts.SpeedScale = speedScale;
	opts.Priority = DefaultPriorityFor(id);
	opts.Force = force;
	opts.AllowTransition = true;
	return Play(id, opts);
}

bool AnimationManager::Play(eAnimationId id, const AnimationOptions& opts) {
	eAnimationPriority reqPriority = opts.Priority;
	if (!opts.Force && _current != ANIM_NONE && reqPriority < _priority) {
		return false;
	}

	if (id == ANIM_NONE) {
		Stop(false);
		return true;
	}

	const BitmapAnimSeq* seq = GetBitmapSequence(id);
	if (seq == nullptr) {
		return false;
	}

	// Cancel any pending double/triple/asymmetric/wink blink timers immediately
	// so they never fire inside the new animation.
	if (!IsIdleAnimation(id)) {
		_face.Blink.CancelPending();
	}

	bool enableWipe = opts.AllowTransition && ShouldWipeBetween(_current, id);
	_current = id;
	_priority = reqPriority;
	_face.BmpPlayer.SetSpeedScale(opts.SpeedScale);
	return _face.BmpPlayer.TransitionTo(seq, enableWipe);
}

bool AnimationManager::Enqueue(eAnimationId id, eAnimationPriority prio, float speed) {
	if (id == ANIM_NONE) {
		return false;
	}
	if (GetBitmapSequence(id) == nullptr) {
		return false;
	}

	if (speed < 0.25f) {
		speed = 0.25f;
	} else if (speed > 3.0f) {
		speed = 3.0f;
	}

	if (_qCount < QUEUE_CAPACITY) {
		_queue[_qTail].id = id;
		_queue[_qTail].priority = prio;
		_queue[_qTail].speed = speed;
		_qTail = static_cast<uint8_t>((_qTail + 1U) % QUEUE_CAPACITY);
		_qCount++;
		return true;
	}

	// Queue full: preempt the lowest-priority queued item if incoming priority is higher.
	uint8_t lowestSlot = _qHead;
	eAnimationPriority lowestPrio = _queue[_qHead].priority;
	for (uint8_t i = 1; i < _qCount; ++i) {
		uint8_t slot = static_cast<uint8_t>((_qHead + i) % QUEUE_CAPACITY);
		if (_queue[slot].priority < lowestPrio) {
			lowestPrio = _queue[slot].priority;
			lowestSlot = slot;
		}
	}

	if (prio > lowestPrio) {
		_queue[lowestSlot].id = id;
		_queue[lowestSlot].priority = prio;
		_queue[lowestSlot].speed = speed;
		return true;
	}

	return false;
}

void AnimationManager::ClearQueue() {
	_qHead = 0;
	_qTail = 0;
	_qCount = 0;
}

bool AnimationManager::DequeueHighest(AnimQueueItem& outItem) {
	if (_qCount == 0) {
		return false;
	}

	// Pick highest priority; FIFO tie-break (strict '>' keeps earliest item).
	uint8_t bestOffset = 0;
	eAnimationPriority bestPrio = _queue[_qHead].priority;
	for (uint8_t i = 1; i < _qCount; ++i) {
		uint8_t slot = static_cast<uint8_t>((_qHead + i) % QUEUE_CAPACITY);
		if (_queue[slot].priority > bestPrio) {
			bestPrio = _queue[slot].priority;
			bestOffset = i;
		}
	}

	uint8_t bestSlot = static_cast<uint8_t>((_qHead + bestOffset) % QUEUE_CAPACITY);
	outItem = _queue[bestSlot];

	// Shift subsequent items left in the ring to preserve FIFO ordering.
	for (uint8_t i = bestOffset; i + 1U < _qCount; ++i) {
		uint8_t dst = static_cast<uint8_t>((_qHead + i) % QUEUE_CAPACITY);
		uint8_t src = static_cast<uint8_t>((_qHead + i + 1U) % QUEUE_CAPACITY);
		_queue[dst] = _queue[src];
	}

	_qCount--;
	_qTail = static_cast<uint8_t>((_qHead + _qCount) % QUEUE_CAPACITY);
	return true;
}

void AnimationManager::Stop(bool returnToIdle) {
	_face.BmpPlayer.Stop();
	if (returnToIdle) {
		ReturnToIdle(false);
	} else {
		_current = ANIM_NONE;
		_priority = ANIM_PRIORITY_BACKGROUND;
	}
}

void AnimationManager::ReturnToIdle(bool resetBaseEmotion) {
	bool wasNonIdle = !IsIdleAnimation(_current);
	_face.BmpPlayer.Stop();
	if (resetBaseEmotion) {
		_baseEmotion = eEmotions::Normal;
	}
	_current = ANIM_NONE;
	_priority = ANIM_PRIORITY_BACKGROUND;
	if (wasNonIdle) {
		_face.Blink.SuppressFor(POST_ANIM_BLINK_COOLDOWN_MS);
	}
	_face.Behavior.GoToEmotion(_baseEmotion);
	const EmotionProfile& prof = GetEmotionProfile(_baseEmotion);
	_face.Look.SetHome(prof.GazeBiasX, prof.GazeBiasY, true, 240);
	_face.Look.Rearm();
}

void AnimationManager::SetTrackingTarget(float x, float y) {
	_trackX = (x < -1.0f) ? -1.0f : (x > 1.0f ? 1.0f : x);
	_trackY = (y < -1.0f) ? -1.0f : (y > 1.0f ? 1.0f : y);
	if (_current != ANIM_EYE_TRACKING) {
		Play(ANIM_EYE_TRACKING);
	}
	_face.Look.TrackAt(_trackX, _trackY);
}

void AnimationManager::TriggerDoubleTake(float x, float y) {
	_trackX = (x < -1.0f) ? -1.0f : (x > 1.0f ? 1.0f : x);
	_trackY = (y < -1.0f) ? -1.0f : (y > 1.0f ? 1.0f : y);
	Play(ANIM_DOUBLE_TAKE);
}

void AnimationManager::TriggerSearching(float lastX, float lastY) {
	_trackX = (lastX < -1.0f) ? -1.0f : (lastX > 1.0f ? 1.0f : lastX);
	_trackY = (lastY < -1.0f) ? -1.0f : (lastY > 1.0f ? 1.0f : lastY);
	Play(ANIM_SEARCHING);
}

void AnimationManager::SetListening(bool active) {
	if (active) {
		Play(ANIM_LISTENING);
	} else if (_current == ANIM_LISTENING) {
		ReturnToIdle(false);
	}
}

void AnimationManager::SetSleeping(bool active) {
	if (active) {
		Play(ANIM_SLEEP);
	} else if (_current == ANIM_SLEEP) {
		Play(ANIM_WAKE_UP);
	}
}

void AnimationManager::SetCharging(bool active) {
	if (active) {
		Play(ANIM_CHARGING);
	} else if (_current == ANIM_CHARGING) {
		ReturnToIdle(false);
	}
}

void AnimationManager::SetSpeaking(bool active) {
	_speaking = active;
	if (!active) {
		_hasSpeechTelemetry = false;
	}
}

void AnimationManager::SetSpeechTelemetry(float amp, float normPitch, bool onset, eEmotions emo) {
	(void)onset;
	_hasSpeechTelemetry = true;
	_speechAmp = _speechAmp * 0.52f + amp * 0.48f;
	_speechPitch = _speechPitch * 0.65f + normPitch * 0.35f;
	_speechEmo = emo;
}

void AnimationManager::SetMusicMode(bool active) {
	_musicMode = active;
	if (active) {
		Play(ANIM_MUSIC_DANCE);
	} else if (_current == ANIM_MUSIC_DANCE) {
		ReturnToIdle(false);
	}
}

void AnimationManager::SetLowBattery(bool active) {
	_lowBattery = active;
}

bool AnimationManager::BlocksRandomBehavior() const {
	return _current != ANIM_NONE && _current != ANIM_SMOOTH_IDLE;
}

bool AnimationManager::BlocksRandomLook() const {
	return !IsIdleAnimation(_current) && _current != ANIM_NATURAL_BLINK && _current != ANIM_MICRO_SACCADE;
}

bool AnimationManager::BlocksRandomBlink() const {
	// Strict allow-list: spontaneous random blink is ONLY allowed when idle.
	// Never interrupt ANY active bitmap animation (crying, dizzy, happy, love, sneeze, etc.).
	if (!IsIdleAnimation(_current)) {
		return true;
	}
	if (_face.BmpPlayer.IsTransitioning()) {
		return true;
	}
	return false;
}

void AnimationManager::Update() {
	if (!_face.BmpPlayer.IsPlaying()) {
		AnimQueueItem next;
		while (DequeueHighest(next)) {
			const BitmapAnimSeq* seq = GetBitmapSequence(next.id);
			if (seq != nullptr) {
				bool wipe = ShouldWipeBetween(_current, next.id);
				_current = next.id;
				_priority = next.priority;
				_face.BmpPlayer.SetSpeedScale(next.speed);
				if (_face.BmpPlayer.TransitionTo(seq, wipe)) {
					if (!IsIdleAnimation(next.id)) {
						_face.Blink.CancelPending();
					}
					return;
				}
			}
		}

		if (_current != ANIM_NONE) {
			bool wasNonIdle = !IsIdleAnimation(_current);
			if (_current == ANIM_STARTUP) {
				ReturnToIdle(true);
			} else if (_current == ANIM_WAKE_UP) {
				ReturnToIdle(false);
			} else {
				_current = ANIM_NONE;
				_priority = ANIM_PRIORITY_BACKGROUND;
				if (wasNonIdle) {
					_face.Blink.SuppressFor(POST_ANIM_BLINK_COOLDOWN_MS);
				}
			}
		}
	}
}

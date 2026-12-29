/***************************************************
 * AnimationManager.h - Zero-Heap Bitmap Animation Coordinator
 * Manages animation state, 6-level priorities, 4-slot preemption queue,
 * adaptive blink-wipe transitions, strict blink suppression, and
 * delegates playback directly to BitmapPlayer via BitmapRegistry.h.
 ****************************************************/

#ifndef _ANIMATIONMANAGER_h
#define _ANIMATIONMANAGER_h

#include <Arduino.h>
#include "Animations.h"
#include "EmotionProfiles.h"
#include "../../FaceEmotions.hpp"

class Face;

enum eAnimationId {
	ANIM_NONE = 0,
	ANIM_IDLE_BREATHING,
	ANIM_NATURAL_BLINK,
	ANIM_MICRO_SACCADE,
	ANIM_CURIOUS_LOOKING,
	ANIM_EYE_TRACKING,
	ANIM_EXCITED,
	ANIM_CURIOUS,
	ANIM_CONFUSED,
	ANIM_THINKING,
	ANIM_PLAYFUL,
	ANIM_SHY,
	ANIM_SUSPICIOUS,
	ANIM_SHOCKED,
	ANIM_SAD,
	ANIM_STARTUP,
	ANIM_SLEEP,
	ANIM_WAKE_UP,
	ANIM_LISTENING,
	ANIM_PROCESSING,
	ANIM_SCANNING,
	ANIM_SURPRISE_TO_HAPPY,
	ANIM_SMOOTH_IDLE,
	ANIM_SURPRISED,
	ANIM_HAPPY,
	ANIM_WINK_LEFT,
	ANIM_WINK_RIGHT,
	// Lifelike Animations
	ANIM_YAWN,
	ANIM_NOD_YES,
	ANIM_SHAKE_NO,
	ANIM_DOUBLE_TAKE,
	ANIM_SEARCHING,
	ANIM_CHARGING,
	// Multi-beat Signature Emotion Sequences
	ANIM_GLEE,
	ANIM_FRUSTRATED,
	ANIM_UNIMPRESSED,
	ANIM_SLEEPY,
	ANIM_SQUINT,
	ANIM_FURIOUS,
	ANIM_SCARED,
	// Bit-by-bit 3D OLED Premium Bitmap Animations
	ANIM_LOVE,
	ANIM_CRYING,
	ANIM_DIZZY,
	ANIM_LAUGHING,
	ANIM_SNEEZE,
	ANIM_IDEA,
	ANIM_MUSIC_DANCE,
	ANIM_GLITCH_ERROR,
	ANIM_DAYDREAM
};

enum eAnimationPriority {
	ANIM_PRIORITY_BACKGROUND   = 0,
	ANIM_PRIORITY_NATURAL      = 1,
	ANIM_PRIORITY_EMOTION      = 2,
	ANIM_PRIORITY_INTERACTION  = 3,
	ANIM_PRIORITY_WAKE_STARTUP = 4,
	ANIM_PRIORITY_EMERGENCY    = 5,

	// Backward-compatible aliases
	ANIM_PRIORITY_LOW    = ANIM_PRIORITY_NATURAL,
	ANIM_PRIORITY_NORMAL = ANIM_PRIORITY_EMOTION,
	ANIM_PRIORITY_HIGH   = ANIM_PRIORITY_WAKE_STARTUP
};

struct AnimationOptions {
	float Intensity = 1.0f;
	float SpeedScale = 1.0f;
	eAnimationPriority Priority = ANIM_PRIORITY_NORMAL;
	bool Force = true;
	bool AllowTransition = true;
};

struct AnimQueueItem {
	eAnimationId id = ANIM_NONE;
	eAnimationPriority priority = ANIM_PRIORITY_BACKGROUND;
	float speed = 1.0f;
};

class AnimationManager {
public:
	AnimationManager(Face& face);

	bool Play(eAnimationId id, const AnimationOptions& opts = AnimationOptions());
	bool Play(eAnimationId id, float intensity, float speedScale, bool force = true);
	bool Enqueue(eAnimationId id, eAnimationPriority prio, float speed = 1.0f);
	void ClearQueue();
	uint8_t GetQueueCount() const { return _qCount; }
	void Stop(bool returnToIdle = true);
	void ReturnToIdle(bool resetBaseEmotion = false);

	// Base Emotion State & Profile Integration
	void SetBaseEmotion(eEmotions emotion, bool applyProfile = true);
	eEmotions GetBaseEmotion() const { return _baseEmotion; }
	void ApplyEmotionProfile(eEmotions emotion);

	// Tracking & Mode APIs
	void SetTrackingTarget(float x, float y);
	void TriggerDoubleTake(float x, float y);
	void TriggerSearching(float lastX, float lastY);
	void SetListening(bool active);
	bool IsListening() const { return _current == ANIM_LISTENING; }
	void SetSleeping(bool active);
	bool IsSleeping() const { return _current == ANIM_SLEEP; }
	void SetCharging(bool active);
	bool IsCharging() const { return _current == ANIM_CHARGING; }
	void SetSpeaking(bool active);
	bool IsSpeaking() const { return _speaking; }
	void SetSpeechTelemetry(float amp, float normPitch, bool onset, eEmotions emo);
	void SetMusicMode(bool active);
	bool IsMusicMode() const { return _musicMode; }
	void SetLowBattery(bool active);
	bool IsLowBattery() const { return _lowBattery; }

	eAnimationId GetCurrentAnimation() const { return _current; }
	eAnimationPriority GetCurrentPriority() const { return _priority; }
	bool IsPlaying() const { return _current != ANIM_NONE; }
	static bool IsIdleAnimation(eAnimationId id);

	// Coordination flags for Face::Update()
	bool BlocksRandomBehavior() const;
	bool BlocksRandomLook() const;
	bool BlocksRandomBlink() const;

	void Update();

private:
	static constexpr uint8_t QUEUE_CAPACITY = 4;
	static constexpr unsigned long POST_ANIM_BLINK_COOLDOWN_MS = 2000UL;

	Face& _face;
	eEmotions _baseEmotion = eEmotions::Normal;
	eAnimationId _current = ANIM_NONE;
	eAnimationPriority _priority = ANIM_PRIORITY_BACKGROUND;

	AnimQueueItem _queue[QUEUE_CAPACITY];
	uint8_t _qHead = 0;
	uint8_t _qTail = 0;
	uint8_t _qCount = 0;

	float _trackX = 0.0f;
	float _trackY = 0.0f;

	bool _speaking = false;
	bool _hasSpeechTelemetry = false;
	float _speechAmp = 0.0f;
	float _speechPitch = 0.5f;
	eEmotions _speechEmo = eEmotions::Normal;

	bool _musicMode = false;
	bool _lowBattery = false;

	eAnimationPriority DefaultPriorityFor(eAnimationId id) const;
	bool ShouldWipeBetween(eAnimationId from, eAnimationId to) const;
	bool DequeueHighest(AnimQueueItem& outItem);
};

#endif

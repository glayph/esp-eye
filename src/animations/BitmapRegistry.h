#ifndef _BITMAP_REGISTRY_H_
#define _BITMAP_REGISTRY_H_

#include "BitmapTypes.h"
#include "AnimationManager.h"

#include "frames/anim_charging.h"
#include "frames/anim_confused.h"
#include "frames/anim_crying.h"
#include "frames/anim_curious.h"
#include "frames/anim_curious_looking.h"
#include "frames/anim_daydream.h"
#include "frames/anim_dizzy.h"
#include "frames/anim_double_take.h"
#include "frames/anim_excited.h"
#include "frames/anim_eye_tracking.h"
#include "frames/anim_frustrated.h"
#include "frames/anim_furious.h"
#include "frames/anim_glee.h"
#include "frames/anim_glitch_error.h"
#include "frames/anim_happy.h"
#include "frames/anim_idea.h"
#include "frames/anim_idle_breathing.h"
#include "frames/anim_laughing.h"
#include "frames/anim_listening.h"
#include "frames/anim_love.h"
#include "frames/anim_micro_saccade.h"
#include "frames/anim_music_dance.h"
#include "frames/anim_natural_blink.h"
#include "frames/anim_nod_yes.h"
#include "frames/anim_playful.h"
#include "frames/anim_processing.h"
#include "frames/anim_sad.h"
#include "frames/anim_scanning.h"
#include "frames/anim_scared.h"
#include "frames/anim_searching.h"
#include "frames/anim_shake_no.h"
#include "frames/anim_shocked.h"
#include "frames/anim_shy.h"
#include "frames/anim_sleep.h"
#include "frames/anim_sleepy.h"
#include "frames/anim_smooth_idle.h"
#include "frames/anim_sneeze.h"
#include "frames/anim_squint.h"
#include "frames/anim_startup.h"
#include "frames/anim_surprise_to_happy.h"
#include "frames/anim_surprised.h"
#include "frames/anim_suspicious.h"
#include "frames/anim_thinking.h"
#include "frames/anim_unimpressed.h"
#include "frames/anim_wake_up.h"
#include "frames/anim_wink_left.h"
#include "frames/anim_wink_right.h"
#include "frames/anim_yawn.h"

inline const BitmapAnimSeq* GetBitmapSequence(eAnimationId id) {
	switch (id) {
		case ANIM_CHARGING: return &anim_charging_seq;
		case ANIM_CONFUSED: return &anim_confused_seq;
		case ANIM_CRYING: return &anim_crying_seq;
		case ANIM_CURIOUS: return &anim_curious_seq;
		case ANIM_CURIOUS_LOOKING: return &anim_curious_looking_seq;
		case ANIM_DAYDREAM: return &anim_daydream_seq;
		case ANIM_DIZZY: return &anim_dizzy_seq;
		case ANIM_DOUBLE_TAKE: return &anim_double_take_seq;
		case ANIM_EXCITED: return &anim_excited_seq;
		case ANIM_EYE_TRACKING: return &anim_eye_tracking_seq;
		case ANIM_FRUSTRATED: return &anim_frustrated_seq;
		case ANIM_FURIOUS: return &anim_furious_seq;
		case ANIM_GLEE: return &anim_glee_seq;
		case ANIM_GLITCH_ERROR: return &anim_glitch_error_seq;
		case ANIM_HAPPY: return &anim_happy_seq;
		case ANIM_IDEA: return &anim_idea_seq;
		case ANIM_IDLE_BREATHING: return &anim_idle_breathing_seq;
		case ANIM_LAUGHING: return &anim_laughing_seq;
		case ANIM_LISTENING: return &anim_listening_seq;
		case ANIM_LOVE: return &anim_love_seq;
		case ANIM_MICRO_SACCADE: return &anim_micro_saccade_seq;
		case ANIM_MUSIC_DANCE: return &anim_music_dance_seq;
		case ANIM_NATURAL_BLINK: return &anim_natural_blink_seq;
		case ANIM_NOD_YES: return &anim_nod_yes_seq;
		case ANIM_PLAYFUL: return &anim_playful_seq;
		case ANIM_PROCESSING: return &anim_processing_seq;
		case ANIM_SAD: return &anim_sad_seq;
		case ANIM_SCANNING: return &anim_scanning_seq;
		case ANIM_SCARED: return &anim_scared_seq;
		case ANIM_SEARCHING: return &anim_searching_seq;
		case ANIM_SHAKE_NO: return &anim_shake_no_seq;
		case ANIM_SHOCKED: return &anim_shocked_seq;
		case ANIM_SHY: return &anim_shy_seq;
		case ANIM_SLEEP: return &anim_sleep_seq;
		case ANIM_SLEEPY: return &anim_sleepy_seq;
		case ANIM_SMOOTH_IDLE: return &anim_smooth_idle_seq;
		case ANIM_SNEEZE: return &anim_sneeze_seq;
		case ANIM_SQUINT: return &anim_squint_seq;
		case ANIM_STARTUP: return &anim_startup_seq;
		case ANIM_SURPRISE_TO_HAPPY: return &anim_surprise_to_happy_seq;
		case ANIM_SURPRISED: return &anim_surprised_seq;
		case ANIM_SUSPICIOUS: return &anim_suspicious_seq;
		case ANIM_THINKING: return &anim_thinking_seq;
		case ANIM_UNIMPRESSED: return &anim_unimpressed_seq;
		case ANIM_WAKE_UP: return &anim_wake_up_seq;
		case ANIM_WINK_LEFT: return &anim_wink_left_seq;
		case ANIM_WINK_RIGHT: return &anim_wink_right_seq;
		case ANIM_YAWN: return &anim_yawn_seq;
		default: return nullptr;
	}
}

#endif // _BITMAP_REGISTRY_H_

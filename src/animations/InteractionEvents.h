/***************************************************
 * InteractionEvents.h - Cause-Driven Behavioral Triggers
 * Every eye animation is triggered by a real interaction or state event,
 * rather than playing randomly without a reason.
 ****************************************************/

#ifndef _INTERACTION_EVENTS_H
#define _INTERACTION_EVENTS_H

enum eInteractionEvent {
	EVT_BOOT = 0,          // Power-on / boot -> Startup sequence
	EVT_PET,               // Gentle petting / touch -> Happy, Glee, or Playful wink
	EVT_POKE,              // Sudden poke -> Surprised; repeated pokes -> Annoyed/Angry
	EVT_WAKE_WORD,         // Assistant called -> Listening mode
	EVT_THINKING,          // Processing query -> Thinking / Processing loop
	EVT_SPEAK_START,       // TTS / response start -> Speaking overlay + Attentive
	EVT_SPEAK_END,         // TTS / response end -> Stop speaking, return to idle
	EVT_LOUD_NOISE,        // Sudden loud sound -> Shocked -> Suspicious
	EVT_MOTION_DETECTED,   // User approaches / motion -> Curious / Scanning
	EVT_CONFUSING_INPUT,   // Unclear command -> Confused
	EVT_COMPLIMENT,        // Positive feedback / reward -> Excited / SurpriseToHappy
	EVT_SHY_PRAISE,        // Affectionate praise -> Shy
	EVT_IDLE_TIMEOUT,      // Long inactivity -> Sleepy -> Sleep mode
	EVT_LOW_BATTERY,       // Low power / neglect -> Sad / Drowsy
	EVT_WAKE_UP,           // Wake from sleep -> WakeUp sequence
	EVT_SCAN_REQUEST       // Environment scan -> Scanning sequence
};

#endif

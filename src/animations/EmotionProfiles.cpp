/***************************************************
 * EmotionProfiles.cpp - 50 Unique Expressive Emotion Profiles
 * Every emotion maps to a distinct (Entry, Micro, Idle, Blink)
 * signature with natural, non-bobbing motion invariants.
 ****************************************************/

#include "EmotionProfiles.h"

// Motion policy: MicroEffect/IdleEffect never translate the eyes vertically or out of phase.
// Only joyful emotions (Glee/Excited/Eager/Silly) use a small, symmetric, event-driven bounce.
static const EmotionProfile kProfiles[eEmotions::EMOTIONS_COUNT] = {
	// 3.1 Core Emotions (18)
	// Emotion,               Blink,            BMin, BMax, MicroMs, TransMs, Int,   GX,    GY,   Look,  Sacc,  Intr
	{ eEmotions::Normal,      BLINK_NORMAL,     2400, 6000, 4200, 400, 0.85f,  0.00f,  0.00f, true,  true,  true },
	{ eEmotions::Angry,       BLINK_QUICK,      2800, 5500, 2100, 240, 1.05f, -0.30f,  0.00f, false, true,  true },
	{ eEmotions::Glee,        BLINK_DOUBLE,     1800, 4200, 1700, 240, 1.15f,  0.00f,  0.10f, true,  true,  true },
	{ eEmotions::Happy,       BLINK_NORMAL,     2400, 5200, 3200, 320, 1.00f,  0.00f,  0.05f, true,  true,  true },
	{ eEmotions::Sad,         BLINK_SLOW,       3400, 7200, 3400, 520, 0.90f,  0.00f, -0.45f, false, false, true },
	{ eEmotions::Worried,     BLINK_FLUTTER,    1600, 3600, 2000, 340, 0.95f, -0.15f, -0.10f, true,  true,  true },
	{ eEmotions::Focused,     BLINK_QUICK,      4200, 8200, 4600, 250, 0.90f,  0.00f,  0.00f, false, false, true },
	{ eEmotions::Annoyed,     BLINK_HALF,       3000, 6200, 3400, 360, 0.92f, -0.45f,  0.10f, false, true,  true },
	{ eEmotions::Surprised,   BLINK_SURPRISE,   2800, 5800, 2400, 180, 1.25f,  0.00f,  0.12f, false, true,  true },
	{ eEmotions::Skeptic,     BLINK_ASYMMETRIC, 2600, 5600, 2800, 320, 0.95f,  0.40f,  0.05f, false, true,  true },
	{ eEmotions::Frustrated,  BLINK_QUICK,      2200, 4600, 1700, 240, 1.05f, -0.25f, -0.10f, false, true,  true },
	{ eEmotions::Unimpressed, BLINK_HALF,       3600, 7400, 4000, 420, 0.85f, -0.40f,  0.00f, false, false, true },
	{ eEmotions::Sleepy,      BLINK_SLEEPY,     3800, 7600, 3800, 600, 0.80f,  0.00f, -0.25f, false, false, true },
	{ eEmotions::Suspicious,  BLINK_HALF,       3200, 6400, 2400, 320, 0.95f,  0.60f,  0.00f, false, true,  true },
	{ eEmotions::Squint,      BLINK_HALF,       2800, 5600, 3000, 340, 0.90f,  0.00f,  0.00f, false, true,  true },
	{ eEmotions::Furious,     BLINK_QUICK,      2000, 4200, 1200, 180, 1.25f,  0.00f,  0.00f, false, true,  false },
	{ eEmotions::Scared,      BLINK_FLUTTER,    1100, 2600, 1100, 180, 1.15f,  0.00f,  0.05f, true,  true,  true },
	{ eEmotions::Awe,         BLINK_SLOW,       3200, 6600, 3400, 420, 1.05f,  0.00f,  0.40f, false, false, true },

	// 3.2 AI Assistant Emotions (10)
	{ eEmotions::Curious,     BLINK_ATTENTION,  2200, 4800, 2200, 280, 1.02f,  0.40f,  0.25f, true,  true,  true },
	{ eEmotions::Confused,    BLINK_ASYMMETRIC, 2200, 4600, 2100, 300, 1.00f, -0.35f,  0.10f, true,  true,  true },
	{ eEmotions::Excited,     BLINK_DOUBLE,     1500, 3400, 1400, 200, 1.20f,  0.00f,  0.15f, true,  true,  true },
	{ eEmotions::Thinking,    BLINK_SLOW,       2800, 5600, 2400, 360, 0.90f,  0.35f,  0.60f, false, true,  true },
	{ eEmotions::Listening,   BLINK_ATTENTION,  2400, 5000, 2800, 260, 0.85f,  0.00f,  0.05f, false, true,  true },
	{ eEmotions::Playful,     BLINK_QUICK,      2000, 4400, 2100, 260, 1.10f,  0.30f,  0.10f, true,  true,  true },
	{ eEmotions::Shy,         BLINK_SLOW,       2600, 5400, 2800, 420, 0.90f,  0.35f, -0.45f, false, false, true },
	{ eEmotions::Drowsy,      BLINK_SLEEPY,     4000, 8200, 4200, 620, 0.80f,  0.00f, -0.30f, false, false, true },
	{ eEmotions::Wink,        BLINK_QUICK,      2400, 5000, 2800, 240, 1.00f,  0.00f,  0.00f, true,  true,  true },
	{ eEmotions::Attentive,   BLINK_ATTENTION,  2600, 5200, 3000, 220, 0.85f,  0.00f,  0.05f, false, true,  true },

	// 3.3 Extended Emotions (22)
	{ eEmotions::Love,        BLINK_SLOW,       2600, 5600, 2600, 400, 1.05f,  0.00f,  0.05f, false, true,  true },
	{ eEmotions::Adoring,     BLINK_SLOW,       3000, 6200, 3200, 440, 0.92f,  0.00f,  0.00f, false, false, true },
	{ eEmotions::Bored,       BLINK_HALF,       3800, 7800, 4200, 480, 0.85f, -0.35f, -0.15f, true,  false, true },
	{ eEmotions::Mischievous, BLINK_ASYMMETRIC, 2200, 4600, 2000, 280, 1.08f,  0.40f,  0.10f, true,  true,  true },
	{ eEmotions::Dizzy,       BLINK_ASYMMETRIC, 1400, 3000, 1400, 260, 1.10f,  0.00f,  0.00f, false, true,  true },
	{ eEmotions::Shocked,     BLINK_SURPRISE,   2400, 5000, 1800, 150, 1.35f,  0.00f,  0.10f, false, true,  true },
	{ eEmotions::Pleading,    BLINK_SLOW,       2400, 5000, 2400, 380, 1.00f,  0.00f,  0.25f, false, false, true },
	{ eEmotions::Smug,        BLINK_HALF,       2800, 5800, 2800, 340, 0.95f,  0.40f,  0.05f, false, true,  true },
	{ eEmotions::Embarrassed, BLINK_FLUTTER,    2000, 4200, 2400, 380, 0.95f, -0.40f, -0.50f, false, true,  true },
	{ eEmotions::Daydreaming, BLINK_SLOW,       3600, 7400, 3600, 520, 0.85f,  0.25f,  0.35f, true,  false, true },
	{ eEmotions::Alert,       BLINK_QUICK,      2800, 5600, 2200, 170, 1.08f,  0.00f,  0.05f, false, true,  true },
	{ eEmotions::Startled,    BLINK_RECOVERY,   2200, 4600, 1700, 150, 1.25f,  0.00f,  0.10f, false, true,  true },
	{ eEmotions::Grumpy,      BLINK_HALF,       3200, 6400, 3200, 380, 0.95f, -0.35f, -0.10f, false, false, true },
	{ eEmotions::Crying,      BLINK_SLOW,       2200, 4600, 1800, 450, 1.00f,  0.00f, -0.50f, false, false, true },
	{ eEmotions::Nervous,     BLINK_FLUTTER,    1200, 2800, 1200, 220, 1.05f, -0.20f,  0.00f, true,  true,  true },
	{ eEmotions::Proud,       BLINK_NORMAL,     2800, 5800, 3200, 320, 0.92f,  0.00f,  0.20f, false, true,  true },
	{ eEmotions::Silly,       BLINK_ASYMMETRIC, 1800, 4000, 1700, 260, 1.15f,  0.25f, -0.10f, true,  true,  true },
	{ eEmotions::Cozy,        BLINK_SLOW,       3600, 7400, 4000, 540, 0.82f,  0.00f, -0.10f, false, false, true },
	{ eEmotions::Eager,       BLINK_QUICK,      1800, 4000, 1700, 220, 1.10f,  0.00f,  0.15f, true,  true,  true },
	{ eEmotions::Jealous,     BLINK_SLOW,       2800, 5600, 2600, 340, 0.95f, -0.55f,  0.00f, false, true,  true },
	{ eEmotions::Relieved,    BLINK_SLOW,       2800, 5800, 3200, 440, 0.90f,  0.00f, -0.05f, true,  true,  true },
	{ eEmotions::Zen,         BLINK_SLOW,       4200, 8600, 4600, 600, 0.75f,  0.00f,  0.00f, false, false, true }
};

const EmotionProfile& GetEmotionProfile(eEmotions emotion) {
	int idx = (int)emotion;
	if (idx < 0 || idx >= (int)eEmotions::EMOTIONS_COUNT) {
		return kProfiles[0];
	}
	return kProfiles[idx];
}

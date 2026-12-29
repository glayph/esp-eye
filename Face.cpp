/***************************************************
Copyright (c) 2020 Luis Llamas
(www.luisllamas.es)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or (at your option) any later version. 

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program.  If not, see <http://www.gnu.org/licenses 
****************************************************/


#include "Face.h"
#include "Common.h"
#include "src/animations/BitmapRegistry.h"

#if OLED_USE_SPI
OledDisplay u8g2(U8G2_R0, /* cs=*/ OLED_CS, /* dc=*/ OLED_DC, /* reset=*/ OLED_RST);
#else
OledDisplay u8g2(U8G2_R0, /* reset=*/ U8X8_PIN_NONE, /* clock=*/ OLED_SCL, /* data= */ OLED_SDA);
#endif

Face::Face(uint16_t screenWidth, uint16_t screenHeight, uint16_t eyeSize) 
	: LeftEye(*this), RightEye(*this), Blink(*this), Look(*this), Behavior(*this), Expression(*this), AnimManager(*this) {

#if !OLED_USE_SPI
  u8g2.setI2CAddress(0x3C<<1);
#endif
  u8g2.setBusClock(OLED_BUS_CLOCK);
  u8g2.begin();
  u8g2.clearBuffer();

	Width = screenWidth;
	Height = screenHeight;
	EyeSize = eyeSize;

	CenterX = Width / 2;
	CenterY = Height / 2;

	LeftEye.IsMirrored = true;
	_lastInteractionMs = millis();
	_nextFrameUs = micros();

  Behavior.Clear();
	Behavior.Timer.Start();
}

void Face::LookFront()  { Look.LookAt(0.0, 0.0); }
void Face::LookRight()  { Look.LookAt(-1.0, 0.0); }
void Face::LookLeft()   { Look.LookAt(1.0, 0.0); }
void Face::LookTop()    { Look.LookAt(0.0, 1.0); }
void Face::LookBottom() { Look.LookAt(0.0, -1.0); }

static bool EyeConfigEqual(const EyeConfig& a, const EyeConfig& b) {
	return fabsf(a.OffsetX - b.OffsetX) < 0.05f &&
	       fabsf(a.OffsetY - b.OffsetY) < 0.05f &&
	       fabsf(a.Height - b.Height) < 0.05f &&
	       fabsf(a.Width - b.Width) < 0.05f &&
	       fabsf(a.Slope_Top - b.Slope_Top) < 0.002f &&
	       fabsf(a.Slope_Bottom - b.Slope_Bottom) < 0.002f &&
	       fabsf(a.Radius_Top - b.Radius_Top) < 0.05f &&
	       fabsf(a.Radius_Bottom - b.Radius_Bottom) < 0.05f;
}

static bool PupilStateEqual(const PupilState& a, const PupilState& b) {
	return a.Enabled == b.Enabled &&
	       a.ShowIrisRing == b.ShowIrisRing &&
	       a.ShowHighlight == b.ShowHighlight &&
	       fabsf(a.GazeX - b.GazeX) < 0.004f &&
	       fabsf(a.GazeY - b.GazeY) < 0.004f &&
	       fabsf(a.Size - b.Size) < 0.005f;
}

bool Face::FrameReady() {
	// Absolute-grid frame pacing (24 fps): wait for the slot, then advance it by exactly
	// one period. If we ever fall more than one frame behind, resync instead of bursting.
	uint32_t now = micros();
	if ((int32_t)(now - _nextFrameUs) < 0) return false;
	uint32_t period = 1000000UL / (TargetFps ? TargetFps : 24);
	_nextFrameUs += period;
	if ((int32_t)(now - _nextFrameUs) > (int32_t)period) _nextFrameUs = now + period;
	return true;
}

void Face::Wait(unsigned long milliseconds) {
	unsigned long start = millis();
	while (millis() - start < milliseconds) {
		if (FrameReady()) Draw();
	}
}

void Face::DoBlink() {
	Blink.Blink();
}

void Face::Update() {
	if (!FrameReady()) return;

	unsigned long now = millis();

	// Cause-driven auto-sleep after prolonged inactivity
	if (InactivitySleepMs > 0 &&
	    !AnimManager.IsSleeping() &&
	    !AnimManager.IsListening() &&
	    !AnimManager.IsSpeaking() &&
	    (AnimManager.GetCurrentAnimation() == ANIM_NONE || AnimManager.GetCurrentAnimation() == ANIM_SMOOTH_IDLE) &&
	    (unsigned long)(now - _lastInteractionMs) >= InactivitySleepMs) {
		PlaySleepAnimation();
	}

	if (BmpPlayer.IsPlaying()) {
		bool stillPlaying = BmpPlayer.Update();
		if (stillPlaying) {
			Draw();
			return;
		}
		// Immediately drain queue / return to idle / arm blink cooldown with zero wasted frame.
		AnimManager.Update();
		if (BmpPlayer.IsPlaying()) {
			Draw();
			return;
		}
	} else {
		AnimManager.Update();
	}
	// Old procedural RandomBehavior disabled — bitmap-only mode.
	if (RandomLook && !AnimManager.BlocksRandomLook()) Look.Update();
	if (RandomBlink && !AnimManager.BlocksRandomBlink()) Blink.Update();
	Draw();
}

void Face::Draw() {
	if (BmpPlayer.IsPlaying()) {
		u8g2.clearBuffer();
		BmpPlayer.Render();
		u8g2.sendBuffer();
		_hasLastFrame = false;
		_hasLastBounds = false;
		FramesSent++;
		return;
	}
	LeftEye.CenterX = CenterX - EyeSize / 2 - EyeInterDistance;
	LeftEye.CenterY = CenterY;
	RightEye.CenterX = CenterX + EyeSize / 2 + EyeInterDistance;
	RightEye.CenterY = CenterY;

	LeftEye.Update();
	RightEye.Update();

	if (SkipIdenticalFrames && _hasLastFrame &&
	    _lastLeftX == LeftEye.CenterX && _lastLeftY == LeftEye.CenterY &&
	    _lastRightX == RightEye.CenterX && _lastRightY == RightEye.CenterY &&
	    EyeConfigEqual(*LeftEye.FinalConfig, _lastLeftCfg) &&
	    EyeConfigEqual(*RightEye.FinalConfig, _lastRightCfg) &&
	    PupilStateEqual(LeftEye.Pupil.State, _lastLeftPupil) &&
	    PupilStateEqual(RightEye.Pupil.State, _lastRightPupil)) {
		return;
	}

	_hasLastFrame = true;
	_lastLeftX = LeftEye.CenterX;   _lastLeftY = LeftEye.CenterY;
	_lastRightX = RightEye.CenterX; _lastRightY = RightEye.CenterY;
	_lastLeftCfg = *LeftEye.FinalConfig;
	_lastRightCfg = *RightEye.FinalConfig;
	_lastLeftPupil = LeftEye.Pupil.State;
	_lastRightPupil = RightEye.Pupil.State;

	u8g2.clearBuffer();
	LeftEye.Render();
	RightEye.Render();
	SendFrame();
}

// Bounding box (pixels) of both eyes in the current frame.
void Face::CurrentBounds(int16_t &x0, int16_t &y0, int16_t &x1, int16_t &y1) const {
	int16_t a0, b0, a1, b1, c0, d0, c1, d1;
	EyeDrawer::Bounds(LeftEye.CenterX, LeftEye.CenterY, LeftEye.FinalConfig, a0, b0, a1, b1);
	EyeDrawer::Bounds(RightEye.CenterX, RightEye.CenterY, RightEye.FinalConfig, c0, d0, c1, d1);
	x0 = min(a0, c0); y0 = min(b0, d0); x1 = max(a1, c1); y1 = max(b1, d1);
}

void Face::SendFrame() {
	unsigned long now = millis();
	int16_t x0, y0, x1, y1;
	CurrentBounds(x0, y0, x1, y1);

	bool full = !PartialUpdate || !_hasLastBounds ||
	            (FullRefreshMs && (unsigned long)(now - _lastFullMs) >= FullRefreshMs);
	int16_t ux0 = x0, uy0 = y0, ux1 = x1, uy1 = y1;
	if (_hasLastBounds) {
		ux0 = min(ux0, _lastBx0); uy0 = min(uy0, _lastBy0);
		ux1 = max(ux1, _lastBx1); uy1 = max(uy1, _lastBy1);
	}
	_lastBx0 = x0; _lastBy0 = y0; _lastBx1 = x1; _lastBy1 = y1;
	_hasLastBounds = true;

	const int16_t maxX = (int16_t)Width - 1, maxY = (int16_t)Height - 1;
	if (ux0 < 0) ux0 = 0;
	if (uy0 < 0) uy0 = 0;
	if (ux1 > maxX) ux1 = maxX;
	if (uy1 > maxY) uy1 = maxY;
	if (ux1 < ux0 || uy1 < uy0) full = true;   // fully off-screen: nothing sensible to window

	FramesSent++;
	if (full) {
		_lastFullMs = now;
		TilesSent += (uint32_t)(Width / 8) * (Height / 8);
		u8g2.sendBuffer();
		return;
	}
	uint8_t tx = (uint8_t)(ux0 >> 3), ty = (uint8_t)(uy0 >> 3);
	uint8_t tw = (uint8_t)((ux1 >> 3) - tx + 1), th = (uint8_t)((uy1 >> 3) - ty + 1);
	TilesSent += (uint32_t)tw * th;
	u8g2.updateDisplayArea(tx, ty, tw, th);
}

uint32_t Face::MicrosToNextFrame() const {
	int32_t d = (int32_t)(_nextFrameUs - micros());
	return d > 0 ? (uint32_t)d : 0;
}

// ---------------------------------------------------------------
// Cause-Driven Interaction Engine
// ---------------------------------------------------------------

static unsigned long EventCooldownMs(eInteractionEvent evt) {
	switch (evt) {
		case EVT_BOOT:
		case EVT_SPEAK_START:
		case EVT_SPEAK_END:
		case EVT_WAKE_UP:
			return 0;
		case EVT_LOUD_NOISE:
			return 1200;
		case EVT_MOTION_DETECTED:
			return 1500;
		case EVT_IDLE_TIMEOUT:
			return 2000;
		default:
			return 450;
	}
}

void Face::TriggerEvent(eInteractionEvent evt) {
	unsigned long now = millis();
	uint8_t idx = (uint8_t)evt;
	if (idx < 16) {
		unsigned long cd = EventCooldownMs(evt);
		if (cd > 0 && _lastEventMs[idx] != 0 && (unsigned long)(now - _lastEventMs[idx]) < cd) {
			return;
		}
		_lastEventMs[idx] = now;
	}

	_lastInteractionMs = now;

	// Wake from sleep on explicit wake, loud noise, touch, or wake word
	if (AnimManager.IsSleeping()) {
		if (evt == EVT_WAKE_UP || evt == EVT_LOUD_NOISE || evt == EVT_POKE ||
		    evt == EVT_PET || evt == EVT_WAKE_WORD || evt == EVT_MOTION_DETECTED) {
			PlayWakeUpAnimation();
			return;
		}
		if (evt == EVT_IDLE_TIMEOUT) {
			return; // Already sleeping
		}
	}

	switch (evt) {
		case EVT_BOOT:
			PlayStartupAnimation();
			break;

		case EVT_PET:
			_pokeCount = 0;
			_petCount++;
			if (_petCount % 3 == 0) {
				PlayPlayfulAnimation();
			} else if (_petCount % 2 == 0) {
				PlayExcitedAnimation();
			} else {
				PlayHappyAnimation();
			}
			break;

		case EVT_POKE:
			if ((unsigned long)(now - _lastPokeMs) > 6000) {
				_pokeCount = 0;
			}
			_lastPokeMs = now;
			_pokeCount++;
			if (_pokeCount == 1) {
				PlaySurprisedAnimation();
			} else if (_pokeCount == 2) {
				SetExpression(eEmotions::Annoyed);
			} else {
				SetExpression(eEmotions::Angry);
			}
			break;

		case EVT_WAKE_WORD:
			PlayListeningAnimation();
			break;

		case EVT_THINKING:
			PlayProcessingAnimation();
			break;

		case EVT_SPEAK_START:
			SetExpression(eEmotions::Attentive);
			SetSpeaking(true);
			break;

		case EVT_SPEAK_END:
			SetSpeaking(false);
			ReturnToIdle();
			break;

		case EVT_LOUD_NOISE:
			PlayShockedAnimation();
			break;

		case EVT_MOTION_DETECTED:
			PlayCuriousAnimation();
			break;

		case EVT_CONFUSING_INPUT:
			PlayConfusedAnimation();
			break;

		case EVT_COMPLIMENT:
			PlaySurpriseToHappyAnimation();
			break;

		case EVT_SHY_PRAISE:
			PlayShyAnimation();
			break;

		case EVT_IDLE_TIMEOUT:
			PlaySleepAnimation();
			break;

		case EVT_LOW_BATTERY:
			SetLowBattery(true);
			PlaySadAnimation();
			break;

		case EVT_WAKE_UP:
			PlayWakeUpAnimation();
			break;

		case EVT_SCAN_REQUEST:
			PlayScanningAnimation();
			break;
	}
}

// ---------------------------------------------------------------
// High-Level AI Assistant Animation & Control API
// ---------------------------------------------------------------

bool Face::PlayAnimation(eAnimationId id, float intensity, float speedScale, bool force) {
	_lastInteractionMs = millis();
	// Always route through AnimManager so priority, blink suppression, queue, and
	// adaptive blink-wipe transitions remain coherent across every animation.
	return AnimManager.Play(id, intensity, speedScale, force);
}

void Face::PlayStartupAnimation()         { PlayAnimation(ANIM_STARTUP); }
void Face::PlayIdleAnimation()            { BmpPlayer.Stop(); _lastInteractionMs = millis(); AnimManager.Play(ANIM_SMOOTH_IDLE); }
void Face::PlayWakeUpAnimation()          { PlayAnimation(ANIM_WAKE_UP); }
void Face::PlaySleepAnimation()           { PlayAnimation(ANIM_SLEEP); }
void Face::PlayThinkingAnimation()        { PlayAnimation(ANIM_THINKING); }
void Face::PlayProcessingAnimation()      { PlayAnimation(ANIM_PROCESSING); }
void Face::PlayListeningAnimation()       { PlayAnimation(ANIM_LISTENING); }
void Face::StopListeningAnimation()       { _lastInteractionMs = millis(); AnimManager.SetListening(false); }
void Face::PlaySurprisedAnimation()       { PlayAnimation(ANIM_SURPRISED); }
void Face::PlayShockedAnimation()         { PlayAnimation(ANIM_SHOCKED); }
void Face::PlayHappyAnimation()           { PlayAnimation(ANIM_HAPPY); }
void Face::PlayExcitedAnimation()         { PlayAnimation(ANIM_EXCITED); }
void Face::PlayCuriousAnimation()         { PlayAnimation(ANIM_CURIOUS); }
void Face::PlayConfusedAnimation()        { PlayAnimation(ANIM_CONFUSED); }
void Face::PlayPlayfulAnimation()         { PlayAnimation(ANIM_PLAYFUL); }
void Face::PlayShyAnimation()             { PlayAnimation(ANIM_SHY); }
void Face::PlaySuspiciousAnimation()      { PlayAnimation(ANIM_SUSPICIOUS); }
void Face::PlaySadAnimation()             { PlayAnimation(ANIM_SAD); }
void Face::PlayScanningAnimation()        { PlayAnimation(ANIM_SCANNING); }
void Face::PlaySurpriseToHappyAnimation() { PlayAnimation(ANIM_SURPRISE_TO_HAPPY); }
void Face::PlayEyeTrackingAnimation(float x, float y) { _lastInteractionMs = millis(); AnimManager.SetTrackingTarget(x, y); }
void Face::PlayWinkLeft()                 { PlayAnimation(ANIM_WINK_LEFT); }
void Face::PlayWinkRight()                { PlayAnimation(ANIM_WINK_RIGHT); }
void Face::PlayWink(eWinkType type)       { _lastInteractionMs = millis(); Blink.Wink(type); }
void Face::PlayYawnAnimation()            { PlayAnimation(ANIM_YAWN); }
void Face::PlayNodYesAnimation()          { PlayAnimation(ANIM_NOD_YES); }
void Face::PlayShakeNoAnimation()         { PlayAnimation(ANIM_SHAKE_NO); }
void Face::PlayDoubleTakeAnimation(float x, float y)  { if (UseBitmapAnimations) { PlayAnimation(ANIM_DOUBLE_TAKE); return; } _lastInteractionMs = millis(); AnimManager.TriggerDoubleTake(x, y); }
void Face::PlaySearchingAnimation(float lastX, float lastY) { if (UseBitmapAnimations) { PlayAnimation(ANIM_SEARCHING); return; } _lastInteractionMs = millis(); AnimManager.TriggerSearching(lastX, lastY); }

static eAnimationId EmotionToBitmapAnim(eEmotions emotion) {
	switch (emotion) {
		case eEmotions::Glee:        return ANIM_GLEE;
		case eEmotions::Happy:       return ANIM_HAPPY;
		case eEmotions::Sad:         return ANIM_SAD;
		case eEmotions::Surprised:   return ANIM_SURPRISED;
		case eEmotions::Frustrated:  return ANIM_FRUSTRATED;
		case eEmotions::Unimpressed: return ANIM_UNIMPRESSED;
		case eEmotions::Sleepy:      return ANIM_SLEEPY;
		case eEmotions::Suspicious:  return ANIM_SUSPICIOUS;
		case eEmotions::Squint:      return ANIM_SQUINT;
		case eEmotions::Furious:     return ANIM_FURIOUS;
		case eEmotions::Scared:      return ANIM_SCARED;
		case eEmotions::Curious:     return ANIM_CURIOUS;
		case eEmotions::Confused:    return ANIM_CONFUSED;
		case eEmotions::Excited:     return ANIM_EXCITED;
		case eEmotions::Thinking:    return ANIM_THINKING;
		case eEmotions::Listening:   return ANIM_LISTENING;
		case eEmotions::Playful:     return ANIM_PLAYFUL;
		case eEmotions::Shy:         return ANIM_SHY;
		case eEmotions::Love:        return ANIM_LOVE;
		case eEmotions::Dizzy:       return ANIM_DIZZY;
		case eEmotions::Shocked:     return ANIM_SHOCKED;
		case eEmotions::Daydreaming: return ANIM_DAYDREAM;
		case eEmotions::Crying:      return ANIM_CRYING;
		default:                     return ANIM_SMOOTH_IDLE;
	}
}

void Face::SetExpression(eEmotions emotion) {
	_lastInteractionMs = millis();
	// Bitmap-only mode: old procedural 50-emotion morphing is disabled.
	PlayAnimation(EmotionToBitmapAnim(emotion));
}

void Face::SetLookDirection(float x, float y) {
	_lastInteractionMs = millis();
	Look.LookAt(x, y);
}

void Face::SetPupilSize(float size) {
	LeftEye.Pupil.SetSizeOverride(size);
	RightEye.Pupil.SetSizeOverride(size);
}

void Face::ResetPupilSize() {
	LeftEye.Pupil.ClearSizeOverride();
	RightEye.Pupil.ClearSizeOverride();
}

void Face::StartBlink(eBlinkType type) {
	Blink.Blink(type);
}

void Face::StopAnimation() {
	BmpPlayer.Stop();
	AnimManager.Stop(false);
}

void Face::EnterNormalMode() {
	BmpPlayer.Stop();
	_lastInteractionMs = millis();
	InactivitySleepMs = 0;          // a Normal pet stays awake until told otherwise
	RandomLook = true;
	RandomBlink = true;
	AnimManager.ReturnToIdle(true);
	Blink.SuppressFor(2000UL);      // strict 2s delay before spontaneous blink starts in Normal mode
	AnimManager.Play(ANIM_SMOOTH_IDLE, 1.0f, 1.0f, true);
}

void Face::ReturnToIdle() {
	BmpPlayer.Stop();
	_lastInteractionMs = millis();
	AnimManager.ReturnToIdle(true);
}

void Face::SetSpeaking(bool speaking) {
	_lastInteractionMs = millis();
	AnimManager.SetSpeaking(speaking);
}

bool Face::IsSpeaking() const {
	return AnimManager.IsSpeaking();
}

void Face::SetCharging(bool charging) {
	_lastInteractionMs = millis();
	if (charging) AnimManager.SetLowBattery(false);
	AnimManager.SetCharging(charging);
}

bool Face::IsCharging() const {
	return AnimManager.IsCharging();
}

void Face::SetMusicMode(bool active) {
	_lastInteractionMs = millis();
	AnimManager.SetMusicMode(active);
}

bool Face::IsMusicMode() const {
	return AnimManager.IsMusicMode();
}

void Face::SetLowBattery(bool low) {
	AnimManager.SetLowBattery(low);
}

bool Face::IsLowBattery() const {
	return AnimManager.IsLowBattery();
}

void Face::PlayLoveAnimation()        { PlayAnimation(ANIM_LOVE); }
void Face::PlayCryingAnimation()      { PlayAnimation(ANIM_CRYING); }
void Face::PlayDizzyAnimation()       { PlayAnimation(ANIM_DIZZY); }
void Face::PlayLaughingAnimation()    { PlayAnimation(ANIM_LAUGHING); }
void Face::PlaySneezeAnimation()      { PlayAnimation(ANIM_SNEEZE); }
void Face::PlayIdeaAnimation()        { PlayAnimation(ANIM_IDEA); }
void Face::PlayMusicDanceAnimation()  { PlayAnimation(ANIM_MUSIC_DANCE); }
void Face::PlayGlitchErrorAnimation() { PlayAnimation(ANIM_GLITCH_ERROR); }
void Face::PlayDaydreamAnimation()    { PlayAnimation(ANIM_DAYDREAM); }

/***************************************************
Copyright (c) 2020 Luis Llamas
(www.luisllamas.es)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or (at your option) any later version. 

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program.  If not, see <http://www.gnu.org/licenses 
****************************************************/

#ifndef _FACE_h
#define _FACE_h

#include <Arduino.h>
#include "Common.h"
#include "src/animations/Animations.h"
#include "EyePresets.h"
#include "Eye.h"
#include "FaceExpression.h"
#include "FaceBehavior.h"
#include "LookAssistant.h"
#include "src/animations/BlinkAssistant.h"
#include "src/animations/AnimationManager.h"
#include "src/animations/InteractionEvents.h"
#include "src/animations/BitmapPlayer.h"

class Face {

public:
    Face(uint16_t screenWidth, uint16_t screenHeight, uint16_t eyeSize);

    uint16_t Width;
    uint16_t Height;
    uint16_t CenterX;
    uint16_t CenterY;
    uint16_t EyeSize;
    uint16_t EyeInterDistance = 4;

    Eye LeftEye;
    Eye RightEye;
    BlinkAssistant Blink;
    LookAssistant Look;
    FaceBehavior Behavior;
    FaceExpression Expression;
    AnimationManager AnimManager;
    BitmapPlayer BmpPlayer;
    bool UseBitmapAnimations = true;

    void Update();
    void DoBlink();

    // Cause-driven mode: RandomBehavior defaults to false so moods only change for a reason.
    bool RandomBehavior = false;
    bool RandomLook = true;
    bool RandomBlink = true;

    // Auto-sleep after inactivity (0 = disabled, default 45000ms)
    unsigned long InactivitySleepMs = 45000;

    // Fixed frame clock. 24 fps = film cadence: smooth enough for eye motion and it
    // leaves ~17ms of headroom per frame for the 1KB I2C transfer (~25ms @ 400kHz).
    // Frames are scheduled on an absolute micros() grid, so there is no drift/jitter.
    uint8_t TargetFps = 24;
    bool SkipIdenticalFrames = true;

    void LookLeft();
    void LookRight();
    void LookFront();
    void LookTop();
    void LookBottom();
    void Wait(unsigned long milliseconds);

    // ---------------------------------------------------------------
    // Cause-Driven Interaction Trigger API
    // ---------------------------------------------------------------
    void TriggerEvent(eInteractionEvent evt);

    // ---------------------------------------------------------------
    // High-Level AI Assistant Animation & Control API
    // ---------------------------------------------------------------
    bool PlayAnimation(eAnimationId id, float intensity = 1.0f, float speedScale = 1.0f, bool force = true);
    void PlayStartupAnimation();
    void PlayIdleAnimation();
    void PlayWakeUpAnimation();
    void PlaySleepAnimation();
    void PlayThinkingAnimation();
    void PlayProcessingAnimation();
    void PlayListeningAnimation();
    void StopListeningAnimation();
    void PlaySurprisedAnimation();
    void PlayShockedAnimation();
    void PlayHappyAnimation();
    void PlayExcitedAnimation();
    void PlayCuriousAnimation();
    void PlayConfusedAnimation();
    void PlayPlayfulAnimation();
    void PlayShyAnimation();
    void PlaySuspiciousAnimation();
    void PlaySadAnimation();
    void PlayScanningAnimation();
    void PlaySurpriseToHappyAnimation();
    void PlayEyeTrackingAnimation(float x, float y);
    void PlayWinkLeft();
    void PlayWinkRight();
    void PlayWink(eWinkType type);
    void PlayYawnAnimation();
    void PlayNodYesAnimation();
    void PlayShakeNoAnimation();
    void PlayDoubleTakeAnimation(float x, float y);
    void PlaySearchingAnimation(float lastX, float lastY);
    void PlayLoveAnimation();
    void PlayCryingAnimation();
    void PlayDizzyAnimation();
    void PlayLaughingAnimation();
    void PlaySneezeAnimation();
    void PlayIdeaAnimation();
    void PlayMusicDanceAnimation();
    void PlayGlitchErrorAnimation();
    void PlayDaydreamAnimation();

    void SetExpression(eEmotions emotion);
    void SetLookDirection(float x, float y);
    void SetPupilSize(float size);
    void ResetPupilSize();
    void StartBlink(eBlinkType type = BLINK_NORMAL);
    void StopAnimation();
    void ReturnToIdle();
    // "Normal" mode: neutral face, autonomous gaze/blink/micro-saccades, auto-sleep disabled.
    // Any event (TriggerEvent / Play*) still interrupts it with a reaction, then it settles back here.
    void EnterNormalMode();

    // Microseconds until the next frame is due (0 = due now). Lets loop() sleep instead of spinning.
    uint32_t MicrosToNextFrame() const;

    // Display traffic counters (for diagnostics)
    uint32_t TilesSent = 0, FramesSent = 0;
    // Send only the tiles the eyes touched (union of previous + current bounds). A full refresh
    // is still sent on the first frame and every FullRefreshMs as a safety net against bus glitches.
    bool PartialUpdate = true;
    uint16_t FullRefreshMs = 2000;

    void SetSpeaking(bool speaking);
    bool IsSpeaking() const;
    void SetCharging(bool charging);
    bool IsCharging() const;
    void SetMusicMode(bool active);
    bool IsMusicMode() const;
    void SetLowBattery(bool low);
    bool IsLowBattery() const;

protected:
    uint32_t _nextFrameUs = 0;
    unsigned long _lastInteractionMs = 0;
    unsigned long _lastPokeMs = 0;
    unsigned long _lastEventMs[16] = {};
    uint8_t _pokeCount = 0;
    uint8_t _petCount = 0;
    bool _hasLastFrame = false;
    bool _hasLastBounds = false;
    int16_t _lastBx0 = 0, _lastBy0 = 0, _lastBx1 = 0, _lastBy1 = 0;
    unsigned long _lastFullMs = 0;
    EyeConfig _lastLeftCfg = {};
    EyeConfig _lastRightCfg = {};
    PupilState _lastLeftPupil = {};
    PupilState _lastRightPupil = {};
    uint16_t _lastLeftX = 0, _lastLeftY = 0;
    uint16_t _lastRightX = 0, _lastRightY = 0;
    bool FrameReady();
    void Draw();
    void SendFrame();
    void CurrentBounds(int16_t &x0, int16_t &y0, int16_t &x1, int16_t &y1) const;
};

#endif

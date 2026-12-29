/***************************************************
 * ESP32-Eyes, Copyright (c) 2023 Alastair Aitchison, Playful Technology
 * Based on previous work by Luis Llamas (www.luisllamas.es)
 * Core Edition: Emotions & Alive Animations + FOMO Object Tracking + Sound Wake
 ****************************************************/

#include <Wire.h>
#include "Common.h"
#include "Face.h"
#include "src/sensors/CameraVision.h"
#include "src/sensors/SoundDetector.h"

#if USE_CONTROLS
const byte joystickPins[] = {25, 26};
const byte blinkPin = 16;
const byte moodPins[] = {12, 13, 15};
const eEmotions moods[] = {eEmotions::Angry, eEmotions::Sad, eEmotions::Surprised};
#endif

Face *face;
CameraVision vision;
SoundDetector soundDetector;

#if ENABLE_SERIAL_DEMO
void handleSerialDemo() {
  static char buf[96];
  static uint8_t len = 0;

  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\r' || c == '\n') {
      if (len == 0) continue;
      buf[len] = '\0';
      len = 0;

      for (int i = 0; buf[i]; i++) {
        if (buf[i] >= 'A' && buf[i] <= 'Z') buf[i] += ('a' - 'A');
      }

      if (strcmp(buf, "pet") == 0)             face->TriggerEvent(EVT_PET);
      else if (strcmp(buf, "poke") == 0)       face->TriggerEvent(EVT_POKE);
      else if (strcmp(buf, "wakeword") == 0)   face->TriggerEvent(EVT_WAKE_WORD);
      else if (strcmp(buf, "thinking") == 0)   face->TriggerEvent(EVT_THINKING);
      else if (strcmp(buf, "speak") == 0)      face->TriggerEvent(EVT_SPEAK_START);
      else if (strcmp(buf, "stopspeak") == 0)  face->TriggerEvent(EVT_SPEAK_END);
      else if (strcmp(buf, "loud") == 0)       face->TriggerEvent(EVT_LOUD_NOISE);
      else if (strcmp(buf, "confused") == 0)   face->TriggerEvent(EVT_CONFUSING_INPUT);
      else if (strcmp(buf, "compliment") == 0) face->TriggerEvent(EVT_COMPLIMENT);
      else if (strcmp(buf, "shy") == 0)        face->TriggerEvent(EVT_SHY_PRAISE);
      else if (strcmp(buf, "sleep") == 0)      face->TriggerEvent(EVT_IDLE_TIMEOUT);
      else if (strcmp(buf, "lowbat") == 0)     face->TriggerEvent(EVT_LOW_BATTERY);
      else if (strcmp(buf, "wake") == 0)       face->TriggerEvent(EVT_WAKE_UP);
      else if (strcmp(buf, "scan") == 0)       face->TriggerEvent(EVT_SCAN_REQUEST);
      else if (strcmp(buf, "motion") == 0)     face->TriggerEvent(EVT_MOTION_DETECTED);
      else if (strcmp(buf, "idle") == 0)       face->ReturnToIdle();
      else if (strcmp(buf, "normal") == 0)     face->EnterNormalMode();
      else if (strcmp(buf, "winkl") == 0)      face->PlayWinkLeft();
      else if (strcmp(buf, "winkr") == 0)      face->PlayWinkRight();
      else if (strcmp(buf, "winkp") == 0)      face->PlayWink(WINK_PLAYFUL);
      else if (strcmp(buf, "winkd") == 0)      face->PlayWink(WINK_DOUBLE);
      else if (strcmp(buf, "blink") == 0)      face->StartBlink();
      else if (strcmp(buf, "dblblink") == 0)   face->StartBlink(BLINK_DOUBLE);
      else if (strcmp(buf, "trpblink") == 0)   face->StartBlink(BLINK_TRIPLE);
      else if (strcmp(buf, "flutter") == 0)    face->StartBlink(BLINK_FLUTTER);
      else if (strcmp(buf, "yawn") == 0)       face->PlayYawnAnimation();
      else if (strcmp(buf, "nod") == 0)        face->PlayNodYesAnimation();
      else if (strcmp(buf, "shake") == 0)      face->PlayShakeNoAnimation();
      else if (strcmp(buf, "music") == 0)      face->SetMusicMode(true);
      else if (strcmp(buf, "stopmusic") == 0)  face->SetMusicMode(false);
      else if (strcmp(buf, "charge") == 0)     face->SetCharging(true);
      else if (strcmp(buf, "stopcharge") == 0) face->SetCharging(false);
      else if (strcmp(buf, "dizzy") == 0)      face->PlayDizzyAnimation();
      else if (strcmp(buf, "cry") == 0)        face->PlayCryingAnimation();
      else if (strcmp(buf, "love") == 0)       face->PlayLoveAnimation();
      else if (strcmp(buf, "laugh") == 0)      face->PlayLaughingAnimation();
      else if (strcmp(buf, "sneeze") == 0)     face->PlaySneezeAnimation();
      else if (strcmp(buf, "idea") == 0)       face->PlayIdeaAnimation();
      else if (strcmp(buf, "dance") == 0)      face->PlayMusicDanceAnimation();
      else if (strcmp(buf, "glitch") == 0)     face->PlayGlitchErrorAnimation();
      else if (strcmp(buf, "daydream") == 0)   face->PlayDaydreamAnimation();
    } else if (len < sizeof(buf) - 1) {
      if (!(len == 0 && c == ' ')) buf[len++] = c;
    }
  }
}
#endif

void setup(void) {
  Serial.begin(115200);
  Serial.println(__FILE__ __DATE__);

  randomSeed(esp_random());

  face = new Face(/* screenWidth = */ 128, /* screenHeight = */ 64, /* eyeSize = */ 40);
  face->Expression.GoTo_Normal();

#if USE_CONTROLS
  pinMode(blinkPin, INPUT_PULLUP);
  face->RandomBehavior = false;
  face->RandomBlink = true;
  face->Blink.MinInterval = 3000;
  face->Blink.MaxInterval = 5000;
  face->RandomLook = false;
#else
  face->RandomBehavior = false;
  face->RandomBlink = true;
  face->Blink.MinInterval = 2400;
  face->Blink.MaxInterval = 6000;
  face->Blink.DoubleBlinkChance = 15;
  face->Blink.VariationChance = 25;

  face->RandomLook = true;
  face->Look.MinInterval = 1400;
  face->Look.MaxInterval = 4200;
  face->Look.MicroMovements = true;

  soundDetector.Begin(SOUND_SENSOR_PIN);

  face->TriggerEvent(EVT_BOOT);
#endif
}

#if USE_CONTROLS
float mapFloat(float x, float in_min, float in_max, float out_min, float out_max) {
  if (x <= in_min) return out_min;
  if (x >= in_max) return out_max;
  float proportion = (x - in_min) / (in_max - in_min);
  return (proportion * (out_max - out_min)) + out_min;
}
#endif

void loop() {
#if USE_CONTROLS
  static unsigned long lastMoveTime = 0;

  if (millis() - lastMoveTime > 150) {
    int yRaw = analogRead(joystickPins[0]);
    int xRaw = analogRead(joystickPins[1]);
    float y = mapFloat(yRaw, 0, 4095, 1.0, -1.0);
    float x = mapFloat(xRaw, 0, 4095, -1.0, 1.0);
    face->Look.LookAt(x, y);
    lastMoveTime = millis();
  }
  if (!digitalRead(blinkPin)) {
    face->DoBlink();
  }
  for (int i = 0; i < 3; i++) {
    int32_t potValue = analogRead(moodPins[i]);
    float moodLevel = mapFloat(potValue, 0, 4095, 0.0, 2.0);
    face->Behavior.SetEmotion(moods[i], moodLevel);
  }
#elif ENABLE_SERIAL_DEMO
  handleSerialDemo();
#endif

  soundDetector.Update(*face);
  face->Update();

  // Sleep until the next frame instead of busy-spinning. Capped at 8 ms so the sound detector
  // (which needs frequent sampling) and serial input stay responsive. delay() yields to the
  // RTOS idle task, which lets the ESP32 use light CPU idle between frames.
  uint32_t waitUs = face->MicrosToNextFrame();
  if (waitUs > 1500) {
    uint32_t ms = (waitUs - 500) / 1000;
    delay(ms > 8 ? 8 : ms);
  }
}

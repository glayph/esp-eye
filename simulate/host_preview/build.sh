#!/bin/bash
# Host preview: compiles the REAL firmware sources with fake Arduino/u8g2 (no ESP32 needed)
# usage: ./build.sh && ./sim 10 frames.bin 1 idle   (scenarios: idle | blink | emo)
#        python3 render.py frames.bin frames_t.txt out.gif   (needs numpy + pillow)
H="$(cd "$(dirname "$0")" && pwd)"; S="$H/../.."
g++ -std=gnu++17 -O1 -Wall -Wextra -Wno-unused-parameter -I"$H" -I"$S" \
  "$S/Face.cpp" "$S/Eye.cpp" "$S/Pupil.cpp" "$S/LookAssistant.cpp" \
  "$S/FaceExpression.cpp" "$S/FaceBehavior.cpp" "$S/AsyncTimer.cpp" \
  "$S/src/animations/BitmapPlayer.cpp" \
  "$S/src/animations/EmotionProfiles.cpp" \
  "$S/src/animations/AnimationManager.cpp" "$S/src/animations/BlinkAssistant.cpp" \
  "$S/src/animations/EyeBlink.cpp" "$S/src/animations/EyeTransformation.cpp" \
  "$S/src/animations/EyeTransition.cpp" "$S/src/animations/EyeVariation.cpp" \
  "$S/src/sensors/SoundDetector.cpp" \
  "$H/driver.cpp" -o "$H/sim"

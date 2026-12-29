# ESP32 Eyes — `eEmotions` Bitmap Animation Coverage Audit

Comparison of the **50** `eEmotions` entries in `FaceEmotions.hpp` against the **48** generated 128×64 1-bit PROGMEM `.h` sequences in `src/animations/frames/` (registered in `src/animations/BitmapRegistry.h`).

## Summary

| Metric | Count | Share |
| --- | ---: | ---: |
| Total `eEmotions` (`EMOTIONS_COUNT`) | **50** | 100.0% |
| Covered — exact filename match (`anim_<emotion>.h`) | **22** | 44.0% |
| Covered — alias / directional variant (`Daydreaming`, `Wink`) | **2** | 4.0% |
| **Total Covered `eEmotions`** | **24** | **48.0%** |
| **Remaining (Missing) `eEmotions`** | **26** | **52.0%** |
| Total `.h` files in `src/animations/frames/` | **48** | — |
| — Emotion-mapped `.h` files (22 exact + 1 alias + 2 wink variants) | 25 | — |
| — Auxiliary / power / idle / gesture / bonus `.h` files | 23 | — |

---

## Covered `eEmotions` (24 / 50)

| # | `eEmotions` Entry | Matching `.h` File(s) | Match Type |
| ---: | --- | --- | --- |
| 2 | `Glee` | `anim_glee.h` | Exact |
| 3 | `Happy` | `anim_happy.h` | Exact |
| 4 | `Sad` | `anim_sad.h` | Exact |
| 8 | `Surprised` | `anim_surprised.h` | Exact |
| 10 | `Frustrated` | `anim_frustrated.h` | Exact |
| 11 | `Unimpressed` | `anim_unimpressed.h` | Exact |
| 12 | `Sleepy` | `anim_sleepy.h` | Exact |
| 13 | `Suspicious` | `anim_suspicious.h` | Exact |
| 14 | `Squint` | `anim_squint.h` | Exact |
| 15 | `Furious` | `anim_furious.h` | Exact |
| 16 | `Scared` | `anim_scared.h` | Exact |
| 18 | `Curious` | `anim_curious.h` | Exact *(also `anim_curious_looking.h`)* |
| 19 | `Confused` | `anim_confused.h` | Exact |
| 20 | `Excited` | `anim_excited.h` | Exact |
| 21 | `Thinking` | `anim_thinking.h` | Exact |
| 22 | `Listening` | `anim_listening.h` | Exact |
| 23 | `Playful` | `anim_playful.h` | Exact |
| 24 | `Shy` | `anim_shy.h` | Exact |
| 26 | `Wink` | `anim_wink_left.h`, `anim_wink_right.h` | Variant (L/R) |
| 28 | `Love` | `anim_love.h` | Exact |
| 32 | `Dizzy` | `anim_dizzy.h` | Exact |
| 33 | `Shocked` | `anim_shocked.h` | Exact |
| 37 | `Daydreaming` | `anim_daydream.h` | Alias |
| 41 | `Crying` | `anim_crying.h` | Exact |

---

## Remaining / Missing `eEmotions` (26 / 50)

These `eEmotions` do **not** yet have a dedicated matching `.h` bitmap animation in `src/animations/frames/`:

| # | `eEmotions` Entry | Status | Closest Existing `.h` (Not a Dedicated Match) |
| ---: | --- | --- | --- |
| 0 | `Normal` | Missing | `anim_idle_breathing.h`, `anim_smooth_idle.h` |
| 1 | `Angry` | Missing | `anim_furious.h`, `anim_frustrated.h` |
| 5 | `Worried` | Missing | `anim_sad.h`, `anim_scared.h` |
| 6 | `Focused` | Missing | `anim_squint.h`, `anim_processing.h` |
| 7 | `Annoyed` | Missing | `anim_unimpressed.h`, `anim_frustrated.h` |
| 9 | `Skeptic` | Missing | `anim_suspicious.h` |
| 17 | `Awe` | Missing | `anim_surprised.h`, `anim_curious.h` |
| 25 | `Drowsy` | Missing | `anim_sleepy.h`, `anim_yawn.h` |
| 27 | `Attentive` | Missing | `anim_listening.h`, `anim_curious.h` |
| 29 | `Adoring` | Missing | `anim_love.h`, `anim_happy.h` |
| 30 | `Bored` | Missing | `anim_unimpressed.h`, `anim_sleepy.h` |
| 31 | `Mischievous` | Missing | `anim_playful.h` |
| 34 | `Pleading` | Missing | `anim_sad.h`, `anim_shy.h` |
| 35 | `Smug` | Missing | `anim_playful.h`, `anim_unimpressed.h` |
| 36 | `Embarrassed` | Missing | `anim_shy.h` |
| 38 | `Alert` | Missing | `anim_surprised.h`, `anim_double_take.h` |
| 39 | `Startled` | Missing | `anim_shocked.h`, `anim_surprised.h` |
| 40 | `Grumpy` | Missing | `anim_frustrated.h`, `anim_furious.h` |
| 42 | `Nervous` | Missing | `anim_scared.h`, `anim_shy.h` |
| 43 | `Proud` | Missing | `anim_happy.h`, `anim_glee.h` |
| 44 | `Silly` | Missing | `anim_playful.h`, `anim_laughing.h` |
| 45 | `Cozy` | Missing | `anim_sleep.h`, `anim_happy.h` |
| 46 | `Eager` | Missing | `anim_excited.h`, `anim_happy.h` |
| 47 | `Jealous` | Missing | `anim_suspicious.h`, `anim_frustrated.h` |
| 48 | `Relieved` | Missing | `anim_happy.h`, `anim_yawn.h` |
| 49 | `Zen` | Missing | `anim_sleep.h`, `anim_daydream.h` |

---

## Extra / Non-Emotion Bitmap Sequences (23 `.h` files)

These generated animations in `src/animations/frames/` cover power/idle loops, gestures, sensors, or bonus reactions rather than a dedicated `eEmotions` enum entry:

- **Power & Idle (8):** `anim_startup.h`, `anim_sleep.h`, `anim_wake_up.h`, `anim_yawn.h`, `anim_charging.h`, `anim_idle_breathing.h`, `anim_smooth_idle.h`, `anim_natural_blink.h`
- **Gaze, Motion & Gestures (8):** `anim_micro_saccade.h`, `anim_eye_tracking.h`, `anim_nod_yes.h`, `anim_shake_no.h`, `anim_double_take.h`, `anim_curious_looking.h`, `anim_scanning.h`, `anim_searching.h`
- **Status & Bonus Reactions (7):** `anim_processing.h`, `anim_surprise_to_happy.h`, `anim_laughing.h`, `anim_sneeze.h`, `anim_idea.h`, `anim_music_dance.h`, `anim_glitch_error.h`

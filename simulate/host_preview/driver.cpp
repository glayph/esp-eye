// Host driver: runs the real firmware sources on a fake clock, dumps every sent frame.
#include "Face.h"
#include <cstdio>
uint64_t g_micros = 0; SerialMock Serial;
extern OledDisplay u8g2;
int main(int argc, char** argv) {
  int seconds = argc > 1 ? atoi(argv[1]) : 10;
  const char* out = argc > 2 ? argv[2] : "frames.bin";
  int seed = argc > 3 ? atoi(argv[3]) : 1;
  const char* scenario = argc > 4 ? argv[4] : "idle";
  srand(seed);
  FILE* f = fopen(out, "wb"); FILE* t = fopen("frames_t.txt", "w");
  Face* face = new Face(128, 64, 40);
  u8g2.onSend = [&](const uint8_t (&fb)[64][128]) { fwrite(fb, 1, sizeof fb, f); fprintf(t, "%lu\n", millis()); };
  face->Expression.GoTo_Normal();
  face->RandomBehavior = false; face->RandomBlink = true;
  face->Blink.MinInterval = 2400; face->Blink.MaxInterval = 6000;
  face->Blink.DoubleBlinkChance = 15; face->Blink.VariationChance = 25;
  face->RandomLook = true; face->Look.MinInterval = 1400; face->Look.MaxInterval = 4200; face->Look.MicroMovements = true;
  if (!strcmp(scenario, "blink")) { face->RandomBlink = false; face->RandomLook = false; }
  for (uint64_t us = 0; us < (uint64_t)seconds * 1000000ULL; us += 500) {
    g_micros = us;
    if (!strcmp(scenario, "blink") && us % 2000000 == 500000) face->StartBlink();
    if (!strcmp(scenario, "emo")) {
      int s = us / 1500000;
      if (us % 1500000 == 0) { switch (s % 8) { case 0: face->Expression.GoTo_Normal(); break; case 1: face->Expression.GoTo_Happy(); break; case 2: face->Expression.GoTo_Angry(); break; case 3: face->Expression.GoTo_Sad(); break; case 4: face->Expression.GoTo_Surprised(); break; case 5: face->Expression.GoTo_Sleepy(); break; case 6: face->Expression.GoTo_Curious(); break; default: face->Expression.GoTo_Normal(); } }
    }
    face->Update();
  }
  fclose(f); fclose(t); return 0;
}

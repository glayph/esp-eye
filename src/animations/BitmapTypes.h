#ifndef _BITMAPTYPES_h
#define _BITMAPTYPES_h

#include <Arduino.h>

#ifndef PROGMEM
#define PROGMEM
#endif

#ifndef pgm_read_byte
#define pgm_read_byte(addr) (*(reinterpret_cast<const uint8_t*>(addr)))
#endif

struct BitmapFrameDesc {
    const uint8_t* data;
    uint16_t size;
};

struct BitmapAnimSeq {
    const BitmapFrameDesc* frames;
    uint16_t frameCount;
    uint8_t fps;
    bool loop;
};

#endif

#ifndef COMMON_h
#define COMMON_h

#include <U8g2lib.h>

// ---------------------------------------------------------------
//  Feature & Sensor Flags (Core: Emotions + Object Tracking)
// ---------------------------------------------------------------
#ifndef USE_CONTROLS
#define USE_CONTROLS 0
#endif

#ifndef ENABLE_SERIAL_DEMO
#define ENABLE_SERIAL_DEMO 1
#endif

// Set to 1 when external/ESP32-CAM FOMO object tracking coordinates are fed in
#ifndef ENABLE_CAMERA
#define ENABLE_CAMERA 1
#endif

// Set to 1 when an amplified analog microphone / sound sensor is connected to SOUND_SENSOR_PIN
// Note: Verify GPIO/ADC1 pin compatibility for your exact ESP32 board (GPIO 34 is ADC1_CH6, input-only).
#ifndef ENABLE_SOUND_WAKE
#define ENABLE_SOUND_WAKE 1
#endif

#ifndef SOUND_SENSOR_PIN
#define SOUND_SENSOR_PIN 34
#endif

// ---------------------------------------------------------------
//  Display wiring  (edit this block to match your OLED module)
// ---------------------------------------------------------------
// 0 = I2C OLED (4 pins: GND VCC SCL SDA)
// 1 = SPI OLED (7/8 pins: GND VCC D0/SCK D1/MOSI RES DC CS)
#define OLED_USE_SPI 0

// I2C pins (ESP32 dev kit v1 defaults are SDA=21, SCL=22).
// The original author's board with a built-in OLED used SDA=5, SCL=4.
#define OLED_SDA 21
#define OLED_SCL 22

// SPI pins (SCK=18 and MOSI=23 are fixed by the ESP32 hardware VSPI)
#define OLED_CS  5
#define OLED_DC  16
#define OLED_RST 17

// A faster bus = more frames per second = smoother, livelier motion.
#if OLED_USE_SPI
  #define OLED_BUS_CLOCK 8000000UL
  typedef U8G2_SSD1306_128X64_NONAME_F_4W_HW_SPI OledDisplay;
#else
  #define OLED_BUS_CLOCK 400000UL
  typedef U8G2_SSD1306_128X64_NONAME_F_HW_I2C OledDisplay;
#endif

extern OledDisplay u8g2;

#endif

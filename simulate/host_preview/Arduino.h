// Minimal host-side Arduino mock (verification only)
#pragma once
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <algorithm>
#include <string>
typedef uint8_t byte;
extern uint64_t g_micros;
inline unsigned long micros() { return (unsigned long)g_micros; }
inline unsigned long millis() { return (unsigned long)(g_micros / 1000ULL); }
inline long random(long m) { return m <= 0 ? 0 : rand() % m; }
inline long random(long a, long b) { return a >= b ? a : a + rand() % (b - a); }
inline void randomSeed(unsigned long s) { srand((unsigned)s); }
inline void yield() {}
#define PI 3.14159265358979f
using std::min;
using std::max;
#define constrain(x,lo,hi) ((x)<(lo)?(lo):((x)>(hi)?(hi):(x)))
struct SerialMock { template<class T> void print(T){} template<class T> void println(T){} void println(){} };
extern SerialMock Serial;

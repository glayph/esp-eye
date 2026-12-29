/***************************************************
 * NaturalMotion.h - statistics of living eyes
 *
 * Real eyes are not driven by uniform random numbers. Their timing is skewed
 * (many short intervals, a few long ones) and their glance sizes are
 * exponentially distributed (many small shifts, few large ones).
 *
 * Sources (see README "Natural behaviour model"):
 *  - Lee, Badler & Badler, "Eyes Alive" (2002): saccade magnitude
 *    P(A) = 15.7 * exp(-A / 6.9)  (A in degrees), duration D = 25 + 2.4 * A ms,
 *    mutual-gaze fixation ~3.1 s, gaze-away fixation ~0.9 s (talking).
 *  - Spontaneous blink rate ~15-20 / min, gamma-like inter-blink intervals,
 *    blinks cluster at gaze shifts.
 ****************************************************/

#ifndef _NATURAL_MOTION_H
#define _NATURAL_MOTION_H

#include <Arduino.h>
#include <math.h>

// Uniform float in [0, 1)
static inline float NmRand01() {
	return (float)random(0, 10000) / 10000.0f;
}

static inline float NmClamp(float v, float lo, float hi) {
	return v < lo ? lo : (v > hi ? hi : v);
}

// Exponential distribution with the given mean (memoryless "how long until next event")
static inline float NmExp(float mean) {
	float u = NmRand01();
	if (u < 1e-4f) u = 1e-4f;
	return -mean * logf(u);
}

// Gamma(k=2) with the given mean: a sum of two exponentials. Unlike a uniform draw it has
// no instant repeats and a long tail - the shape of real fixation and inter-blink times.
static inline float NmGamma2(float mean) {
	return NmExp(mean * 0.5f) + NmExp(mean * 0.5f);
}

// Pick an index from a small weight table
static inline uint8_t NmPickWeighted(const float* w, uint8_t n) {
	float sum = 0.0f;
	for (uint8_t i = 0; i < n; i++) sum += w[i];
	float r = NmRand01() * sum;
	for (uint8_t i = 0; i < n; i++) {
		r -= w[i];
		if (r < 0.0f) return i;
	}
	return n - 1;
}

#endif

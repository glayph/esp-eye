/***************************************************
Copyright (c) 2023 Alastair Aitchison, Playful Technology, (c) 2020 Luis Llamas
(www.luisllamas.es)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or (at your option) any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program.  If not, see <http://www.gnu.org/licenses
****************************************************/

#ifndef _ANIMATIONS_h
#define _ANIMATIONS_h

#include <Arduino.h>
#include <math.h>

// ---------------------------------------------------------------------------
// Easing Functions (t in [0.0, 1.0])
// ---------------------------------------------------------------------------

static inline float Clamp01(float t) {
	if (t <= 0.0f) return 0.0f;
	if (t >= 1.0f) return 1.0f;
	return t;
}

static inline float EaseLinear(float t) {
	return Clamp01(t);
}

static inline float EaseInQuad(float t) {
	t = Clamp01(t);
	return t * t;
}

static inline float EaseOutQuad(float t) {
	t = Clamp01(t);
	return 1.0f - (1.0f - t) * (1.0f - t);
}

static inline float EaseInOutQuad(float t) {
	t = Clamp01(t);
	return (t < 0.5f) ? (2.0f * t * t) : (1.0f - 2.0f * (1.0f - t) * (1.0f - t));
}

static inline float EaseInCubic(float t) {
	t = Clamp01(t);
	return t * t * t;
}

static inline float EaseOutCubic(float t) {
	t = Clamp01(t);
	float u = 1.0f - t;
	return 1.0f - u * u * u;
}

static inline float EaseInOutCubic(float t) {
	t = Clamp01(t);
	if (t < 0.5f) {
		return 4.0f * t * t * t;
	}
	float u = -2.0f * t + 2.0f;
	return 1.0f - (u * u * u) * 0.5f;
}

static inline float EaseInOutSine(float t) {
	t = Clamp01(t);
	return 0.5f * (1.0f - cosf(3.14159265f * t));
}

static inline float EaseOutSine(float t) {
	t = Clamp01(t);
	return sinf(1.57079632f * t);
}

// Fast start, soft landing with a tiny overshoot - gives eye movements a
// snappy "saccade" feel instead of a mechanical linear slide.
static inline float EaseOutBack(float t) {
	if (t <= 0.0f) return 0.0f;
	if (t >= 1.0f) return 1.0f;
	const float c1 = 0.7f;
	const float c3 = c1 + 1.0f;
	float u = t - 1.0f;
	return 1.0f + c3 * u * u * u + c1 * u * u;
}

static inline float LerpFloat(float a, float b, float t) {
	return a + (b - a) * t;
}

// Minimum-jerk profile: the smoothest possible point-to-point motion (zero velocity
// AND zero acceleration at both ends). This is what human reaching/eye motion follows.
static inline float MinJerk(float t) {
	t = Clamp01(t);
	return t * t * t * (10.0f + t * (-15.0f + 6.0f * t));
}

// Saccade profile: minimum-jerk on a front-loaded time axis, so the eye accelerates
// hard, peaks early (~35% of the way) and lands softly - the skewed velocity curve of a
// real saccade. Unlike EaseOutBack there is NO overshoot, so a vertical glance can never
// "bounce" past its target (that bounce read as the eyes bobbing up and down).
static inline float SaccadeEase(float t) {
	t = Clamp01(t);
	float w = 1.0f - powf(1.0f - t, 1.35f);
	return MinJerk(w);
}

// ---------------------------------------------------------------------------
// Animation Primitives
// ---------------------------------------------------------------------------

class IAnimation {
public:
	virtual ~IAnimation() = default;
	virtual float GetValue() = 0;
	virtual float GetValue(unsigned long overWriteMillis) = 0;
	virtual unsigned long GetElapsed() = 0;

private:
	virtual float Calculate(unsigned long elapsedMillis) = 0;
};

class AnimationBase : public IAnimation {
  public:
	  AnimationBase(unsigned long interval) : Interval(interval), StarTime(millis()), IsActive(true) {}

	  unsigned long Interval;
	  unsigned long StarTime;
	  bool IsActive;

	  virtual void Restart() {
		  StarTime = millis();
		  IsActive = true;
	  }
	  virtual void Stop() {
		  IsActive = false;
	  }
	  void SetInterval(unsigned long interval) {
		  Interval = (interval == 0) ? 1 : interval;
	  }
	  bool IsFinished() {
		  return !IsActive || GetElapsed() >= Interval;
	  }
	  float GetProgress() {
		  if (Interval == 0) return 1.0f;
		  unsigned long e = GetElapsed();
		  if (e >= Interval) return 1.0f;
		  return static_cast<float>(e) / static_cast<float>(Interval);
	  }
	  float GetValue() override final {
		  return GetValue(GetElapsed());
	  }
	  float GetValue(unsigned long elapsedMillis) override final {
		  return Calculate(elapsedMillis);
	  }
	  unsigned long GetElapsed() override {
		  return static_cast<unsigned long>(millis() - StarTime);
	  }

  protected:
	  float Calculate(unsigned long elapsedMillis) override {
		  (void)elapsedMillis;
		  return 0.0f;
	  }
};

class DeltaAnimation : public AnimationBase {
  public:
	  DeltaAnimation(unsigned long interval) : AnimationBase(interval) {}
	  float Calculate(unsigned long elapsedMillis) override {
		  if (elapsedMillis < Interval) {
			  return 0.0f;
		  }
		  return 1.0f;
	  }
};

class StepAnimation : public AnimationBase {
  public:
	  StepAnimation(unsigned long interval) : AnimationBase(interval) {}

	  float Calculate(unsigned long elapsedMillis) override {
		  if (elapsedMillis < Interval) {
			  return 0.0f;
		  }
		  return 1.0f;
	  }
};

class RampAnimation : public AnimationBase {
public:
	RampAnimation(unsigned long interval) : AnimationBase(interval) {}

	float Calculate(unsigned long elapsedMillis) override {
		if (Interval == 0) return 1.0f;
		if (elapsedMillis < Interval) {
			return static_cast<float>(elapsedMillis) / static_cast<float>(Interval);
		}
		return 1.0f;
	}
};

class TriangleAnimation : public AnimationBase {
public:
	TriangleAnimation(unsigned long interval) : AnimationBase(interval) {
		_t0 = interval / 2;
		_t1 = interval - _t0;
	}
	TriangleAnimation(unsigned long t0, unsigned long t1) : AnimationBase(t0 + t1) {
		_t0 = t0;
		_t1 = t1;
	}
	float Calculate(unsigned long elapsedMillis) override {
		if (Interval == 0) return 0.0f;
		unsigned long mod = elapsedMillis % Interval;
		if (mod < _t0) {
			return (_t0 == 0) ? 1.0f : static_cast<float>(mod) / static_cast<float>(_t0);
		}
		return (_t1 == 0) ? 0.0f : 1.0f - (static_cast<float>(mod - _t0)) / static_cast<float>(_t1);
	}
	unsigned long _t0;
	unsigned long _t1;
};

class TrapeziumAnimation : public AnimationBase {
public:
	TrapeziumAnimation(unsigned long t) : AnimationBase(t) {
		_t0 = t / 3;
		_t1 = _t0;
		_t2 = t - _t0 - _t1;
	}
	TrapeziumAnimation(unsigned long t0, unsigned long t1, unsigned long t2) : AnimationBase(t0 + t1 + t2) {
		_t0 = t0;
		_t1 = t1;
		_t2 = t2;
	}
	void SetTimings(unsigned long t0, unsigned long t1, unsigned long t2) {
		_t0 = t0;
		_t1 = t1;
		_t2 = t2;
		Interval = _t0 + _t1 + _t2;
	}
	float Calculate(unsigned long elapsedMillis) override {
		if (!IsActive || elapsedMillis > Interval) return 0.0f;
		if (elapsedMillis < _t0) {
			return (_t0 == 0) ? 1.0f : static_cast<float>(elapsedMillis) / static_cast<float>(_t0);
		}
		else if (elapsedMillis < _t0 + _t1) {
			return 1.0f;
		}
		else {
			return (_t2 == 0) ? 0.0f : 1.0f - (static_cast<float>(elapsedMillis - _t1 - _t0)) / static_cast<float>(_t2);
		}
	}

	unsigned long _t0;
	unsigned long _t1;
	unsigned long _t2;
};

class TrapeziumPulseAnimation : public AnimationBase {
public:
	TrapeziumPulseAnimation(unsigned long t) : AnimationBase(t) {
		_t0 = 0;
		_t1 = t / 3;
		_t2 = t - _t1 - _t1;
		_t3 = _t1;
		_t4 = 0;
	}

	TrapeziumPulseAnimation(unsigned long t0, unsigned long t1, unsigned long t2) : AnimationBase(t0 + t1 + t2) {
		_t0 = 0;
		_t1 = t0;
		_t2 = t1;
		_t3 = t2;
		_t4 = 0;
	}

	TrapeziumPulseAnimation(unsigned long t0, unsigned long t1, unsigned long t2, unsigned long t3, unsigned long t4) : AnimationBase(t0 + t1 + t2 + t3 + t4) {
		_t0 = t0;
		_t1 = t1;
		_t2 = t2;
		_t3 = t3;
		_t4 = t4;
	}

	float Calculate(unsigned long elapsedMillis) override {
		if (Interval == 0) return 0.0f;
		unsigned long elapsed = elapsedMillis % Interval;

		if (elapsed < _t0) {
			return 0.0f;
		}
		if (elapsed < _t0 + _t1) {
			return (_t1 == 0) ? 1.0f : static_cast<float>(elapsed - _t0) / static_cast<float>(_t1);
		}
		else if (elapsed < _t0 + _t1 + _t2) {
			return 1.0f;
		}
		else if (elapsed < _t0 + _t1 + _t2 + _t3) {
			return (_t3 == 0) ? 0.0f : 1.0f - (static_cast<float>(elapsed - _t2 - _t1 - _t0)) / static_cast<float>(_t3);
		}
		return 0.0f;
	}

	void SetInterval(uint16_t t) {
		_t0 = 0;
		_t1 = t / 3;
		_t2 = t - _t1 - _t1;
		_t3 = _t1;
		_t4 = 0;
		Interval = _t0 + _t1 + _t2 + _t3 + _t4;
	}

	void SetTriangle(uint16_t t, uint16_t delay) {
		_t0 = 0;
		_t1 = t / 2;
		_t2 = 0;
		_t3 = _t1;
		_t4 = delay;
		Interval = _t0 + _t1 + _t2 + _t3 + _t4;
	}

	void SetTriangleCuadrature(uint16_t t, uint16_t delay) {
		_t0 = delay;
		_t1 = t / 2;
		_t2 = 0;
		_t3 = _t1;
		_t4 = 0;
		Interval = _t0 + _t1 + _t2 + _t3 + _t4;
	}

	void SetPulse(uint16_t t, uint16_t delay) {
		_t0 = 0;
		_t1 = t / 3;
		_t2 = t - _t1 - _t1;
		_t3 = _t1;
		_t4 = delay;
		Interval = _t0 + _t1 + _t2 + _t3 + _t4;
	}

	void SetPulseCuadrature(uint16_t t, uint16_t delay) {
		_t0 = delay;
		_t1 = t / 3;
		_t2 = t - _t1 - _t1;
		_t3 = _t1;
		_t4 = 0;
		Interval = _t0 + _t1 + _t2 + _t3 + _t4;
	}

	void SetInterval(uint16_t t0, uint16_t t1, uint16_t t2, uint16_t t3, uint16_t t4) {
		_t0 = t0;
		_t1 = t1;
		_t2 = t2;
		_t3 = t3;
		_t4 = t4;
		Interval = _t0 + _t1 + _t2 + _t3 + _t4;
	}

	unsigned long _t0;
	unsigned long _t1;
	unsigned long _t2;
	unsigned long _t3;
	unsigned long _t4;
};

#endif
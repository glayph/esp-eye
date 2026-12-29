/***************************************************
Copyright (c) 2023 Alastair Aitchison, Playful Technology, 2020 Luis Llamas (www.luisllamas.es)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or (at your option) any later version. 

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program.  If not, see <http://www.gnu.org/licenses 
****************************************************/

/**
 * EyePresets.h
 * Defines the eye config associated with each emotion
 */

#ifndef _EYEPRESETS_h
#define _EYEPRESETS_h

#include <Arduino.h>
#include "EyeConfig.h"

static const EyeConfig Preset_Normal = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 42,
	.Width = 38,
	.Slope_Top = 0,
	.Slope_Bottom = 0,
	.Radius_Top = 17,
	.Radius_Bottom = 15,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Happy = {
	.OffsetX = 0,
	.OffsetY = 1,
	.Height = 24,
	.Width = 40,
	.Slope_Top = -0.05,
	.Slope_Bottom = -0.18,
	.Radius_Top = 12,
	.Radius_Bottom = 6,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 6,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Glee = {
	.OffsetX = 0,
	.OffsetY = 2,
	.Height = 12,
	.Width = 44,
	.Slope_Top = 0,
	.Slope_Bottom = 0,
	.Radius_Top = 12,
	.Radius_Bottom = 0,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 10,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Sad = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 15,
	.Width = 40,
	.Slope_Top = -0.5,
	.Slope_Bottom = 0,
	.Radius_Top = 1,
	.Radius_Bottom = 10,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Worried = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 25,
	.Width = 40,
	.Slope_Top = -0.1,
	.Slope_Bottom = 0,
	.Radius_Top = 6,
	.Radius_Bottom = 10,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Worried_Alt = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 35,
	.Width = 40,
	.Slope_Top = -0.2,
	.Slope_Bottom = 0,
	.Radius_Top = 6,
	.Radius_Bottom = 10,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Focused = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 14,
	.Width = 40,
	.Slope_Top = 0.2,
	.Slope_Bottom = 0,
	.Radius_Top = 3,
	.Radius_Bottom = 1,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Annoyed = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 12,
	.Width = 40,
	.Slope_Top = 0,
	.Slope_Bottom = 0,
	.Radius_Top = 0,
	.Radius_Bottom = 10,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Annoyed_Alt = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 5,
	.Width = 40,
	.Slope_Top = 0,
	.Slope_Bottom = 0,
	.Radius_Top = 0,
	.Radius_Bottom = 4,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Surprised = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 50,
	.Width = 42,
	.Slope_Top = 0,
	.Slope_Bottom = 0,
	.Radius_Top = 22,
	.Radius_Bottom = 22,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Skeptic = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 42,
	.Width = 38,
	.Slope_Top = 0,
	.Slope_Bottom = 0,
	.Radius_Top = 16,
	.Radius_Bottom = 14,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Skeptic_Alt = {
	.OffsetX = 0,
	.OffsetY = -6,
	.Height = 26,
	.Width = 40,
	.Slope_Top = 0.3,
	.Slope_Bottom = 0,
	.Radius_Top = 1,
	.Radius_Bottom = 10,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Frustrated = {
	.OffsetX = 0,
	.OffsetY = -3,
	.Height = 15,
	.Width = 42,
	.Slope_Top = 0.35,
	.Slope_Bottom = 0.05,
	.Radius_Top = 1,
	.Radius_Bottom = 8,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Unimpressed = {
	.OffsetX = 4,
	.OffsetY = 0,
	.Height = 13,
	.Width = 44,
	.Slope_Top = 0,
	.Slope_Bottom = 0,
	.Radius_Top = 0,
	.Radius_Bottom = 4,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Unimpressed_Alt = {
	.OffsetX = 3,
	.OffsetY = -3,
	.Height = 22,
	.Width = 40,
	.Slope_Top = 0,
	.Slope_Bottom = 0,
	.Radius_Top = 1,
	.Radius_Bottom = 16,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Sleepy = {
	.OffsetX = 0,
	.OffsetY = -3,
	.Height = 16,
	.Width = 40,
	.Slope_Top = -0.45,
	.Slope_Bottom = -0.35,
	.Radius_Top = 4,
	.Radius_Bottom = 6,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Sleepy_Alt = {
	.OffsetX = 0,
	.OffsetY = -2,
	.Height = 8,
	.Width = 40,
	.Slope_Top = -0.5,
	.Slope_Bottom = -0.5,
	.Radius_Top = 3,
	.Radius_Bottom = 3,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Suspicious = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 28,
	.Width = 40,
	.Slope_Top = 0.08,
	.Slope_Bottom = 0,
	.Radius_Top = 8,
	.Radius_Bottom = 4,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Suspicious_Alt = {
	.OffsetX = 0,
	.OffsetY = -2,
	.Height = 13,
	.Width = 40,
	.Slope_Top = 0.32,
	.Slope_Bottom = 0,
	.Radius_Top = 2,
	.Radius_Bottom = 3,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Squint = {
	.OffsetX = -6,
	.OffsetY = -1,
	.Height = 18,
	.Width = 36,
	.Slope_Top = 0.16,
	.Slope_Bottom = -0.10,
	.Radius_Top = 4,
	.Radius_Bottom = 5,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Squint_Alt = {
	.OffsetX = 5,
	.OffsetY = 0,
	.Height = 20,
	.Width = 20,
	.Slope_Top = 0,
	.Slope_Bottom = 0,
	.Radius_Top = 5,
	.Radius_Bottom = 5,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Angry = {
	.OffsetX = -3,
	.OffsetY = 0,
	.Height = 20,
	.Width = 40,
	.Slope_Top = 0.3,
	.Slope_Bottom = 0,
	.Radius_Top = 2,
	.Radius_Bottom = 12,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Furious = {
	.OffsetX = -2,
	.OffsetY = 1,
	.Height = 28,
	.Width = 44,
	.Slope_Top = 0.58,
	.Slope_Bottom = 0.08,
	.Radius_Top = 1,
	.Radius_Bottom = 6,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Scared = {
	.OffsetX = -1,
	.OffsetY = 2,
	.Height = 42,
	.Width = 34,
	.Slope_Top = -0.28,
	.Slope_Bottom = 0.06,
	.Radius_Top = 16,
	.Radius_Bottom = 14,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Awe = {
	.OffsetX = 2,
	.OffsetY = 0,
	.Height = 38,
	.Width = 44,
	.Slope_Top = -0.1,
	.Slope_Bottom = 0.1,
	.Radius_Top = 17,
	.Radius_Bottom = 15,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

// ---- New AI Assistant Expression Presets ----

static const EyeConfig Preset_Curious = {
	.OffsetX = 0,
	.OffsetY = 2,
	.Height = 45,
	.Width = 40,
	.Slope_Top = -0.12f,
	.Slope_Bottom = 0,
	.Radius_Top = 17,
	.Radius_Bottom = 15,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Curious_Alt = {
	.OffsetX = 0,
	.OffsetY = -1,
	.Height = 36,
	.Width = 36,
	.Slope_Top = 0.08f,
	.Slope_Bottom = 0,
	.Radius_Top = 14,
	.Radius_Bottom = 12,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Confused = {
	.OffsetX = 0,
	.OffsetY = 2,
	.Height = 42,
	.Width = 38,
	.Slope_Top = -0.15f,
	.Slope_Bottom = 0,
	.Radius_Top = 16,
	.Radius_Bottom = 14,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Confused_Alt = {
	.OffsetX = 0,
	.OffsetY = -4,
	.Height = 22,
	.Width = 38,
	.Slope_Top = 0.28f,
	.Slope_Bottom = 0,
	.Radius_Top = 2,
	.Radius_Bottom = 10,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Excited = {
	.OffsetX = 0,
	.OffsetY = 2,
	.Height = 46,
	.Width = 42,
	.Slope_Top = 0,
	.Slope_Bottom = 0,
	.Radius_Top = 19,
	.Radius_Bottom = 17,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Thinking = {
	.OffsetX = 0,
	.OffsetY = 3,
	.Height = 32,
	.Width = 40,
	.Slope_Top = 0.1f,
	.Slope_Bottom = 0,
	.Radius_Top = 6,
	.Radius_Bottom = 8,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Thinking_Alt = {
	.OffsetX = 0,
	.OffsetY = 1,
	.Height = 28,
	.Width = 40,
	.Slope_Top = -0.05f,
	.Slope_Bottom = 0,
	.Radius_Top = 6,
	.Radius_Bottom = 8,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Listening = {
	.OffsetX = 0,
	.OffsetY = 1,
	.Height = 44,
	.Width = 40,
	.Slope_Top = 0,
	.Slope_Bottom = 0,
	.Radius_Top = 17,
	.Radius_Bottom = 15,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Playful = {
	.OffsetX = 0,
	.OffsetY = 1,
	.Height = 24,
	.Width = 42,
	.Slope_Top = -0.08f,
	.Slope_Bottom = 0,
	.Radius_Top = 10,
	.Radius_Bottom = 4,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Shy = {
	.OffsetX = 0,
	.OffsetY = -5,
	.Height = 24,
	.Width = 36,
	.Slope_Top = -0.25f,
	.Slope_Bottom = 0,
	.Radius_Top = 8,
	.Radius_Bottom = 10,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Drowsy = {
	.OffsetX = 0,
	.OffsetY = -4,
	.Height = 10,
	.Width = 42,
	.Slope_Top = -0.35f,
	.Slope_Bottom = -0.2f,
	.Radius_Top = 3,
	.Radius_Bottom = 4,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Drowsy_Alt = {
	.OffsetX = 0,
	.OffsetY = -4,
	.Height = 7,
	.Width = 42,
	.Slope_Top = -0.35f,
	.Slope_Bottom = -0.2f,
	.Radius_Top = 2,
	.Radius_Bottom = 3,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Wink_Open = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 42,
	.Width = 38,
	.Slope_Top = 0,
	.Slope_Bottom = 0,
	.Radius_Top = 17,
	.Radius_Bottom = 15,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Wink_Closed = {
	.OffsetX = 0,
	.OffsetY = -2,
	.Height = 6,
	.Width = 44,
	.Slope_Top = 0,
	.Slope_Bottom = 0,
	.Radius_Top = 5,
	.Radius_Bottom = 0,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

static const EyeConfig Preset_Attentive = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 43,
	.Width = 38,
	.Slope_Top = 0.05f,
	.Slope_Bottom = 0,
	.Radius_Top = 17,
	.Radius_Bottom = 15,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};


// Extended 22 Emotions
static const EyeConfig Preset_Love = {
	.OffsetX = 0,
	.OffsetY = 2,
	.Height = 34,
	.Width = 42,
	.Slope_Top = -0.15f,
	.Slope_Bottom = 0.25f,
	.Radius_Top = 18,
	.Radius_Bottom = 12,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Adoring = {
	.OffsetX = 0,
	.OffsetY = 2,
	.Height = 46,
	.Width = 40,
	.Slope_Top = -0.20f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 19,
	.Radius_Bottom = 17,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Bored = {
	.OffsetX = 0,
	.OffsetY = -2,
	.Height = 18,
	.Width = 42,
	.Slope_Top = 0.05f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 6,
	.Radius_Bottom = 10,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Mischievous = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 28,
	.Width = 40,
	.Slope_Top = 0.38f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 10,
	.Radius_Bottom = 14,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Mischievous_Alt = {
	.OffsetX = 0,
	.OffsetY = 1,
	.Height = 36,
	.Width = 40,
	.Slope_Top = 0.15f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 14,
	.Radius_Bottom = 15,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Dizzy = {
	.OffsetX = 0,
	.OffsetY = 4,
	.Height = 30,
	.Width = 34,
	.Slope_Top = -0.25f,
	.Slope_Bottom = 0.10f,
	.Radius_Top = 14,
	.Radius_Bottom = 14,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Dizzy_Alt = {
	.OffsetX = 0,
	.OffsetY = -4,
	.Height = 24,
	.Width = 34,
	.Slope_Top = 0.25f,
	.Slope_Bottom = -0.10f,
	.Radius_Top = 12,
	.Radius_Bottom = 12,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Shocked = {
	.OffsetX = 0,
	.OffsetY = 1,
	.Height = 50,
	.Width = 42,
	.Slope_Top = 0.00f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 20,
	.Radius_Bottom = 20,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Pleading = {
	.OffsetX = 0,
	.OffsetY = -1,
	.Height = 44,
	.Width = 38,
	.Slope_Top = -0.38f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 18,
	.Radius_Bottom = 16,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Smug = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 22,
	.Width = 40,
	.Slope_Top = 0.22f,
	.Slope_Bottom = 0.10f,
	.Radius_Top = 8,
	.Radius_Bottom = 12,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Smug_Alt = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 26,
	.Width = 40,
	.Slope_Top = 0.12f,
	.Slope_Bottom = 0.10f,
	.Radius_Top = 10,
	.Radius_Bottom = 12,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Embarrassed = {
	.OffsetX = 0,
	.OffsetY = -4,
	.Height = 16,
	.Width = 36,
	.Slope_Top = -0.28f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 8,
	.Radius_Bottom = 10,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Daydreaming = {
	.OffsetX = 0,
	.OffsetY = 5,
	.Height = 34,
	.Width = 38,
	.Slope_Top = -0.10f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 16,
	.Radius_Bottom = 14,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Alert = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 46,
	.Width = 36,
	.Slope_Top = 0.08f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 16,
	.Radius_Bottom = 14,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Startled = {
	.OffsetX = 0,
	.OffsetY = 3,
	.Height = 48,
	.Width = 38,
	.Slope_Top = -0.12f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 18,
	.Radius_Bottom = 18,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Startled_Alt = {
	.OffsetX = 0,
	.OffsetY = 2,
	.Height = 42,
	.Width = 38,
	.Slope_Top = -0.05f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 17,
	.Radius_Bottom = 17,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Grumpy = {
	.OffsetX = 0,
	.OffsetY = -3,
	.Height = 18,
	.Width = 42,
	.Slope_Top = 0.45f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 4,
	.Radius_Bottom = 10,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Crying = {
	.OffsetX = 0,
	.OffsetY = -4,
	.Height = 22,
	.Width = 38,
	.Slope_Top = -0.45f,
	.Slope_Bottom = 0.15f,
	.Radius_Top = 10,
	.Radius_Bottom = 12,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Nervous = {
	.OffsetX = 0,
	.OffsetY = 0,
	.Height = 32,
	.Width = 36,
	.Slope_Top = -0.22f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 14,
	.Radius_Bottom = 14,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Nervous_Alt = {
	.OffsetX = 0,
	.OffsetY = -1,
	.Height = 28,
	.Width = 36,
	.Slope_Top = -0.15f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 13,
	.Radius_Bottom = 13,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Proud = {
	.OffsetX = 0,
	.OffsetY = 3,
	.Height = 34,
	.Width = 40,
	.Slope_Top = 0.10f,
	.Slope_Bottom = 0.25f,
	.Radius_Top = 14,
	.Radius_Bottom = 10,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Silly = {
	.OffsetX = 0,
	.OffsetY = 3,
	.Height = 44,
	.Width = 38,
	.Slope_Top = 0.00f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 18,
	.Radius_Bottom = 16,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Silly_Alt = {
	.OffsetX = 0,
	.OffsetY = -2,
	.Height = 24,
	.Width = 40,
	.Slope_Top = 0.20f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 10,
	.Radius_Bottom = 12,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Cozy = {
	.OffsetX = 0,
	.OffsetY = -2,
	.Height = 14,
	.Width = 42,
	.Slope_Top = 0.00f,
	.Slope_Bottom = 0.10f,
	.Radius_Top = 10,
	.Radius_Bottom = 6,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Eager = {
	.OffsetX = 0,
	.OffsetY = 2,
	.Height = 45,
	.Width = 41,
	.Slope_Top = -0.05f,
	.Slope_Bottom = 0.10f,
	.Radius_Top = 18,
	.Radius_Bottom = 16,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Jealous = {
	.OffsetX = 4,
	.OffsetY = 0,
	.Height = 20,
	.Width = 40,
	.Slope_Top = 0.35f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 6,
	.Radius_Bottom = 10,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Jealous_Alt = {
	.OffsetX = 4,
	.OffsetY = 0,
	.Height = 20,
	.Width = 40,
	.Slope_Top = 0.25f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 6,
	.Radius_Bottom = 10,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Relieved = {
	.OffsetX = 0,
	.OffsetY = -1,
	.Height = 24,
	.Width = 42,
	.Slope_Top = -0.12f,
	.Slope_Bottom = 0.12f,
	.Radius_Top = 12,
	.Radius_Bottom = 10,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};
static const EyeConfig Preset_Zen = {
	.OffsetX = 0,
	.OffsetY = -2,
	.Height = 8,
	.Width = 44,
	.Slope_Top = 0.00f,
	.Slope_Bottom = 0.00f,
	.Radius_Top = 6,
	.Radius_Bottom = 2,
	.Inverse_Radius_Top = 0,
	.Inverse_Radius_Bottom = 0,
	.Inverse_Offset_Top = 0,
	.Inverse_Offset_Bottom = 0
};

#endif

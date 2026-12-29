/***************************************************
Copyright (c) 2020 Luis Llamas
(www.luisllamas.es)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or (at your option) any later version. 

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program.  If not, see <http://www.gnu.org/licenses
****************************************************/

#include "Face.h"
#include "FaceBehavior.h"
#include "FaceEmotions.hpp"

FaceBehavior::FaceBehavior(Face& face) : _face(face), Timer(500) {
	Timer.Start();
	Clear();
	CurrentEmotion = eEmotions::Normal;
	Emotions[(int)eEmotions::Normal] = 1.0;
}

void FaceBehavior::SetEmotion(eEmotions emotion, float value) {
	Emotions[emotion] = value;
}

float FaceBehavior::GetEmotion(eEmotions emotion) {
	return Emotions[emotion];
}

void FaceBehavior::Clear() {
	for (int emotion = 0; emotion < eEmotions::EMOTIONS_COUNT; emotion++) {
		Emotions[emotion] = 0.0;
	}
}

// Use roulette wheel to select a new emotion, based on assigned weights
eEmotions FaceBehavior::GetRandomEmotion() {

  // Calculate the total sum of all emotional weights
	float sum_of_weight = 0;
	for (int emotion = 0; emotion < eEmotions::EMOTIONS_COUNT; emotion++) {
		sum_of_weight += Emotions[emotion];
	}
  // If no weights have been assigned, default to "normal" emotion
	if (sum_of_weight == 0) {
		return eEmotions::Normal;
	}
  // Now pick a random number that lies somewhere in the range of total weights
	float rand = random(0, 1000 * sum_of_weight) / 1000.0;
  // Loop over emotions and select the one whose probabity distribution contains
  // the value in which the random number lies
	float acc = 0;
	for (int emotion = 0; emotion < eEmotions::EMOTIONS_COUNT; emotion++) {
		if (Emotions[emotion] == 0) continue;
		acc += Emotions[emotion];
		if (rand <= acc) {
			return (eEmotions)emotion;
		}
	}
  // If something goes wrong in the calculation, return "normal"
	return eEmotions::Normal;
}

void FaceBehavior::Update() {
	Timer.Update();

	if (Timer.IsExpired()) {
		Timer.Reset();
		if (MaxInterval > MinInterval) {
			Timer.SetIntervalMillis(random(MinInterval, MaxInterval));
		}
		eEmotions newEmotion = GetRandomEmotion();
		if (CurrentEmotion != newEmotion) {
			GoToEmotion(newEmotion);
		}
	}
}

void FaceBehavior::GoToEmotion(eEmotions emotion) {
	// Bitmap-only mode: legacy procedural Expression.GoTo_* disabled.
	CurrentEmotion = emotion;
	return;

  // Set the currentEmotion to the desired emotion
	CurrentEmotion = emotion;

  // Apply the emotion's animated profile (entry, micro-expression, idle, blink)
	_face.AnimManager.SetBaseEmotion(CurrentEmotion, true);

  // A quick blink as the mood changes - natural, and it hides the shape morph
	_face.Blink.Blink(BLINK_QUICK);

  // Call the appropriate expression transition function
	switch (CurrentEmotion) {
    case eEmotions::Normal:      _face.Expression.GoTo_Normal(); break;
    case eEmotions::Angry:       _face.Expression.GoTo_Angry(); break;
    case eEmotions::Glee:        _face.Expression.GoTo_Glee(); break;
    case eEmotions::Happy:       _face.Expression.GoTo_Happy(); break;
    case eEmotions::Sad:         _face.Expression.GoTo_Sad(); break;
    case eEmotions::Worried:     _face.Expression.GoTo_Worried(); break;
    case eEmotions::Focused:     _face.Expression.GoTo_Focused(); break;
    case eEmotions::Annoyed:     _face.Expression.GoTo_Annoyed(); break;
    case eEmotions::Surprised:   _face.Expression.GoTo_Surprised(); break;
    case eEmotions::Skeptic:     _face.Expression.GoTo_Skeptic(); break;
    case eEmotions::Frustrated:  _face.Expression.GoTo_Frustrated(); break;
    case eEmotions::Unimpressed: _face.Expression.GoTo_Unimpressed(); break;
    case eEmotions::Sleepy:      _face.Expression.GoTo_Sleepy(); break;
    case eEmotions::Suspicious:  _face.Expression.GoTo_Suspicious(); break;
    case eEmotions::Squint:      _face.Expression.GoTo_Squint(); break;
    case eEmotions::Furious:     _face.Expression.GoTo_Furious(); break;
    case eEmotions::Scared:      _face.Expression.GoTo_Scared(); break;
    case eEmotions::Awe:         _face.Expression.GoTo_Awe(); break;
    case eEmotions::Curious:     _face.Expression.GoTo_Curious(); break;
    case eEmotions::Confused:    _face.Expression.GoTo_Confused(); break;
    case eEmotions::Excited:     _face.Expression.GoTo_Excited(); break;
    case eEmotions::Thinking:    _face.Expression.GoTo_Thinking(); break;
    case eEmotions::Listening:   _face.Expression.GoTo_Listening(); break;
    case eEmotions::Playful:     _face.Expression.GoTo_Playful(); break;
    case eEmotions::Shy:         _face.Expression.GoTo_Shy(); break;
    case eEmotions::Drowsy:      _face.Expression.GoTo_Drowsy(); break;
    case eEmotions::Wink:        _face.Expression.GoTo_Wink(); break;
    case eEmotions::Attentive:   _face.Expression.GoTo_Attentive(); break;
    case eEmotions::Love: _face.Expression.GoTo_Love(); break;
    case eEmotions::Adoring: _face.Expression.GoTo_Adoring(); break;
    case eEmotions::Bored: _face.Expression.GoTo_Bored(); break;
    case eEmotions::Mischievous: _face.Expression.GoTo_Mischievous(); break;
    case eEmotions::Dizzy: _face.Expression.GoTo_Dizzy(); break;
    case eEmotions::Shocked: _face.Expression.GoTo_Shocked(); break;
    case eEmotions::Pleading: _face.Expression.GoTo_Pleading(); break;
    case eEmotions::Smug: _face.Expression.GoTo_Smug(); break;
    case eEmotions::Embarrassed: _face.Expression.GoTo_Embarrassed(); break;
    case eEmotions::Daydreaming: _face.Expression.GoTo_Daydreaming(); break;
    case eEmotions::Alert: _face.Expression.GoTo_Alert(); break;
    case eEmotions::Startled: _face.Expression.GoTo_Startled(); break;
    case eEmotions::Grumpy: _face.Expression.GoTo_Grumpy(); break;
    case eEmotions::Crying: _face.Expression.GoTo_Crying(); break;
    case eEmotions::Nervous: _face.Expression.GoTo_Nervous(); break;
    case eEmotions::Proud: _face.Expression.GoTo_Proud(); break;
    case eEmotions::Silly: _face.Expression.GoTo_Silly(); break;
    case eEmotions::Cozy: _face.Expression.GoTo_Cozy(); break;
    case eEmotions::Eager: _face.Expression.GoTo_Eager(); break;
    case eEmotions::Jealous: _face.Expression.GoTo_Jealous(); break;
    case eEmotions::Relieved: _face.Expression.GoTo_Relieved(); break;
    case eEmotions::Zen: _face.Expression.GoTo_Zen(); break;

    default: break;
	}
}
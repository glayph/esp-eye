/***************************************************
Copyright (c) 2020 Luis Llamas
(www.luisllamas.es)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or (at your option) any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program.  If not, see <http://www.gnu.org/licenses
****************************************************/

#include "FaceExpression.h"
#include "Face.h"

FaceExpression::FaceExpression(Face& face) : _face(face)
{
}

void FaceExpression::SetPupilSizes(float size)
{
	_face.RightEye.Pupil.SetExpressionSize(size);
	_face.LeftEye.Pupil.SetExpressionSize(size);
}

void FaceExpression::ClearVariations()
{
	// Every expression starts from a perfectly still shape. The old code added a default
	// "breathing" bob here (1px vertical + 2px height, a different speed per eye), which is
	// what made the eyes drift up and down and out of phase with each other, and shrink in
	// and out of the pupil-visibility threshold. Idle life now comes from gaze saccades,
	// blinks and the pupil (see LookAssistant / BlinkAssistant / Pupil), never from moving
	// the eye shape. Variations stay available for deliberate, explicit one-off effects.
	_face.RightEye.Variation1.Clear();
	_face.RightEye.Variation2.Clear();
	_face.LeftEye.Variation1.Clear();
	_face.LeftEye.Variation2.Clear();

	// Reset persistent eyelid closure unless an expression/animation sets it
	_face.RightEye.BlinkTransformation.SetBaseClosure(0.0f, 300);
	_face.LeftEye.BlinkTransformation.SetBaseClosure(0.0f, 300);
}

void FaceExpression::GoTo_Normal()
{
	ClearVariations();
	SetPupilSizes(1.0f);


	_face.RightEye.TransitionTo(Preset_Normal);
	_face.LeftEye.TransitionTo(Preset_Normal);
}

void FaceExpression::GoTo_Angry()
{
	ClearVariations();
	SetPupilSizes(0.75f);

	_face.RightEye.TransitionTo(Preset_Angry);
	_face.LeftEye.TransitionTo(Preset_Angry);
}

void FaceExpression::GoTo_Glee()
{
	ClearVariations();
	SetPupilSizes(1.15f);

	_face.RightEye.TransitionTo(Preset_Glee);
	_face.LeftEye.TransitionTo(Preset_Glee);
}

void FaceExpression::GoTo_Happy()
{
	ClearVariations();
	SetPupilSizes(1.15f);
	_face.RightEye.TransitionTo(Preset_Happy);
	_face.LeftEye.TransitionTo(Preset_Happy);
}

void FaceExpression::GoTo_Sad()
{
	ClearVariations();
	SetPupilSizes(1.05f);
	_face.RightEye.TransitionTo(Preset_Sad);
	_face.LeftEye.TransitionTo(Preset_Sad);
}

void FaceExpression::GoTo_Worried()
{
	ClearVariations();
	SetPupilSizes(1.12f);
	_face.RightEye.TransitionTo(Preset_Worried);
	_face.LeftEye.TransitionTo(Preset_Worried_Alt);
}

void FaceExpression::GoTo_Focused()
{
	ClearVariations();
	SetPupilSizes(0.72f);
	_face.RightEye.TransitionTo(Preset_Focused);
	_face.LeftEye.TransitionTo(Preset_Focused);
}

void FaceExpression::GoTo_Annoyed()
{
	ClearVariations();
	SetPupilSizes(0.85f);
	_face.RightEye.TransitionTo(Preset_Annoyed);
	_face.LeftEye.TransitionTo(Preset_Annoyed_Alt);
}

void FaceExpression::GoTo_Surprised()
{
	ClearVariations();
	SetPupilSizes(1.38f);
	_face.RightEye.TransitionTo(Preset_Surprised, 220);
	_face.LeftEye.TransitionTo(Preset_Surprised, 220);
}

void FaceExpression::GoTo_Skeptic()
{
	ClearVariations();
	SetPupilSizes(0.92f);
	_face.RightEye.TransitionTo(Preset_Skeptic);
	_face.LeftEye.TransitionTo(Preset_Skeptic_Alt);
}

void FaceExpression::GoTo_Frustrated()
{
	ClearVariations();
	SetPupilSizes(0.80f);
	_face.RightEye.TransitionTo(Preset_Frustrated);
	_face.LeftEye.TransitionTo(Preset_Frustrated);
}

void FaceExpression::GoTo_Unimpressed()
{
	ClearVariations();
	SetPupilSizes(0.88f);
	_face.RightEye.TransitionTo(Preset_Unimpressed);
	_face.LeftEye.TransitionTo(Preset_Unimpressed_Alt);
}

void FaceExpression::GoTo_Sleepy()
{
	ClearVariations();
	SetPupilSizes(0.95f);
	_face.RightEye.TransitionTo(Preset_Sleepy, 550);
	_face.LeftEye.TransitionTo(Preset_Sleepy_Alt, 550);
}

void FaceExpression::GoTo_Suspicious()
{
	ClearVariations();
	SetPupilSizes(0.76f);
	_face.RightEye.TransitionTo(Preset_Suspicious);
	_face.LeftEye.TransitionTo(Preset_Suspicious_Alt);
}

void FaceExpression::GoTo_Squint()
{
	ClearVariations();
	SetPupilSizes(0.78f);


	_face.RightEye.TransitionTo(Preset_Squint);
	_face.LeftEye.TransitionTo(Preset_Squint_Alt);
}

void FaceExpression::GoTo_Furious()
{
	ClearVariations();
	SetPupilSizes(0.68f);

	_face.RightEye.TransitionTo(Preset_Furious);
	_face.LeftEye.TransitionTo(Preset_Furious);
}

void FaceExpression::GoTo_Scared()
{
	ClearVariations();
	SetPupilSizes(1.40f);

	_face.RightEye.TransitionTo(Preset_Scared, 240);
	_face.LeftEye.TransitionTo(Preset_Scared, 240);
}

void FaceExpression::GoTo_Awe()
{
	ClearVariations();
	SetPupilSizes(1.32f);

	_face.RightEye.TransitionTo(Preset_Awe);
	_face.LeftEye.TransitionTo(Preset_Awe);
}

// ---- New AI Assistant Expressions ----

void FaceExpression::GoTo_Curious()
{
	ClearVariations();
	SetPupilSizes(1.16f);

	_face.RightEye.TransitionTo(Preset_Curious, 360);
	_face.LeftEye.TransitionTo(Preset_Curious_Alt, 360);
}

void FaceExpression::GoTo_Confused()
{
	ClearVariations();
	SetPupilSizes(0.95f);

	_face.RightEye.TransitionTo(Preset_Confused, 340);
	_face.LeftEye.TransitionTo(Preset_Confused_Alt, 340);
}

void FaceExpression::GoTo_Excited()
{
	ClearVariations();
	SetPupilSizes(1.32f);


	_face.RightEye.TransitionTo(Preset_Excited, 260);
	_face.LeftEye.TransitionTo(Preset_Excited, 260);
}

void FaceExpression::GoTo_Thinking()
{
	ClearVariations();
	SetPupilSizes(1.06f);

	_face.RightEye.TransitionTo(Preset_Thinking, 380);
	_face.LeftEye.TransitionTo(Preset_Thinking_Alt, 380);
}

void FaceExpression::GoTo_Listening()
{
	ClearVariations();
	SetPupilSizes(1.14f);


	_face.RightEye.TransitionTo(Preset_Listening, 320);
	_face.LeftEye.TransitionTo(Preset_Listening, 320);
}

void FaceExpression::GoTo_Playful()
{
	ClearVariations();
	SetPupilSizes(1.18f);


	_face.RightEye.TransitionTo(Preset_Playful, 300);
	_face.LeftEye.TransitionTo(Preset_Playful, 300);
}

void FaceExpression::GoTo_Shy()
{
	ClearVariations();
	SetPupilSizes(1.10f);

	_face.RightEye.TransitionTo(Preset_Shy, 420);
	_face.LeftEye.TransitionTo(Preset_Shy, 420);
}

void FaceExpression::GoTo_Drowsy()
{
	ClearVariations();
	SetPupilSizes(0.90f);

	_face.RightEye.TransitionTo(Preset_Drowsy, 600);
	_face.LeftEye.TransitionTo(Preset_Drowsy_Alt, 600);
}

void FaceExpression::GoTo_Wink()
{
	ClearVariations();
	SetPupilSizes(1.15f);

	_face.RightEye.TransitionTo(Preset_Wink_Closed, 220);
	_face.LeftEye.TransitionTo(Preset_Wink_Open, 220);
}

void FaceExpression::GoTo_Attentive()
{
	ClearVariations();
	SetPupilSizes(0.92f);

	_face.RightEye.TransitionTo(Preset_Attentive, 280);
	_face.LeftEye.TransitionTo(Preset_Attentive, 280);
}

// Extended 22 expressions
void FaceExpression::GoTo_Love()
{
	ClearVariations();
	SetPupilSizes(1.28f);
	_face.RightEye.TransitionTo(Preset_Love, 340);
	_face.LeftEye.TransitionTo(Preset_Love, 340);
}

void FaceExpression::GoTo_Adoring()
{
	ClearVariations();
	SetPupilSizes(1.35f);
	_face.RightEye.TransitionTo(Preset_Adoring, 340);
	_face.LeftEye.TransitionTo(Preset_Adoring, 340);
}

void FaceExpression::GoTo_Bored()
{
	ClearVariations();
	SetPupilSizes(0.82f);
	_face.RightEye.TransitionTo(Preset_Bored, 340);
	_face.LeftEye.TransitionTo(Preset_Bored, 340);
}

void FaceExpression::GoTo_Mischievous()
{
	ClearVariations();
	SetPupilSizes(1.08f);
	_face.RightEye.TransitionTo(Preset_Mischievous, 340);
	_face.LeftEye.TransitionTo(Preset_Mischievous_Alt, 340);
}

void FaceExpression::GoTo_Dizzy()
{
	ClearVariations();
	SetPupilSizes(0.72f);
	_face.RightEye.TransitionTo(Preset_Dizzy, 340);
	_face.LeftEye.TransitionTo(Preset_Dizzy_Alt, 340);
}

void FaceExpression::GoTo_Shocked()
{
	ClearVariations();
	SetPupilSizes(0.58f);
	_face.RightEye.TransitionTo(Preset_Shocked, 340);
	_face.LeftEye.TransitionTo(Preset_Shocked, 340);
}

void FaceExpression::GoTo_Pleading()
{
	ClearVariations();
	SetPupilSizes(1.38f);
	_face.RightEye.TransitionTo(Preset_Pleading, 340);
	_face.LeftEye.TransitionTo(Preset_Pleading, 340);
}

void FaceExpression::GoTo_Smug()
{
	ClearVariations();
	SetPupilSizes(0.95f);
	_face.RightEye.TransitionTo(Preset_Smug, 340);
	_face.LeftEye.TransitionTo(Preset_Smug_Alt, 340);
}

void FaceExpression::GoTo_Embarrassed()
{
	ClearVariations();
	SetPupilSizes(0.85f);
	_face.RightEye.TransitionTo(Preset_Embarrassed, 340);
	_face.LeftEye.TransitionTo(Preset_Embarrassed, 340);
}

void FaceExpression::GoTo_Daydreaming()
{
	ClearVariations();
	SetPupilSizes(1.22f);
	_face.RightEye.TransitionTo(Preset_Daydreaming, 340);
	_face.LeftEye.TransitionTo(Preset_Daydreaming, 340);
}

void FaceExpression::GoTo_Alert()
{
	ClearVariations();
	SetPupilSizes(0.85f);
	_face.RightEye.TransitionTo(Preset_Alert, 340);
	_face.LeftEye.TransitionTo(Preset_Alert, 340);
}

void FaceExpression::GoTo_Startled()
{
	ClearVariations();
	SetPupilSizes(0.68f);
	_face.RightEye.TransitionTo(Preset_Startled, 340);
	_face.LeftEye.TransitionTo(Preset_Startled_Alt, 340);
}

void FaceExpression::GoTo_Grumpy()
{
	ClearVariations();
	SetPupilSizes(0.80f);
	_face.RightEye.TransitionTo(Preset_Grumpy, 340);
	_face.LeftEye.TransitionTo(Preset_Grumpy, 340);
}

void FaceExpression::GoTo_Crying()
{
	ClearVariations();
	SetPupilSizes(1.12f);
	_face.RightEye.TransitionTo(Preset_Crying, 340);
	_face.LeftEye.TransitionTo(Preset_Crying, 340);
}

void FaceExpression::GoTo_Nervous()
{
	ClearVariations();
	SetPupilSizes(0.70f);
	_face.RightEye.TransitionTo(Preset_Nervous, 340);
	_face.LeftEye.TransitionTo(Preset_Nervous_Alt, 340);
}

void FaceExpression::GoTo_Proud()
{
	ClearVariations();
	SetPupilSizes(1.12f);
	_face.RightEye.TransitionTo(Preset_Proud, 340);
	_face.LeftEye.TransitionTo(Preset_Proud, 340);
}

void FaceExpression::GoTo_Silly()
{
	ClearVariations();
	SetPupilSizes(1.20f);
	_face.RightEye.TransitionTo(Preset_Silly, 340);
	_face.LeftEye.TransitionTo(Preset_Silly_Alt, 340);
}

void FaceExpression::GoTo_Cozy()
{
	ClearVariations();
	SetPupilSizes(1.05f);
	_face.RightEye.TransitionTo(Preset_Cozy, 340);
	_face.LeftEye.TransitionTo(Preset_Cozy, 340);
}

void FaceExpression::GoTo_Eager()
{
	ClearVariations();
	SetPupilSizes(1.26f);
	_face.RightEye.TransitionTo(Preset_Eager, 340);
	_face.LeftEye.TransitionTo(Preset_Eager, 340);
}

void FaceExpression::GoTo_Jealous()
{
	ClearVariations();
	SetPupilSizes(0.82f);
	_face.RightEye.TransitionTo(Preset_Jealous, 340);
	_face.LeftEye.TransitionTo(Preset_Jealous_Alt, 340);
}

void FaceExpression::GoTo_Relieved()
{
	ClearVariations();
	SetPupilSizes(1.05f);
	_face.RightEye.TransitionTo(Preset_Relieved, 340);
	_face.LeftEye.TransitionTo(Preset_Relieved, 340);
}

void FaceExpression::GoTo_Zen()
{
	ClearVariations();
	SetPupilSizes(1.00f);
	_face.RightEye.TransitionTo(Preset_Zen, 340);
	_face.LeftEye.TransitionTo(Preset_Zen, 340);
}


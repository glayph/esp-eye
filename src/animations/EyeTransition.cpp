/***************************************************
Copyright (c) 2020 Luis Llamas
(www.luisllamas.es)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or (at your option) any later version. 

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License along with this program.  If not, see <http://www.gnu.org/licenses 
****************************************************/

#include "EyeTransition.h"

EyeTransition::EyeTransition() : Animation(420) {}

void EyeTransition::Begin() {
	if (Origin != nullptr) {
		Start = *Origin;
		_hasStart = true;
	}
	Animation.Restart();
}

void EyeTransition::SetDuration(unsigned long ms) {
	Animation.SetInterval(ms);
}

void EyeTransition::Update() {
	float raw = Animation.GetValue();
	float t = EaseInOutCubic(raw);
	Apply(t);
}

void EyeTransition::Apply(float t) {
	if (Origin == nullptr) return;
	if (!_hasStart) {
		Start = *Origin;
		_hasStart = true;
	}

	Origin->OffsetX = LerpFloat(Start.OffsetX, Destin.OffsetX, t);
	Origin->OffsetY = LerpFloat(Start.OffsetY, Destin.OffsetY, t);
	Origin->Height = LerpFloat(Start.Height, Destin.Height, t);
	Origin->Width = LerpFloat(Start.Width, Destin.Width, t);
	Origin->Slope_Top = LerpFloat(Start.Slope_Top, Destin.Slope_Top, t);
	Origin->Slope_Bottom = LerpFloat(Start.Slope_Bottom, Destin.Slope_Bottom, t);
	Origin->Radius_Top = LerpFloat(Start.Radius_Top, Destin.Radius_Top, t);
	Origin->Radius_Bottom = LerpFloat(Start.Radius_Bottom, Destin.Radius_Bottom, t);
	Origin->Inverse_Radius_Top = (int16_t)LerpFloat(Start.Inverse_Radius_Top, Destin.Inverse_Radius_Top, t);
	Origin->Inverse_Radius_Bottom = (int16_t)LerpFloat(Start.Inverse_Radius_Bottom, Destin.Inverse_Radius_Bottom, t);
	Origin->Inverse_Offset_Top = (int16_t)LerpFloat(Start.Inverse_Offset_Top, Destin.Inverse_Offset_Top, t);
	Origin->Inverse_Offset_Bottom = (int16_t)LerpFloat(Start.Inverse_Offset_Bottom, Destin.Inverse_Offset_Bottom, t);
}

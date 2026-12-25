"""Personaje guía minimalista lineless con rim-light (inspirado en QuantumFracture y En Pocas Palabras)."""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    Arc,
    Circle,
    Dot,
    Line,
    RoundedRectangle,
    VGroup,
)


class GuideCharacter(VGroup):
    """Personaje guía minimalista sin contorno negro, con brillo en el borde (rim-light) y poses."""

    def __init__(
        self,
        colors: dict[str, str],
        pose: str = "neutral",
        body_color: str | None = None,
        rim_color: str | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        fill_main = body_color or "#ede8fa"
        shadow_fill = "#cfc4e8"
        rim = rim_color or colors.get("primary", "#f4c95d")
        eye_col = colors.get("bg_edge", "#0c0618")
        accent = colors.get("secondary", "#b794f4")

        # Halo ambiental sutil detrás del personaje
        aura = Circle(radius=1.18, stroke_width=0, fill_color=accent, fill_opacity=0.10).shift(UP * 0.25)

        # Torso redondeado lineless + sombra lateral suave
        torso = RoundedRectangle(
            corner_radius=0.45,
            width=0.96,
            height=1.22,
            stroke_width=0,
            fill_color=fill_main,
            fill_opacity=1.0,
        ).shift(DOWN * 0.25)

        torso_shade = RoundedRectangle(
            corner_radius=0.42,
            width=0.42,
            height=1.16,
            stroke_width=0,
            fill_color=shadow_fill,
            fill_opacity=0.42,
        ).align_to(torso, LEFT).shift(RIGHT * 0.02 + DOWN * 0.01)

        # Cabeza perfectamente redondeada + rim-light dorado/lavanda en el borde superior derecho
        head = Circle(
            radius=0.48,
            stroke_width=0,
            fill_color=fill_main,
            fill_opacity=1.0,
        ).next_to(torso, UP, buff=0.06)

        head_rim = Arc(
            radius=0.49,
            start_angle=-0.25,
            angle=math.pi * 0.68,
            color=rim,
            stroke_width=4.2,
        ).move_arc_center_to(head.get_center())

        # Ojos expresivos (mirando ligeramente hacia la derecha, hacia la explicación)
        eye_shift = RIGHT * 0.10 if pose in ("pointing", "thinking") else RIGHT * 0.04
        eye_l = Dot(head.get_center() + LEFT * 0.14 + UP * 0.03 + eye_shift, radius=0.055, color=eye_col)
        eye_r = Dot(head.get_center() + RIGHT * 0.14 + UP * 0.03 + eye_shift, radius=0.055, color=eye_col)
        smile = Arc(
            radius=0.14,
            start_angle=-math.pi * 0.82,
            angle=math.pi * 0.64,
            color=eye_col,
            stroke_width=2.8,
        ).move_arc_center_to(head.get_center() + DOWN * 0.04 + eye_shift)

        # Brazos estilizados redondeados según la pose
        arms = VGroup()
        shoulder_l = torso.get_top() + LEFT * 0.44 + DOWN * 0.24
        shoulder_r = torso.get_top() + RIGHT * 0.44 + DOWN * 0.24

        if pose == "pointing":
            arm_l = Line(shoulder_l, shoulder_l + LEFT * 0.22 + DOWN * 0.55, color=fill_main, stroke_width=13)
            arm_r = Line(shoulder_r, shoulder_r + RIGHT * 0.85 + UP * 0.32, color=fill_main, stroke_width=13)
            hand_glow = Dot(shoulder_r + RIGHT * 0.88 + UP * 0.34, radius=0.09, color=rim)
            arms.add(arm_l, arm_r, hand_glow)
        elif pose == "thinking":
            arm_l = Line(shoulder_l, shoulder_l + LEFT * 0.22 + DOWN * 0.55, color=fill_main, stroke_width=13)
            arm_r = Line(shoulder_r, head.get_bottom() + RIGHT * 0.25 + UP * 0.05, color=fill_main, stroke_width=13)
            # Burbujas de idea luminosas arriba
            b1 = Dot(head.get_top() + RIGHT * 0.38 + UP * 0.18, radius=0.06, color=rim)
            b2 = Dot(head.get_top() + RIGHT * 0.58 + UP * 0.40, radius=0.095, color=rim)
            b3 = Circle(radius=0.16, color=rim, stroke_width=2.2, fill_color=colors.get("card_bg", "#1a0f2e"), fill_opacity=0.85).move_to(
                head.get_top() + RIGHT * 0.84 + UP * 0.72
            )
            arms.add(arm_l, arm_r, b1, b2, b3)
        elif pose == "amazed":
            arm_l = Line(shoulder_l, shoulder_l + LEFT * 0.58 + UP * 0.58, color=fill_main, stroke_width=13)
            arm_r = Line(shoulder_r, shoulder_r + RIGHT * 0.58 + UP * 0.58, color=fill_main, stroke_width=13)
            arms.add(arm_l, arm_r)
        else:
            arm_l = Line(shoulder_l, shoulder_l + LEFT * 0.22 + DOWN * 0.58, color=fill_main, stroke_width=13)
            arm_r = Line(shoulder_r, shoulder_r + RIGHT * 0.22 + DOWN * 0.58, color=fill_main, stroke_width=13)
            arms.add(arm_l, arm_r)

        # Sombra suave en el suelo
        ground_shadow = Circle(radius=0.58, stroke_width=0, fill_color="#000000", fill_opacity=0.32)
        ground_shadow.stretch_to_fit_height(0.18).next_to(torso, DOWN, buff=0.04)

        self.add(aura, ground_shadow, arms, torso, torso_shade, head, head_rim, eye_l, eye_r, smile)

"""Escenografía en capas con paralaje (estilo En Pocas Palabras) y esferas con grilla (QuantumFracture)."""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from manim import Circle, Ellipse, Polygon, VMobject, VGroup, config


def _build_hill_layer(
    y_base: float,
    amplitude: float,
    freq: float,
    phase: float,
    fill_color: str,
    rim_color: str,
    rim_opacity: float = 0.55,
    span_w: float = 18.0,
) -> VGroup:
    xs = np.linspace(-span_w / 2.0, span_w / 2.0, 64)
    top_pts = [
        np.array(
            [
                x,
                y_base
                + amplitude * math.sin(x * freq + phase)
                + amplitude * 0.42 * math.cos(x * freq * 1.9 - phase),
                0.0,
            ]
        )
        for x in xs
    ]
    bottom_y = -config.frame_height / 2.0 - 1.5
    poly_pts = [*top_pts, np.array([span_w / 2.0, bottom_y, 0.0]), np.array([-span_w / 2.0, bottom_y, 0.0])]
    hill = Polygon(*poly_pts, stroke_width=0, fill_color=fill_color, fill_opacity=1.0)

    rim = VMobject(color=rim_color, stroke_width=2.6, stroke_opacity=rim_opacity)
    rim.set_points_smoothly(top_pts)
    return VGroup(hill, rim)


class LayeredHorizon(VGroup):
    """Horizonte en 3 capas lineless con brillos en el borde y paralaje independiente."""

    def __init__(self, colors: dict[str, str], **kwargs: Any) -> None:
        super().__init__(**kwargs)
        primary = colors.get("primary", "#f4c95d")
        secondary = colors.get("secondary", "#b794f4")

        self.layer_back = _build_hill_layer(
            y_base=-1.25,
            amplitude=0.48,
            freq=0.45,
            phase=0.5,
            fill_color="#2a164a",
            rim_color=secondary,
            rim_opacity=0.42,
        )
        self.layer_mid = _build_hill_layer(
            y_base=-2.05,
            amplitude=0.38,
            freq=0.62,
            phase=2.1,
            fill_color="#1d0e36",
            rim_color=primary,
            rim_opacity=0.48,
        )
        self.layer_front = _build_hill_layer(
            y_base=-2.85,
            amplitude=0.22,
            freq=0.85,
            phase=3.7,
            fill_color="#110722",
            rim_color=secondary,
            rim_opacity=0.35,
        )
        self.add(self.layer_back, self.layer_mid, self.layer_front)

    def parallax_animations(self, dx: float = 0.85) -> list[Any]:
        """Devuelve animaciones simultáneas de paralaje (el frente se mueve más rápido que el fondo)."""
        return [
            self.layer_back.animate.shift(np.array([dx * 0.25, 0, 0])),
            self.layer_mid.animate.shift(np.array([dx * 0.55, 0, 0])),
            self.layer_front.animate.shift(np.array([dx * 1.0, 0, 0])),
        ]


class EnergySphere(VGroup):
    """Esfera brillante con grilla meridiano/paralelo (inspirada en QuantumFracture 11:40)."""

    def __init__(
        self,
        colors: dict[str, str],
        radius: float = 1.6,
        color: str | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        col = color or colors.get("highlight", "#5eead4")
        secondary = colors.get("secondary", "#b794f4")

        # Halo radial suave
        glow = VGroup(
            Circle(radius=radius * 1.28, stroke_width=0, fill_color=col, fill_opacity=0.07),
            Circle(radius=radius * 1.12, stroke_width=0, fill_color=col, fill_opacity=0.12),
            Circle(radius=radius, stroke_width=2.6, color=col, fill_color=col, fill_opacity=0.14),
        )

        # Meridianos y paralelos elípticos
        grid = VGroup()
        for frac in (0.28, 0.58, 0.84):
            meridian = Ellipse(width=2 * radius * frac, height=2 * radius, color=col, stroke_width=1.4, stroke_opacity=0.55)
            parallel = Ellipse(width=2 * radius, height=2 * radius * frac, color=secondary, stroke_width=1.3, stroke_opacity=0.45)
            grid.add(meridian, parallel)

        equator = Ellipse(width=2 * radius, height=0.22 * radius, color="#ffffff", stroke_width=1.6, stroke_opacity=0.65)
        self.add(glow, grid, equator)

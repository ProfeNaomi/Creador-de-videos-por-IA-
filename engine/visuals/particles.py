"""Componentes de partículas, átomos y campos de puntos 2.5D estilo QuantumFracture y Kurzgesagt."""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from manim import ORIGIN, Circle, Dot, Ellipse, VGroup


def make_glow_dot(
    point: Any = ORIGIN,
    radius: float = 0.11,
    color: str = "#f4c95d",
    layers: int = 4,
    core_color: str = "#ffffff",
) -> VGroup:
    """Crea un punto luminoso con efecto glow suave por capas concéntricas."""
    group = VGroup()
    for i in range(layers, 0, -1):
        scale = 1.0 + i * 0.85
        opacity = 0.22 / (i * 0.85)
        halo = Circle(
            radius=radius * scale,
            stroke_width=0,
            fill_color=color,
            fill_opacity=opacity,
        )
        group.add(halo)
    body = Dot(radius=radius, color=color)
    core = Dot(radius=radius * 0.45, color=core_color, fill_opacity=0.85)
    group.add(body, core)
    group.move_to(point)
    return group


class AtomModel(VGroup):
    """Átomo estilizado con núcleo brillante, 3 órbitas inclinadas y electrones animables."""

    def __init__(
        self,
        colors: dict[str, str],
        radius: float = 1.55,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.radius = radius
        self.colors = colors

        primary = colors.get("primary", "#f4c95d")
        secondary = colors.get("secondary", "#b794f4")
        highlight = colors.get("highlight", "#5eead4")
        alert = colors.get("alert", "#fb7185")

        # Órbitas elípticas con inclinación 3D estilizada
        self.orbit_angles = [0.0, math.pi / 3.0, -math.pi / 3.0]
        self.a = radius
        self.b = radius * 0.36
        self.orbits = VGroup()
        for ang in self.orbit_angles:
            orb = Ellipse(
                width=2 * self.a,
                height=2 * self.b,
                color=secondary,
                stroke_width=2.0,
                stroke_opacity=0.65,
            ).rotate(ang)
            self.orbits.add(orb)

        # Núcleo con brillo cálido + protones/neutrones redondeados
        self.nucleus_glow = VGroup(
            Circle(radius=radius * 0.38, stroke_width=0, fill_color=primary, fill_opacity=0.14),
            Circle(radius=radius * 0.26, stroke_width=0, fill_color=primary, fill_opacity=0.25),
        )
        offsets = [
            (-0.11, 0.08, primary),
            (0.11, 0.07, alert),
            (0.0, -0.10, primary),
            (-0.08, -0.07, secondary),
            (0.09, -0.06, highlight),
            (0.0, 0.02, "#ffffff"),
        ]
        self.nucleus_dots = VGroup(
            *[
                Dot(
                    point=np.array([dx * (radius / 1.5), dy * (radius / 1.5), 0.0]),
                    radius=0.11 * (radius / 1.5),
                    color=col,
                )
                for dx, dy, col in offsets
            ]
        )

        # Electrones brillantes (uno por órbita)
        electron_colors = [highlight, primary, secondary]
        self.electrons = VGroup(
            *[
                make_glow_dot(radius=0.085 * (radius / 1.5), color=col, layers=3)
                for col in electron_colors
            ]
        )

        self.add(self.orbits, self.nucleus_glow, self.nucleus_dots, self.electrons)
        self.set_phase(0.0)

    def set_phase(self, phase: float) -> "AtomModel":
        """Posiciona los electrones a lo largo de sus órbitas inclinadas según `phase` (radianes)."""
        center = self.orbits.get_center()
        for idx, (electron, ang) in enumerate(zip(self.electrons, self.orbit_angles)):
            t = phase * (1.0 + 0.15 * idx) + idx * (2.0 * math.pi / 3.0)
            lx = self.a * math.cos(t)
            ly = self.b * math.sin(t)
            rx = lx * math.cos(ang) - ly * math.sin(ang)
            ry = lx * math.sin(ang) + ly * math.cos(ang)
            electron.move_to(center + np.array([rx, ry, 0.0]))
        return self


class QuantumFieldGrid(VGroup):
    """Malla 2.5D de puntos luminosos que se deforma en ondas suaves (estilo QuantumFracture)."""

    def __init__(
        self,
        colors: dict[str, str],
        cols: int = 15,
        rows: int = 9,
        width: float = 9.2,
        depth: float = 4.6,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.cols = cols
        self.rows = rows
        self.field_width = width
        self.field_depth = depth
        self.base_color = colors.get("highlight", "#5eead4")
        self.peak_color = colors.get("primary", "#f4c95d")
        self.low_color = colors.get("secondary", "#b794f4")

        self.grid_coords: list[tuple[float, float]] = []
        self.dots = VGroup()
        for r in range(rows):
            v = (r / max(1, rows - 1)) - 0.5
            for c in range(cols):
                u = (c / max(1, cols - 1)) - 0.5
                self.grid_coords.append((u, v))
                depth_factor = 0.72 + 0.42 * (v + 0.5)
                dot = Dot(radius=0.065 * depth_factor, color=self.base_color, fill_opacity=0.45 + 0.5 * (v + 0.5))
                self.dots.add(dot)
        self.add(self.dots)
        self.update_wave(phase=0.0, amplitude=0.0, bump=0.0)

    def update_wave(self, phase: float = 0.0, amplitude: float = 0.55, bump: float = 0.75, origin: Any = ORIGIN) -> "QuantumFieldGrid":
        """Deforma todos los puntos con una onda viajera + elevación gaussiana central."""
        ox, oy = origin[0], origin[1]
        for dot, (u, v) in zip(self.dots, self.grid_coords):
            # Proyección 2.5D con ligera perspectiva
            persp = 0.82 + 0.36 * (v + 0.5)
            px = ox + u * self.field_width * persp
            base_y = oy - v * self.field_depth * 0.55

            r2 = (u * 3.2) ** 2 + (v * 3.2) ** 2
            wave = amplitude * math.sin(u * 7.5 - phase) * math.cos(v * 4.0 + phase * 0.6)
            gauss = bump * math.exp(-r2 * 0.75) * (0.7 + 0.3 * math.sin(phase * 1.4))
            z = wave + gauss

            dot.move_to(np.array([px, base_y + z, 0.0]))
            # Color sutil según altura de la deformación
            if z > 0.42:
                dot.set_color(self.peak_color)
            elif z < -0.25:
                dot.set_color(self.low_color)
            else:
                dot.set_color(self.base_color)
        return self


class CosmicOrbitParticles(VGroup):
    """Anillo suave de partículas flat-vector estilo En Pocas Palabras."""

    def __init__(
        self,
        colors: dict[str, str],
        count: int = 24,
        min_r: float = 1.6,
        max_r: float = 2.9,
        seed: int = 12,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        rng = np.random.default_rng(seed)
        palette = [
            colors.get("primary", "#f4c95d"),
            colors.get("secondary", "#b794f4"),
            colors.get("highlight", "#5eead4"),
            colors.get("alert", "#fb7185"),
        ]
        self.meta: list[tuple[float, float, float]] = []
        for i in range(count):
            r = float(rng.uniform(min_r, max_r))
            ang = float(rng.uniform(0, 2 * math.pi))
            speed = float(rng.uniform(0.35, 1.05)) * (1 if i % 2 == 0 else -1)
            dot = Dot(
                point=np.array([r * math.cos(ang), r * math.sin(ang) * 0.72, 0.0]),
                radius=float(rng.uniform(0.035, 0.085)),
                color=palette[i % len(palette)],
                fill_opacity=float(rng.uniform(0.55, 0.95)),
            )
            self.meta.append((r, ang, speed))
            self.add(dot)

    def set_phase(self, phase: float, center: Any = ORIGIN) -> "CosmicOrbitParticles":
        cx, cy = center[0], center[1]
        for dot, (r, base_ang, speed) in zip(self, self.meta):
            a = base_ang + phase * speed
            dot.move_to(np.array([cx + r * math.cos(a), cy + r * math.sin(a) * 0.72, 0.0]))
        return self

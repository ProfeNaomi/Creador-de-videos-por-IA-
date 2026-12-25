"""Escena Demo (~30s): Biblioteca Visual Híbrida (QuantumFracture + En Pocas Palabras + Manim)."""
from __future__ import annotations

import json
from pathlib import Path

from manim import (
    DOWN,
    LEFT,
    ORIGIN,
    RIGHT,
    UP,
    Create,
    FadeIn,
    FadeOut,
    GrowFromCenter,
    MathTex,
    ReplacementTransform,
    Text,
    Transform,
    ValueTracker,
    VGroup,
    Write,
    linear,
)

from engine.base_scene import EstudioMovingScene
from engine.visuals import (
    AtomModel,
    CosmicOrbitParticles,
    EnergySphere,
    GuideCharacter,
    LayeredHorizon,
    QuantumFieldGrid,
)
from engine.voice import find_cue_time

PROJECT_DIR = Path(__file__).resolve().parent.parent
TIMINGS_PATH = PROJECT_DIR / "audio" / "s01_demo_hibrida.timings.json"


class DemoBibliotecaVisualScene(EstudioMovingScene):
    def construct(self) -> None:
        t_horizonte = find_cue_time(TIMINGS_PATH, "horizonte", default=5.0)
        t_atomo = find_cue_time(TIMINGS_PATH, "átomo", default=11.0)
        t_campo = find_cue_time(TIMINGS_PATH, "campo", default=17.5)
        t_esferas = find_cue_time(TIMINGS_PATH, "esferas", default=24.0)

        self.set_breadcrumb("DEMO · BIBLIOTECA VISUAL", animate=False)

        # 1. Horizonte en capas estilo En Pocas Palabras + Personaje Guía + Partículas
        horizon = LayeredHorizon(self.c)
        horizon.set_z_index(-20)
        char_think = GuideCharacter(self.c, pose="thinking").scale(0.95).move_to(LEFT * 3.1 + DOWN * 0.55)
        particles = CosmicOrbitParticles(self.c, count=22, min_r=1.5, max_r=2.8)
        particles.set_phase(0.0, center=char_think.get_center())

        title_top = Text(
            "Matemática narrada como una historia",
            font=self.title_font,
            font_size=34,
            color=self.c["primary"],
            weight="BOLD",
        ).to_edge(UP, buff=0.95)

        p_phase = ValueTracker(0.0)
        particles.add_updater(lambda m: m.set_phase(p_phase.get_value(), center=char_think.get_center()))

        self.play_synced(
            FadeIn(horizon, shift=UP * 0.6),
            FadeIn(char_think, shift=UP * 0.35),
            FadeIn(particles),
            Write(title_top),
            run_time=1.35,
        )

        # Paralaje suave del horizonte mientras orbitan las partículas
        self.play_synced(
            *horizon.parallax_animations(dx=-0.75),
            p_phase.animate.set_value(2.4),
            run_time=max(2.2, t_atomo - self._elapsed - 1.2),
            rate_func=linear,
        )

        # 2. El personaje señala -> entra Átomo estilizado + Zoom cinematográfico
        char_point = GuideCharacter(self.c, pose="pointing").scale(0.95).move_to(char_think.get_center())
        atom = AtomModel(self.c, radius=1.75).move_to(RIGHT * 2.15 + UP * 0.1)
        atom_phase = ValueTracker(0.0)
        atom.add_updater(lambda m: m.set_phase(atom_phase.get_value()))

        atom_pill = self.make_pill("ÓRBITAS · GEOMETRÍA EN MOVIMIENTO", accent_key="highlight").to_edge(UP, buff=0.92)

        self.play_synced(
            Transform(char_think, char_point),
            ReplacementTransform(title_top, atom_pill),
            GrowFromCenter(atom),
            p_phase.animate.set_value(3.4),
            run_time=1.15,
        )

        # Zoom suave de cámara hacia el átomo mientras los electrones giran
        self.play_synced(
            self.camera.frame.animate.move_to(atom.get_center() + LEFT * 0.35).set(width=8.8),
            atom_phase.animate.set_value(5.2),
            run_time=2.2,
        )
        self.play_synced(
            atom_phase.animate.set_value(9.8),
            run_time=max(1.2, t_campo - self._elapsed - 0.9),
            rate_func=linear,
        )

        # 3. Transición al Campo de Puntos 2.5D estilo QuantumFracture
        particles.clear_updaters()
        atom.clear_updaters()
        self.play_synced(
            self.camera.frame.animate.restore(),
            FadeOut(char_think),
            FadeOut(particles),
            FadeOut(horizon),
            FadeOut(atom),
            FadeOut(atom_pill),
            run_time=0.85,
        )

        field = QuantumFieldGrid(self.c, cols=15, rows=9, width=10.2, depth=4.6)
        field_phase = ValueTracker(0.0)
        field_amp = ValueTracker(0.0)
        field.add_updater(
            lambda m: m.update_wave(
                phase=field_phase.get_value(),
                amplitude=field_amp.get_value(),
                bump=field_amp.get_value() * 1.45,
                origin=DOWN * 0.25,
            )
        )

        qf_pill = self.make_pill("CAMPOS Y SUPERFICIES 3D · ESTILO QUANTUMFRACTURE", accent_key="primary").to_edge(UP, buff=0.92)
        self.play_synced(FadeIn(field), FadeIn(qf_pill, shift=DOWN * 0.2), run_time=0.7)
        self.play_synced(
            field_amp.animate.set_value(0.58),
            field_phase.animate.set_value(3.2),
            run_time=1.8,
        )
        self.play_synced(
            field_phase.animate.set_value(7.6),
            run_time=max(1.4, t_esferas - self._elapsed - 0.8),
            rate_func=linear,
        )

        # 4. Esfera brillante con grilla + tipografía gigante + fórmula LaTeX
        field.clear_updaters()
        sphere = EnergySphere(self.c, radius=1.65).move_to(LEFT * 2.55 + DOWN * 0.05)
        big_bg_num = Text("∞", font=self.title_font, font_size=210, color=self.c["secondary"], weight="BOLD")
        big_bg_num.set_opacity(0.14).move_to(sphere.get_center() + RIGHT * 0.4)

        eq_title = Text("Tus ideas, tu voz, tu sello", font=self.title_font, font_size=34, color=self.c["primary"], weight="BOLD")
        eq_math = MathTex(
            r"\psi(x, t) = A \cos(kx - \omega t)",
            font_size=44,
            color=self.c["text"],
        )
        eq_sub = self.make_pill("BIBLIOTECA VISUAL LISTA PARA TUS CLASES", accent_key="highlight")
        right_panel = VGroup(eq_title, eq_math, eq_sub).arrange(DOWN, buff=0.45).move_to(RIGHT * 2.35 + UP * 0.05)

        self.play_synced(
            FadeOut(field),
            FadeOut(qf_pill),
            FadeIn(big_bg_num),
            GrowFromCenter(sphere),
            run_time=1.0,
        )
        self.play_synced(
            Write(eq_title),
            Write(eq_math),
            FadeIn(eq_sub, shift=UP * 0.2),
            sphere.animate.rotate(0.28),
            run_time=1.5,
        )

        total_dur = 31.0
        if TIMINGS_PATH.exists():
            total_dur = float(json.loads(TIMINGS_PATH.read_text(encoding="utf-8")).get("duration", 31.0))
        self.wait_until(total_dur + 0.5)
        self.clear_stage(run_time=0.6)

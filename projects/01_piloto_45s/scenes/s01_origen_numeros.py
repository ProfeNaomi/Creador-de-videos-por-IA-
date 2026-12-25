"""Escena piloto (~45s): El primer latido de los números.

Hereda automáticamente colores, fondo morado degradado, tipografía y marca de agua
desde `config/theme.json` y se sincroniza con `audio/s01_origen_numeros.timings.json`.
"""
from __future__ import annotations

from pathlib import Path

from manim import (
    DOWN,
    LEFT,
    ORIGIN,
    RIGHT,
    UP,
    ArcBetweenPoints,
    Circle,
    Create,
    Dot,
    FadeIn,
    FadeOut,
    GrowFromCenter,
    LaggedStart,
    MathTex,
    NumberLine,
    ReplacementTransform,
    Text,
    VGroup,
    Write,
)

from engine.base_scene import EstudioScene
from engine.voice import find_cue_time

PROJECT_DIR = Path(__file__).resolve().parent.parent
TIMINGS_PATH = PROJECT_DIR / "audio" / "s01_origen_numeros.timings.json"


class OrigenNumerosScene(EstudioScene):
    def construct(self) -> None:
        # Tiempos exactos leídos de la narración generada (con defaults seguros)
        t_piedras = find_cue_time(TIMINGS_PATH, "piedras", default=9.5)
        t_uno = find_cue_time(TIMINGS_PATH, "uno", default=12.4)
        t_naturales = find_cue_time(TIMINGS_PATH, "fila", default=16.8)
        t_cero = find_cue_time(TIMINGS_PATH, "cero", default=25.5)
        t_espejo = find_cue_time(TIMINGS_PATH, "espejo", default=31.0)
        t_enteros = find_cue_time(TIMINGS_PATH, "enteros", default=38.0)

        # 1. Portada de capítulo limpia (0s -> ~t_piedras)
        card = self.show_chapter_card(
            chapter_tag="Capítulo 1 · Desde cero",
            title="El primer latido de los números",
            subtitle="Cuando contar se convirtió en una historia",
            hold=max(0.6, t_piedras - 4.2),
        )
        self.set_breadcrumb("1 · EL ORIGEN DE LOS NÚMEROS", animate=True)
        self.play_synced(FadeOut(card, shift=UP * 0.35), run_time=0.65)

        # 2. Cinco piedras luminosas + conteo 1..5
        self.wait_until(max(self._elapsed, t_piedras - 0.3))
        subtitle_stage = Text(
            "Antes de los símbolos, las marcas",
            font=self.body_font,
            font_size=26,
            color=self.c["muted"],
        ).to_edge(UP, buff=1.15)
        self.play_synced(FadeIn(subtitle_stage, shift=DOWN * 0.15), run_time=0.5)

        stones = VGroup()
        stone_nums = VGroup()
        for i in range(1, 6):
            x = (i - 3) * 1.85
            glow = Circle(radius=0.38, color=self.c["primary"], stroke_width=0, fill_color=self.c["primary"], fill_opacity=0.16)
            core = Dot(radius=0.19, color=self.c["primary"])
            stone = VGroup(glow, core).move_to([x, 0.15, 0])
            num = MathTex(str(i), color=self.c["text"], font_size=42).next_to(stone, DOWN, buff=0.38)
            stones.add(stone)
            stone_nums.add(num)

        self.wait_until(max(self._elapsed, t_uno - 0.25))
        for stone, num in zip(stones, stone_nums):
            self.play_synced(GrowFromCenter(stone), FadeIn(num, shift=UP * 0.12), run_time=0.45)

        # 3. Transformación a recta de Números Naturales
        self.wait_until(max(self._elapsed, t_naturales - 0.3))
        nat_pill = self.make_pill("NÚMEROS NATURALES  ·  1, 2, 3, 4, 5 ...", accent_key="secondary")
        nat_pill.to_edge(UP, buff=1.08)

        nat_line = NumberLine(
            x_range=[1, 6, 1],
            length=8.4,
            include_numbers=True,
            include_tip=True,
            tip_width=0.22,
            tip_height=0.22,
            color=self.c["secondary"],
            decimal_number_config={"num_decimal_places": 0, "color": self.c["text"]},
            font_size=34,
        ).shift(DOWN * 0.25)

        nat_dots = VGroup(*[Dot(nat_line.n2p(i), radius=0.11, color=self.c["primary"]) for i in range(1, 6)])

        self.play_synced(
            ReplacementTransform(subtitle_stage, nat_pill),
            ReplacementTransform(stones, nat_dots),
            FadeOut(stone_nums),
            Create(nat_line),
            run_time=1.35,
        )

        # 4. Aparición del CERO como faro en el centro
        self.wait_until(max(self._elapsed, t_cero - 0.4))
        full_line_pos = NumberLine(
            x_range=[0, 5, 1],
            length=8.8,
            include_numbers=True,
            include_tip=True,
            tip_width=0.22,
            tip_height=0.22,
            color=self.c["secondary"],
            decimal_number_config={"num_decimal_places": 0, "color": self.c["text"]},
            font_size=34,
        ).shift(DOWN * 0.25)

        zero_pt = full_line_pos.n2p(0)
        zero_halo = Circle(radius=0.42, color=self.c["primary"], stroke_width=2.4, fill_color=self.c["primary"], fill_opacity=0.2)
        zero_halo.move_to(zero_pt)
        zero_dot = Dot(zero_pt, radius=0.14, color=self.c["primary"])
        zero_tag = Text("El origen · la ausencia", font=self.body_font, font_size=22, color=self.c["primary"])
        zero_tag.next_to(zero_halo, UP, buff=0.35)

        new_pos_dots = VGroup(*[Dot(full_line_pos.n2p(i), radius=0.1, color=self.c["highlight"]) for i in range(1, 6)])
        self.play_synced(
            ReplacementTransform(nat_line, full_line_pos),
            ReplacementTransform(nat_dots, new_pos_dots),
            run_time=1.1,
        )
        self.play_synced(
            GrowFromCenter(zero_halo),
            GrowFromCenter(zero_dot),
            FadeIn(zero_tag, shift=UP * 0.15),
            run_time=0.95,
        )

        # 5. El mundo espejo: Números Enteros (negativos + arcos simétricos)
        self.wait_until(max(self._elapsed, t_espejo - 0.4))
        int_line = NumberLine(
            x_range=[-5.6, 5.6, 1],
            length=11.6,
            numbers_to_include=list(range(-5, 6)),
            include_tip=True,
            tip_width=0.22,
            tip_height=0.22,
            color=self.c["secondary"],
            decimal_number_config={"num_decimal_places": 0, "color": self.c["text"]},
            line_to_number_buff=0.45,
            font_size=30,
        ).shift(DOWN * 0.55)

        # Flecha también hacia la izquierda para sugerir infinito en ambos sentidos
        left_arrow_tip = MathTex(r"\leftarrow", color=self.c["secondary"], font_size=36).next_to(int_line.get_left(), LEFT, buff=0.04)

        center_zero = int_line.n2p(0)
        new_halo = Circle(radius=0.28, color=self.c["primary"], stroke_width=2.4, fill_color=self.c["primary"], fill_opacity=0.22).move_to(center_zero)
        new_zero_dot = Dot(center_zero, radius=0.12, color=self.c["primary"])
        pos_dots_int = VGroup(*[Dot(int_line.n2p(i), radius=0.09, color=self.c["highlight"]) for i in range(1, 6)])
        neg_dots_int = VGroup(*[Dot(int_line.n2p(-i), radius=0.09, color=self.c["alert"]) for i in range(1, 6)])

        self.play_synced(
            FadeOut(zero_tag),
            ReplacementTransform(full_line_pos, int_line),
            ReplacementTransform(new_pos_dots, pos_dots_int),
            ReplacementTransform(zero_halo, new_halo),
            ReplacementTransform(zero_dot, new_zero_dot),
            FadeIn(left_arrow_tip),
            run_time=1.25,
        )
        self.play_synced(
            LaggedStart(*[GrowFromCenter(d) for d in neg_dots_int], lag_ratio=0.14),
            run_time=1.1,
        )

        # Arcos espejo conectando opuestos (+2 <-> -2 y +4 <-> -4)
        arc_2 = ArcBetweenPoints(int_line.n2p(2), int_line.n2p(-2), angle=1.15, color=self.c["primary"], stroke_width=2.2)
        arc_4 = ArcBetweenPoints(int_line.n2p(4), int_line.n2p(-4), angle=0.95, color=self.c["secondary"], stroke_width=2.0)
        mirror_lbl = Text("Mundo espejo", font=self.body_font, font_size=22, color=self.c["primary"]).next_to(arc_4, UP, buff=0.15)
        self.play_synced(Create(arc_2), Create(arc_4), FadeIn(mirror_lbl), run_time=1.4)

        # 6. Cierre: conjunto de los números enteros Z
        self.wait_until(max(self._elapsed, t_enteros - 0.3))
        z_pill = self.make_pill("NÚMEROS ENTEROS", accent_key="primary").to_edge(UP, buff=0.95)
        z_formula = MathTex(
            r"\mathbb{Z} = \{\dots, -3, -2, -1, 0, 1, 2, 3, \dots\}",
            font_size=40,
            color=self.c["text"],
        ).next_to(z_pill, DOWN, buff=0.35)

        self.play_synced(
            ReplacementTransform(nat_pill, z_pill),
            FadeOut(mirror_lbl),
            Write(z_formula),
            run_time=1.35,
        )

        # Espera suave hasta terminar la narración con respiración final
        total_dur = 45.0
        if TIMINGS_PATH.exists():
            import json
            total_dur = float(json.loads(TIMINGS_PATH.read_text(encoding="utf-8")).get("duration", 45.0))
        self.wait_until(total_dur + 0.6)
        self.clear_stage(run_time=0.65)

"""Clase base Manim `EstudioScene` conectada automáticamente a la estética del Estudio."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
from manim import (
    DOWN,
    DR,
    LEFT,
    ORIGIN,
    RIGHT,
    UL,
    UP,
    Circle,
    FadeIn,
    FadeOut,
    Group,
    ImageMobject,
    Line,
    MovingCameraScene,
    RoundedRectangle,
    Scene,
    Text,
    VGroup,
    Write,
    config,
)
from PIL import Image, ImageDraw

from engine.config_manager import load_theme
from engine.paths import CACHE_DIR, ensure_base_dirs


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def generate_background_image(theme: dict[str, Any], width: int = 1920, height: int = 1080) -> Path:
    """Genera (con caché) un fondo degradado radial 1080p suave según el tema activo."""
    ensure_base_dirs()
    colors = theme["colors"]
    style = theme.get("background_style", "radial_stars")
    sig_payload = json.dumps(
        {
            "bg_center": colors["bg_center"],
            "bg_edge": colors["bg_edge"],
            "secondary": colors["secondary"],
            "style": style,
            "w": width,
            "h": height,
        },
        sort_keys=True,
    )
    key = hashlib.md5(sig_payload.encode("utf-8")).hexdigest()[:12]
    out_path = CACHE_DIR / "backgrounds" / f"bg_{key}.png"
    if out_path.exists():
        return out_path

    c_center = np.array(_hex_to_rgb(colors["bg_center"]), dtype=np.float32)
    c_edge = np.array(_hex_to_rgb(colors["bg_edge"]), dtype=np.float32)

    y_idx, x_idx = np.ogrid[:height, :width]
    cx, cy = width * 0.5, height * 0.45
    nx = (x_idx - cx) / (width * 0.62)
    ny = (y_idx - cy) / (height * 0.68)
    dist = np.sqrt(nx * nx + ny * ny)
    t = np.clip(dist, 0.0, 1.0)[..., None]
    # Curva suave + dithering sutil para eliminar banding en degradados oscuros
    t_smooth = t * t * (3.0 - 2.0 * t)
    rng_dither = np.random.default_rng(7)
    dither = rng_dither.uniform(-0.75, 0.75, size=(height, width, 3)).astype(np.float32)
    rgb = np.clip(c_center * (1.0 - t_smooth) + c_edge * t_smooth + dither, 0, 255).astype(np.uint8)
    img = Image.fromarray(rgb, mode="RGB").convert("RGBA")

    if style == "radial_grid":
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        sec_rgb = _hex_to_rgb(colors["secondary"])
        grid_color = (*sec_rgb, 18)
        step = 72
        for x in range(0, width, step):
            draw.line([(x, 0), (x, height)], fill=grid_color, width=1)
        for y in range(0, height, step):
            draw.line([(0, y), (width, y)], fill=grid_color, width=1)
        img = Image.alpha_composite(img, overlay)
    elif style == "radial_stars":
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        rng = np.random.default_rng(42)
        sec_rgb = _hex_to_rgb(colors["secondary"])
        for _ in range(95):
            sx = int(rng.integers(0, width))
            sy = int(rng.integers(0, height))
            radius = int(rng.choice([1, 1, 1, 2]))
            alpha = int(rng.integers(22, 80))
            col = (255, 255, 255, alpha) if rng.random() > 0.35 else (*sec_rgb, alpha)
            draw.ellipse([sx - radius, sy - radius, sx + radius, sy + radius], fill=col)
        img = Image.alpha_composite(img, overlay)

    img.convert("RGB").save(out_path, format="PNG")
    return out_path


class EstudioScene(Scene):
    """Escena base con estética personalizable, marca de agua, breadcrumb y sincronización."""

    def setup(self) -> None:
        super().setup()
        self.theme: dict[str, Any] = load_theme()
        self.c: dict[str, str] = self.theme["colors"]
        self.title_font: str = self.theme.get("typography", {}).get("title_font", "Segoe UI")
        self.body_font: str = self.theme.get("typography", {}).get("body_font", "Segoe UI")
        self._elapsed: float = 0.0
        self._persistent_mobjects: list[Any] = []
        self._breadcrumb_mob: Any = None

        self.camera.background_color = self.c["bg_edge"]
        bg_path = generate_background_image(self.theme)
        bg = ImageMobject(str(bg_path))
        bg.stretch_to_fit_width(config.frame_width)
        bg.stretch_to_fit_height(config.frame_height)
        bg.set_z_index(-100)
        self.add(bg)
        self._persistent_mobjects.append(bg)

        branding = self.theme.get("branding", {})
        if branding.get("show_watermark", True):
            wm = self._build_watermark(branding.get("watermark_text", "M·H"))
            self.add(wm)
            self._persistent_mobjects.append(wm)

    def _build_watermark(self, label: str) -> VGroup:
        ring = Circle(radius=0.32, color=self.c["primary"], stroke_width=1.8, stroke_opacity=0.45)
        ring.set_fill(self.c["bg_edge"], opacity=0.35)
        txt = Text(label, font=self.title_font, font_size=15, color=self.c["primary"], weight="BOLD")
        txt.set_opacity(0.65)
        txt.move_to(ring.get_center())
        wm = VGroup(ring, txt).to_corner(DR, buff=0.32)
        wm.set_z_index(50)
        return wm

    def set_breadcrumb(self, label: str, animate: bool = True) -> None:
        """Coloca o actualiza la etiqueta discreta superior izquierda (capítulo/sección)."""
        if not self.theme.get("branding", {}).get("show_breadcrumb", True):
            return
        new_mob = Text(label.upper(), font=self.body_font, font_size=16, color=self.c["primary"], weight="BOLD")
        new_mob.set_opacity(0.85)
        new_mob.to_corner(UL, buff=0.38)
        new_mob.set_z_index(50)

        if self._breadcrumb_mob is not None:
            if self._breadcrumb_mob in self._persistent_mobjects:
                self._persistent_mobjects.remove(self._breadcrumb_mob)
            if animate:
                self.play_synced(FadeOut(self._breadcrumb_mob), FadeIn(new_mob), run_time=0.4)
            else:
                self.remove(self._breadcrumb_mob)
                self.add(new_mob)
        else:
            if animate:
                self.play_synced(FadeIn(new_mob), run_time=0.4)
            else:
                self.add(new_mob)

        self._breadcrumb_mob = new_mob
        self._persistent_mobjects.append(new_mob)

    def play_synced(self, *animations: Any, run_time: float = 1.0, **kwargs: Any) -> None:
        self.play(*animations, run_time=run_time, **kwargs)
        self._elapsed += run_time

    def wait_synced(self, duration: float) -> None:
        if duration > 0.02:
            self.wait(duration)
            self._elapsed += duration

    def wait_until(self, target_second: float) -> None:
        """Espera exactamente hasta llegar al segundo indicado de la narración."""
        remaining = target_second - self._elapsed
        if remaining > 0.02:
            self.wait_synced(remaining)

    def clear_stage(self, run_time: float = 0.55) -> None:
        """Limpia los elementos de la escena manteniendo fondo, marca de agua y breadcrumb."""
        to_remove = [m for m in self.mobjects if m not in self._persistent_mobjects]
        if to_remove:
            self.play_synced(*[FadeOut(m) for m in to_remove], run_time=run_time)

    def make_pill(self, text: str, accent_key: str = "highlight") -> VGroup:
        """Crea una cápsula elegante para destacar un dato o idea clave."""
        color = self.c.get(accent_key, self.c["highlight"])
        label = Text(text, font=self.body_font, font_size=20, color=color, weight="BOLD")
        box = RoundedRectangle(
            corner_radius=0.22,
            width=label.width + 0.55,
            height=label.height + 0.28,
            color=color,
            stroke_width=1.8,
            fill_color=self.c["card_bg"],
            fill_opacity=0.82,
        )
        label.move_to(box.get_center())
        return VGroup(box, label)

    def make_card(self, title: str, body: str, accent_key: str = "primary", width: float = 5.6) -> VGroup:
        """Crea una tarjeta limpia con borde fino y título destacado."""
        accent = self.c.get(accent_key, self.c["primary"])
        t_mob = Text(title, font=self.title_font, font_size=24, color=accent, weight="BOLD")
        b_mob = Text(body, font=self.body_font, font_size=20, color=self.c["text"], line_spacing=1.2)
        if b_mob.width > width - 0.65:
            b_mob.scale((width - 0.65) / b_mob.width)
        content = VGroup(t_mob, b_mob).arrange(DOWN, aligned_edge=LEFT, buff=0.22)
        box = RoundedRectangle(
            corner_radius=0.18,
            width=max(width, content.width + 0.65),
            height=content.height + 0.65,
            color=accent,
            stroke_width=1.8,
            fill_color=self.c["card_bg"],
            fill_opacity=0.86,
        )
        content.move_to(box.get_center())
        return VGroup(box, content)

    def show_chapter_card(
        self,
        chapter_tag: str,
        title: str,
        subtitle: str | None = None,
        hold: float = 1.6,
    ) -> VGroup:
        """Muestra una portada de capítulo estilo documental con subrayado animado."""
        tag = Text(chapter_tag.upper(), font=self.body_font, font_size=22, color=self.c["secondary"], weight="BOLD")
        title_mob = Text(title, font=self.title_font, font_size=50, color=self.c["primary"], weight="BOLD")
        if title_mob.width > 11.8:
            title_mob.scale(11.8 / title_mob.width)
        underline = Line(LEFT * (title_mob.width * 0.45), RIGHT * (title_mob.width * 0.45), color=self.c["primary"], stroke_width=3)

        items: list[Any] = [tag, title_mob, underline]
        if subtitle:
            sub_mob = Text(subtitle, font=self.body_font, font_size=26, color=self.c["text"])
            if sub_mob.width > 11.2:
                sub_mob.scale(11.2 / sub_mob.width)
            items.append(sub_mob)

        group = VGroup(*items).arrange(DOWN, buff=0.34).move_to(ORIGIN + UP * 0.2)
        self.play_synced(FadeIn(tag, shift=DOWN * 0.2), run_time=0.45)
        self.play_synced(Write(title_mob), run_time=0.9)
        self.play_synced(Write(underline), run_time=0.45)
        if subtitle:
            self.play_synced(FadeIn(items[-1], shift=UP * 0.15), run_time=0.45)
        self.wait_synced(hold)
        return group


class EstudioMovingScene(EstudioScene, MovingCameraScene):
    """Escena base con cámara cinematográfica (zooms suaves y paneos) + estética del Estudio."""

    def setup(self) -> None:
        MovingCameraScene.setup(self)
        EstudioScene.setup(self)
        self.camera.frame.save_state()

    def zoom_to(self, target: Any, width: float = 7.2, run_time: float = 1.2) -> None:
        point = target.get_center() if hasattr(target, "get_center") else target
        self.play_synced(
            self.camera.frame.animate.move_to(point).set(width=width),
            run_time=run_time,
        )

    def reset_camera(self, run_time: float = 1.1) -> None:
        self.play_synced(self.camera.frame.animate.restore(), run_time=run_time)


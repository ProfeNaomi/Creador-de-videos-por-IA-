"""Gestión de configuración visual (estética) y de voz del Estudio."""
from __future__ import annotations

import copy
import json
from typing import Any

from engine.paths import THEME_FILE, VOICE_FILE, ensure_base_dirs

THEME_PRESETS: dict[str, dict[str, Any]] = {
    "amatista_nocturno": {
        "preset_id": "amatista_nocturno",
        "preset_name": "Amatista Nocturno",
        "description": "Morado profundo elegante con acentos dorados y lavanda luminoso.",
        "colors": {
            "bg_center": "#21113b",
            "bg_edge": "#0c0618",
            "primary": "#f4c95d",
            "secondary": "#b794f4",
            "text": "#f8f5ff",
            "muted": "#b8accf",
            "highlight": "#5eead4",
            "alert": "#fb7185",
            "card_bg": "#1a0f2e",
            "card_border": "#6d4aa3",
        },
        "background_style": "radial_stars",
        "typography": {
            "title_font": "Segoe UI",
            "body_font": "Segoe UI",
        },
        "branding": {
            "channel_name": "Matemática en Historia",
            "watermark_text": "M·H",
            "show_watermark": True,
            "show_breadcrumb": True,
        },
        "subtitles": {
            "enabled": True,
            "font_size": 46,
            "color": "#ffffff",
            "outline_color": "#0c0618",
            "margin_bottom": 42,
        },
    },
    "violeta_dorado": {
        "preset_id": "violeta_dorado",
        "preset_name": "Violeta & Dorado Imperial",
        "description": "Fondo ciruela-índigo vibrante con oro cálido y turquesa científico.",
        "colors": {
            "bg_center": "#2c134b",
            "bg_edge": "#110720",
            "primary": "#fbbf24",
            "secondary": "#38bdf8",
            "text": "#faf5ff",
            "muted": "#c4b5dc",
            "highlight": "#34d399",
            "alert": "#f87171",
            "card_bg": "#21103a",
            "card_border": "#8b5cf6",
        },
        "background_style": "radial_grid",
        "typography": {
            "title_font": "Segoe UI",
            "body_font": "Segoe UI",
        },
        "branding": {
            "channel_name": "Matemática en Historia",
            "watermark_text": "M·H",
            "show_watermark": True,
            "show_breadcrumb": True,
        },
        "subtitles": {
            "enabled": True,
            "font_size": 46,
            "color": "#ffffff",
            "outline_color": "#110720",
            "margin_bottom": 42,
        },
    },
    "lavanda_editorial": {
        "preset_id": "lavanda_editorial",
        "preset_name": "Lavanda Editorial",
        "description": "Tono berenjena suave y literario con acentos durazno-dorado y lila.",
        "colors": {
            "bg_center": "#322048",
            "bg_edge": "#170e24",
            "primary": "#f5be95",
            "secondary": "#d8b4fe",
            "text": "#fffcff",
            "muted": "#cbbbd9",
            "highlight": "#86efac",
            "alert": "#fda4af",
            "card_bg": "#261838",
            "card_border": "#9f7aea",
        },
        "background_style": "radial",
        "typography": {
            "title_font": "Georgia",
            "body_font": "Segoe UI",
        },
        "branding": {
            "channel_name": "Matemática en Historia",
            "watermark_text": "M·H",
            "show_watermark": True,
            "show_breadcrumb": True,
        },
        "subtitles": {
            "enabled": True,
            "font_size": 46,
            "color": "#ffffff",
            "outline_color": "#170e24",
            "margin_bottom": 42,
        },
    },
    "pizarra_noche": {
        "preset_id": "pizarra_noche",
        "preset_name": "Pizarra Azul Noche (Referencia)",
        "description": "Estilo documental clásico azul marino profundo con dorado y cian.",
        "colors": {
            "bg_center": "#12213c",
            "bg_edge": "#070d18",
            "primary": "#eab308",
            "secondary": "#38bdf8",
            "text": "#f8fafc",
            "muted": "#94a3b8",
            "highlight": "#4ade80",
            "alert": "#f87171",
            "card_bg": "#0f1c33",
            "card_border": "#3b82f6",
        },
        "background_style": "radial_stars",
        "typography": {
            "title_font": "Segoe UI",
            "body_font": "Segoe UI",
        },
        "branding": {
            "channel_name": "Matemática en Historia",
            "watermark_text": "M·H",
            "show_watermark": True,
            "show_breadcrumb": True,
        },
        "subtitles": {
            "enabled": True,
            "font_size": 46,
            "color": "#ffffff",
            "outline_color": "#070d18",
            "margin_bottom": 42,
        },
    },
}

CURATED_SPANISH_VOICES: list[dict[str, str]] = [
    {"id": "es-CL-CatalinaNeural", "name": "Catalina", "region": "Chile", "gender": "Femenina", "note": "Cálida y clara, ideal para narración cercana"},
    {"id": "es-CL-LorenzoNeural", "name": "Lorenzo", "region": "Chile", "gender": "Masculina", "note": "Serena y pausada"},
    {"id": "es-ES-XimenaNeural", "name": "Ximena", "region": "España", "gender": "Femenina", "note": "Expresiva, estilo documental narrativo"},
    {"id": "es-ES-ElviraNeural", "name": "Elvira", "region": "España", "gender": "Femenina", "note": "Elegante y académica"},
    {"id": "es-ES-AlvaroNeural", "name": "Álvaro", "region": "España", "gender": "Masculina", "note": "Clásica de documental científico"},
    {"id": "es-MX-DaliaNeural", "name": "Dalia", "region": "México", "gender": "Femenina", "note": "Muy natural y didáctica"},
    {"id": "es-MX-JorgeNeural", "name": "Jorge", "region": "México", "gender": "Masculina", "note": "Firme y amigable"},
    {"id": "es-CO-SalomeNeural", "name": "Salomé", "region": "Colombia", "gender": "Femenina", "note": "Suave y envolvente para contar historias"},
    {"id": "es-CO-GonzaloNeural", "name": "Gonzalo", "region": "Colombia", "gender": "Masculina", "note": "Pausada y clara"},
    {"id": "es-AR-ElenaNeural", "name": "Elena", "region": "Argentina", "gender": "Femenina", "note": "Natural y cercana"},
    {"id": "es-AR-TomasNeural", "name": "Tomás", "region": "Argentina", "gender": "Masculina", "note": "Conversacional y fluida"},
    {"id": "es-US-PalomaNeural", "name": "Paloma", "region": "Español neutro", "gender": "Femenina", "note": "Acento latinoamericano neutro"},
    {"id": "es-US-AlonsoNeural", "name": "Alonso", "region": "Español neutro", "gender": "Masculina", "note": "Acento latinoamericano neutro"},
]

DEFAULT_VOICE_CONFIG: dict[str, Any] = {
    "provider": "edge_tts",
    "voice_id": "es-CL-CatalinaNeural",
    "rate": "-4%",
    "pitch": "+0Hz",
    "elevenlabs_api_key": "",
    "elevenlabs_voice_id": "",
    "elevenlabs_model_id": "eleven_multilingual_v2",
    "my_voice": {
        "preset": "voz_en_mi_cabeza",
        "warmth_db": 6.0,
        "presence_db": 1.5,
        "de_ess_db": -3.5,
        "pitch_semitones": -0.3,
        "noise_reduction": True,
        "trim_silences": False,
        "use_whisper": True,
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(result.get(k), dict):
            result[k] = _deep_merge(result[k], v)
        else:
            result[k] = copy.deepcopy(v)
    return result


def load_theme() -> dict[str, Any]:
    ensure_base_dirs()
    default_theme = copy.deepcopy(THEME_PRESETS["amatista_nocturno"])
    if not THEME_FILE.exists():
        save_theme(default_theme)
        return default_theme
    with THEME_FILE.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return _deep_merge(default_theme, data)


def save_theme(theme_data: dict[str, Any]) -> dict[str, Any]:
    ensure_base_dirs()
    default_theme = copy.deepcopy(THEME_PRESETS["amatista_nocturno"])
    merged = _deep_merge(default_theme, theme_data)
    with THEME_FILE.open("w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2, ensure_ascii=False)
    return merged


def load_voice_config() -> dict[str, Any]:
    ensure_base_dirs()
    if not VOICE_FILE.exists():
        save_voice_config(DEFAULT_VOICE_CONFIG)
        return copy.deepcopy(DEFAULT_VOICE_CONFIG)
    with VOICE_FILE.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return _deep_merge(DEFAULT_VOICE_CONFIG, data)


def save_voice_config(voice_data: dict[str, Any]) -> dict[str, Any]:
    ensure_base_dirs()
    merged = _deep_merge(DEFAULT_VOICE_CONFIG, voice_data)
    with VOICE_FILE.open("w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2, ensure_ascii=False)
    return merged

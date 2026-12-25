"""Rutas centrales del Estudio de Videos Educativos."""
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT_DIR / "config"
PROJECTS_DIR = ROOT_DIR / "projects"
CACHE_DIR = ROOT_DIR / ".cache"
STUDIO_DIR = ROOT_DIR / "studio"
STUDIO_STATIC_DIR = STUDIO_DIR / "static"

THEME_FILE = CONFIG_DIR / "theme.json"
VOICE_FILE = CONFIG_DIR / "voice.json"


def ensure_base_dirs() -> None:
    for directory in (CONFIG_DIR, PROJECTS_DIR, CACHE_DIR, CACHE_DIR / "backgrounds", CACHE_DIR / "voice_previews"):
        directory.mkdir(parents=True, exist_ok=True)

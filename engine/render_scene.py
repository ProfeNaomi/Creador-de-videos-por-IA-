"""Utilidad para generar voz, renderizar una escena Manim y unir audio + subtítulos."""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from engine.assembler import mux_scene
from engine.config_manager import load_theme
from engine.paths import PROJECTS_DIR
from engine.project_manager import load_project, update_scene
from engine.voice import synthesize_voice


def _detect_scene_class(code_path: Path) -> str:
    content = code_path.read_text(encoding="utf-8")
    match = re.search(r"class\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(\s*(?:EstudioScene|EstudioMovingScene|Scene|MovingCameraScene)\s*\)", content)
    if not match:
        raise ValueError(f"No se encontró ninguna subclase de EstudioScene/EstudioMovingScene en {code_path}")
    return match.group(1)


def render_single_scene(
    project_id: str,
    scene_id: str,
    quality: str = "h",
    regenerate_voice: bool = True,
) -> dict[str, Any]:
    """Ejecuta el pipeline completo de una escena: voz -> Manim -> mux con subtítulos."""
    project = load_project(project_id)
    scene = next((s for s in project["scenes"] if s["id"] == scene_id), None)
    if not scene:
        raise KeyError(f"Escena {scene_id} no encontrada en {project_id}")

    proj_dir = PROJECTS_DIR / project_id
    code_path = proj_dir / "scenes" / f"{scene_id}.py"
    if not code_path.exists():
        raise FileNotFoundError(
            f"Aún no existe código Manim para {scene_id} ({code_path}). "
            "Pide a Antigravity que produzca esta escena."
        )

    audio_path = proj_dir / "audio" / f"{scene_id}.mp3"
    ass_path = proj_dir / "audio" / f"{scene_id}.ass"
    raw_recording = next(
        (p for p in (proj_dir / "audio").glob(f"{scene_id}_raw.*") if p.is_file()),
        None,
    )
    if raw_recording is not None and scene.get("audio_source") == "mic":
        from engine.audio_studio import process_recorded_voice, transcribe_audio_with_timestamps

        if regenerate_voice or not audio_path.exists():
            process_recorded_voice(raw_recording, audio_path)
            voice_info = transcribe_audio_with_timestamps(audio_path, fallback_script=scene.get("script", ""))
        else:
            voice_info = {"audio_path": str(audio_path), "ass_path": str(ass_path)}
    elif regenerate_voice or not audio_path.exists():
        if not scene.get("script", "").strip():
            raise ValueError("La escena no tiene guion escrito para generar voz.")
        voice_info = synthesize_voice(scene["script"], audio_path, generate_subs=True)
    else:
        voice_info = {"audio_path": str(audio_path), "ass_path": str(ass_path)}

    scene_class = _detect_scene_class(code_path)
    quality_flag = f"-q{quality}"
    media_dir = proj_dir / ".manim_media"
    media_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        "-m",
        "manim",
        quality_flag,
        "--media_dir",
        str(media_dir),
        "--disable_caching",
        str(code_path),
        scene_class,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Error al renderizar Manim:\n{res.stderr}\n{res.stdout}")

    # Localizar el MP4 generado por Manim
    candidates = sorted(
        media_dir.rglob(f"{scene_class}.mp4"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError(f"Manim terminó pero no se encontró {scene_class}.mp4 en {media_dir}")
    silent_mp4 = candidates[0]

    final_mp4 = proj_dir / "renders" / f"{scene_id}_final.mp4"
    theme = load_theme()
    mux_scene(
        video_path=silent_mp4,
        audio_path=audio_path,
        output_path=final_mp4,
        ass_path=ass_path,
        burn_subtitles=bool(theme.get("subtitles", {}).get("enabled", True)),
    )

    update_scene(project_id, scene_id, {"status": "renderizada"})
    return {
        "project_id": project_id,
        "scene_id": scene_id,
        "video_path": str(final_mp4),
        "audio_path": str(audio_path),
        "voice_info": voice_info,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Renderiza una escena individual con voz y subtítulos.")
    parser.add_argument("project_id")
    parser.add_argument("scene_id")
    parser.add_argument("-q", "--quality", default="h", choices=["l", "m", "h", "k"])
    parser.add_argument("--keep-voice", action="store_true")
    args = parser.parse_args()
    out = render_single_scene(args.project_id, args.scene_id, quality=args.quality, regenerate_voice=not args.keep_voice)
    print(f"OK -> {out['video_path']}")


if __name__ == "__main__":
    main()

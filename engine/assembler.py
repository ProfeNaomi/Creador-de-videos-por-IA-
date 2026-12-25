"""Ensamblador de escenas y videos completos usando FFmpeg."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from engine.config_manager import load_theme
from engine.paths import PROJECTS_DIR
from engine.voice import get_audio_duration


def get_media_duration(media_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(media_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def _escape_ffmpeg_filter_path(path: Path) -> str:
    """Escapa una ruta de Windows para el filtro ass=... de FFmpeg."""
    posix = path.resolve().as_posix()
    return posix.replace(":", r"\:").replace("'", r"\'")


def mux_scene(
    video_path: Path,
    audio_path: Path,
    output_path: Path,
    ass_path: Path | None = None,
    burn_subtitles: bool | None = None,
    tail_pad: float = 0.6,
) -> Path:
    """Combina video mudo de Manim + narración + subtítulos limpios ASS en un MP4 final de escena."""
    theme = load_theme()
    if burn_subtitles is None:
        burn_subtitles = bool(theme.get("subtitles", {}).get("enabled", True))

    vid_dur = get_media_duration(video_path)
    aud_dur = get_audio_duration(audio_path)
    target_dur = max(vid_dur, aud_dur + tail_pad)
    pad_needed = max(0.0, target_dur - vid_dur)

    vf_parts: list[str] = []
    if pad_needed > 0.05:
        vf_parts.append(f"tpad=stop_mode=clone:stop_duration={pad_needed:.3f}")
    if burn_subtitles and ass_path and ass_path.exists():
        escaped = _escape_ffmpeg_filter_path(ass_path)
        vf_parts.append(f"ass='{escaped}'")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-i",
        str(audio_path),
    ]
    if vf_parts:
        cmd += ["-vf", ",".join(vf_parts)]
    cmd += [
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        "-t",
        f"{target_dur:.3f}",
        str(output_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return output_path


def _format_yt_timestamp(seconds: float) -> str:
    total = int(round(max(0.0, seconds)))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def assemble_project(project_id: str, music_path: Path | None = None, music_volume: float = 0.08) -> dict[str, Any]:
    """Une todas las escenas renderizadas de un proyecto en un único video final 1080p y genera capítulos."""
    proj_dir = PROJECTS_DIR / project_id
    proj_file = proj_dir / "project.json"
    if not proj_file.exists():
        raise FileNotFoundError(f"No existe el proyecto: {project_id}")

    project = json.loads(proj_file.read_text(encoding="utf-8"))
    renders_dir = proj_dir / "renders"
    output_dir = proj_dir / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    clip_paths: list[tuple[dict[str, Any], Path]] = []
    for scene in project.get("scenes", []):
        sid = scene["id"]
        candidate = renders_dir / f"{sid}_final.mp4"
        if candidate.exists():
            clip_paths.append((scene, candidate))

    if not clip_paths:
        raise RuntimeError("No hay escenas renderizadas todavía en este proyecto.")

    # Generar lista de capítulos y archivo concat
    concat_file = output_dir / "concat_list.txt"
    concat_lines: list[str] = []
    chapters: list[str] = []
    cursor = 0.0

    for scene, clip in clip_paths:
        escaped_clip = clip.resolve().as_posix().replace("'", r"'\''")
        concat_lines.append(f"file '{escaped_clip}'")
        chapters.append(f"{_format_yt_timestamp(cursor)} {scene.get('title', scene['id'])}")
        cursor += get_media_duration(clip)

    concat_file.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    chapters_path = output_dir / "chapters.txt"
    chapters_path.write_text("\n".join(chapters) + "\n", encoding="utf-8")

    final_video = output_dir / "video_final.mp4"
    if len(clip_paths) == 1 and not music_path:
        # Copia directa ultrarrápida
        cmd = ["ffmpeg", "-y", "-i", str(clip_paths[0][1]), "-c", "copy", "-movflags", "+faststart", str(final_video)]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    else:
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
        ]
        if music_path and music_path.exists():
            cmd += [
                "-stream_loop",
                "-1",
                "-i",
                str(music_path),
                "-filter_complex",
                f"[1:a]volume={music_volume:.3f}[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map",
                "0:v",
                "-map",
                "[aout]",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "18",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(final_video),
            ]
        else:
            cmd += [
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(final_video),
            ]
        subprocess.run(cmd, check=True, capture_output=True, text=True)

    return {
        "project_id": project_id,
        "video_path": str(final_video),
        "chapters_path": str(chapters_path),
        "chapters": chapters,
        "scene_count": len(clip_paths),
        "total_duration": round(cursor, 2),
    }

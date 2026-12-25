"""Gestión de proyectos de video y escenas (guion + dirección visual + archivos)."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from docx import Document

from engine.paths import PROJECTS_DIR, ensure_base_dirs


def _slugify(value: str) -> str:
    clean = value.lower().strip()
    replacements = {
        "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ü": "u", "ñ": "n",
    }
    for k, v in replacements.items():
        clean = clean.replace(k, v)
    clean = re.sub(r"[^a-z0-9]+", "_", clean).strip("_")
    return clean or "proyecto"


def _project_file(project_id: str) -> Path:
    return PROJECTS_DIR / project_id / "project.json"


def _ensure_project_dirs(project_id: str) -> Path:
    proj_dir = PROJECTS_DIR / project_id
    for sub in ("scenes", "audio", "renders", "output"):
        (proj_dir / sub).mkdir(parents=True, exist_ok=True)
    return proj_dir


def estimate_speech_seconds(script: str, wpm: int = 142) -> int:
    words = len(script.split())
    if words == 0:
        return 0
    return max(2, round((words / wpm) * 60))


def _enrich_scene_status(project_id: str, scene: dict[str, Any]) -> dict[str, Any]:
    proj_dir = PROJECTS_DIR / project_id
    sid = scene["id"]
    audio_file = proj_dir / "audio" / f"{sid}.mp3"
    render_file = proj_dir / "renders" / f"{sid}_final.mp4"
    timings_file = proj_dir / "audio" / f"{sid}.timings.json"
    code_file = proj_dir / "scenes" / f"{sid}.py"

    duration_actual = None
    if timings_file.exists():
        try:
            duration_actual = json.loads(timings_file.read_text(encoding="utf-8")).get("duration")
        except Exception:
            duration_actual = None

    enriched = dict(scene)
    enriched["estimated_seconds"] = estimate_speech_seconds(scene.get("script", ""))
    enriched["actual_seconds"] = duration_actual
    enriched["has_audio"] = audio_file.exists()
    enriched["has_render"] = render_file.exists()
    enriched["has_code"] = code_file.exists()
    enriched["audio_url"] = f"/media/{project_id}/audio/{sid}.mp3" if audio_file.exists() else None
    enriched["video_url"] = f"/media/{project_id}/renders/{sid}_final.mp4" if render_file.exists() else None
    return enriched


def list_projects() -> list[dict[str, Any]]:
    ensure_base_dirs()
    projects: list[dict[str, Any]] = []
    for pdir in sorted(PROJECTS_DIR.iterdir()):
        pfile = pdir / "project.json"
        if pdir.is_dir() and pfile.exists():
            data = json.loads(pfile.read_text(encoding="utf-8"))
            scenes = [_enrich_scene_status(data["id"], s) for s in data.get("scenes", [])]
            final_mp4 = pdir / "output" / "video_final.mp4"
            projects.append(
                {
                    "id": data["id"],
                    "title": data.get("title", data["id"]),
                    "description": data.get("description", ""),
                    "updated_at": data.get("updated_at", ""),
                    "scene_count": len(scenes),
                    "rendered_count": sum(1 for s in scenes if s["has_render"]),
                    "estimated_total_seconds": sum(s["actual_seconds"] or s["estimated_seconds"] for s in scenes),
                    "has_final_video": final_mp4.exists(),
                }
            )
    return projects


def load_project(project_id: str) -> dict[str, Any]:
    pfile = _project_file(project_id)
    if not pfile.exists():
        raise FileNotFoundError(f"Proyecto no encontrado: {project_id}")
    data = json.loads(pfile.read_text(encoding="utf-8"))
    data["scenes"] = [_enrich_scene_status(project_id, s) for s in data.get("scenes", [])]
    final_mp4 = PROJECTS_DIR / project_id / "output" / "video_final.mp4"
    chapters_txt = PROJECTS_DIR / project_id / "output" / "chapters.txt"
    data["has_final_video"] = final_mp4.exists()
    data["final_video_url"] = f"/media/{project_id}/output/video_final.mp4" if final_mp4.exists() else None
    data["chapters_text"] = chapters_txt.read_text(encoding="utf-8") if chapters_txt.exists() else ""
    return data


def save_project_raw(project_id: str, data: dict[str, Any]) -> dict[str, Any]:
    _ensure_project_dirs(project_id)
    clean_scenes = []
    for s in data.get("scenes", []):
        clean_scenes.append(
            {
                "id": s["id"],
                "type": s.get("type", "escena"),
                "title": s.get("title", "Nueva escena"),
                "breadcrumb": s.get("breadcrumb", ""),
                "script": s.get("script", ""),
                "visual_direction": s.get("visual_direction", ""),
                "notes": s.get("notes", ""),
                "status": s.get("status", "borrador"),
                "audio_source": s.get("audio_source", "tts"),
            }
        )
    payload = {
        "id": project_id,
        "title": data.get("title", project_id),
        "description": data.get("description", ""),
        "created_at": data.get("created_at") or datetime.now().isoformat(timespec="seconds"),
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "scenes": clean_scenes,
    }
    _project_file(project_id).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return load_project(project_id)


def create_project(title: str, description: str = "", project_id: str | None = None) -> dict[str, Any]:
    ensure_base_dirs()
    pid = project_id or _slugify(title)
    base_pid = pid
    counter = 2
    while _project_file(pid).exists():
        pid = f"{base_pid}_{counter}"
        counter += 1

    data = {
        "id": pid,
        "title": title.strip() or "Nuevo Video",
        "description": description.strip(),
        "scenes": [
            {
                "id": "s01_escena_1",
                "type": "escena",
                "title": "Escena 1",
                "breadcrumb": "1 · INICIO",
                "script": "",
                "visual_direction": "Describe aquí qué aparece primero en pantalla, qué aparece después y cómo se anima.",
                "notes": "",
                "status": "borrador",
            }
        ],
    }
    return save_project_raw(pid, data)


def add_scene(
    project_id: str,
    title: str,
    scene_type: str = "escena",
    breadcrumb: str = "",
    script: str = "",
    visual_direction: str = "",
    notes: str = "",
) -> dict[str, Any]:
    project = load_project(project_id)
    existing_ids = {s["id"] for s in project["scenes"]}
    idx = len(project["scenes"]) + 1
    slug = _slugify(title)[:24]
    sid = f"s{idx:02d}_{slug}"
    while sid in existing_ids:
        idx += 1
        sid = f"s{idx:02d}_{slug}"

    new_scene = {
        "id": sid,
        "type": scene_type,
        "title": title.strip() or f"Escena {idx}",
        "breadcrumb": breadcrumb.strip(),
        "script": script,
        "visual_direction": visual_direction,
        "notes": notes,
        "status": "borrador",
    }
    project["scenes"].append(new_scene)
    return save_project_raw(project_id, project)


def update_scene(project_id: str, scene_id: str, updates: dict[str, Any]) -> dict[str, Any]:
    project = load_project(project_id)
    found = False
    for s in project["scenes"]:
        if s["id"] == scene_id:
            for field in ("title", "type", "breadcrumb", "script", "visual_direction", "notes", "status", "audio_source"):
                if field in updates:
                    s[field] = updates[field]
            found = True
            break
    if not found:
        raise KeyError(f"Escena no encontrada: {scene_id}")
    return save_project_raw(project_id, project)


def delete_scene(project_id: str, scene_id: str) -> dict[str, Any]:
    project = load_project(project_id)
    project["scenes"] = [s for s in project["scenes"] if s["id"] != scene_id]
    return save_project_raw(project_id, project)


def reorder_scenes(project_id: str, scene_ids: list[str]) -> dict[str, Any]:
    project = load_project(project_id)
    by_id = {s["id"]: s for s in project["scenes"]}
    ordered = [by_id[sid] for sid in scene_ids if sid in by_id]
    for s in project["scenes"]:
        if s["id"] not in scene_ids:
            ordered.append(s)
    project["scenes"] = ordered
    return save_project_raw(project_id, project)


def import_document_as_scenes(project_id: str, filename: str, raw_bytes: bytes) -> dict[str, Any]:
    """Importa un archivo .txt, .md o .docx y agrega sus bloques como escenas editables."""
    ext = Path(filename).suffix.lower()
    if ext == ".docx":
        tmp_path = PROJECTS_DIR / project_id / "_tmp_import.docx"
        tmp_path.write_bytes(raw_bytes)
        try:
            doc = Document(str(tmp_path))
            paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        finally:
            if tmp_path.exists():
                tmp_path.unlink()
        full_text = "\n\n".join(paragraphs)
    else:
        full_text = raw_bytes.decode("utf-8", errors="replace")

    # Dividir por encabezados markdown (# / ##) o por bloques separados por '---' o párrafos agrupados
    blocks = re.split(r"\n\s*(?:#{1,3}\s+|---+)\s*", full_text.strip())
    blocks = [b.strip() for b in blocks if b.strip()]
    if len(blocks) <= 1:
        # Agrupar cada 2 párrafos para escenas cómodas de ~30-60s
        paras = [p.strip() for p in re.split(r"\n\s*\n", full_text.strip()) if p.strip()]
        blocks = ["\n\n".join(paras[i : i + 2]) for i in range(0, len(paras), 2)]

    project = load_project(project_id)
    for idx, block in enumerate(blocks, start=1):
        lines = block.splitlines()
        first_line = lines[0].strip("# ").strip()
        if len(lines) > 1 and len(first_line) < 75:
            title = first_line
            script = "\n".join(lines[1:]).strip()
        else:
            title = f"Escena importada {idx}"
            script = block
        project = add_scene(
            project_id=project_id,
            title=title,
            scene_type="escena",
            breadcrumb=f"{len(project['scenes']) + 1} · {title[:26].upper()}",
            script=script,
            visual_direction="",
            notes=f"Importado desde {filename}",
        )
    return project

"""Servidor local FastAPI para la App de Escritorio del Estudio."""
from __future__ import annotations

import hashlib
import json
import traceback
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from engine.assembler import assemble_project
from engine.audio_studio import (
    MY_VOICE_PRESETS,
    elevenlabs_speech_to_speech,
    process_recorded_voice,
    transcribe_audio_with_timestamps,
)
from engine.config_manager import (
    CURATED_SPANISH_VOICES,
    THEME_PRESETS,
    load_theme,
    load_voice_config,
    save_theme,
    save_voice_config,
)
from engine.paths import CACHE_DIR, PROJECTS_DIR, STUDIO_STATIC_DIR, ensure_base_dirs
from engine.project_manager import (
    add_scene,
    create_project,
    delete_scene,
    import_document_as_scenes,
    list_projects,
    load_project,
    reorder_scenes,
    update_scene,
)
from engine.render_scene import render_single_scene
from engine.voice import synthesize_voice

ensure_base_dirs()

app = FastAPI(title="Estudio de Videos Educativos")


class VoiceTestRequest(BaseModel):
    text: str
    provider: str | None = None
    voice_id: str | None = None
    rate: str | None = None
    pitch: str | None = None
    elevenlabs_api_key: str | None = None
    elevenlabs_voice_id: str | None = None


class MyVoiceProcessRequest(BaseModel):
    preset: str | None = None
    warmth_db: float | None = None
    presence_db: float | None = None
    de_ess_db: float | None = None
    pitch_semitones: float | None = None
    noise_reduction: bool | None = None
    trim_silences: bool | None = None


class CreateProjectRequest(BaseModel):
    title: str
    description: str = ""


class AddSceneRequest(BaseModel):
    title: str
    type: str = "escena"
    breadcrumb: str = ""
    script: str = ""
    visual_direction: str = ""
    notes: str = ""


class ReorderRequest(BaseModel):
    scene_ids: list[str]


class RenderSceneRequest(BaseModel):
    quality: str = "m"
    regenerate_voice: bool = True


def _latest_my_voice_raw() -> Path | None:
    preview_dir = CACHE_DIR / "voice_previews"
    candidates = sorted(preview_dir.glob("my_voice_raw.*"), key=lambda p: p.stat().st_mtime, reverse=True)
    return candidates[0] if candidates else None


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STUDIO_STATIC_DIR / "index.html")


# --- Estética / Tema ---
@app.get("/api/theme")
def api_get_theme() -> dict[str, Any]:
    return {"theme": load_theme(), "presets": THEME_PRESETS}


@app.put("/api/theme")
def api_save_theme(payload: dict[str, Any]) -> dict[str, Any]:
    saved = save_theme(payload)
    return {"ok": True, "theme": saved}


# --- Estudio de Voz ---
@app.get("/api/voice")
def api_get_voice() -> dict[str, Any]:
    raw_file = _latest_my_voice_raw()
    processed_file = CACHE_DIR / "voice_previews" / "my_voice_processed.mp3"
    return {
        "voice": load_voice_config(),
        "catalog": CURATED_SPANISH_VOICES,
        "my_voice_presets": MY_VOICE_PRESETS,
        "has_raw_sample": raw_file is not None,
        "raw_sample_url": f"/cache/voice_previews/{raw_file.name}" if raw_file else None,
        "processed_sample_url": f"/cache/voice_previews/{processed_file.name}" if processed_file.exists() else None,
    }


@app.put("/api/voice")
def api_save_voice(payload: dict[str, Any]) -> dict[str, Any]:
    saved = save_voice_config(payload)
    return {"ok": True, "voice": saved}


@app.post("/api/voice/preview")
def api_voice_preview(req: VoiceTestRequest) -> dict[str, Any]:
    text = req.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Escribe una frase para escuchar la voz.")
    override = req.model_dump(exclude={"text"}, exclude_none=True)
    key = hashlib.md5(f"{text}|{override}".encode("utf-8")).hexdigest()[:12]
    out_audio = CACHE_DIR / "voice_previews" / f"preview_{key}.mp3"
    try:
        info = synthesize_voice(text=text, output_audio=out_audio, voice_override=override, generate_subs=False)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"No se pudo generar la prueba de voz: {exc}") from exc
    return {
        "ok": True,
        "audio_url": f"/cache/voice_previews/{out_audio.name}",
        "duration": info["duration"],
    }


@app.post("/api/voice/my-voice/upload")
async def api_upload_my_voice_sample(
    file: UploadFile = File(...),
    settings_json: str = Form(default="{}"),
) -> dict[str, Any]:
    """Recibe una grabación del micrófono o archivo subido y genera el comparador A/B."""
    preview_dir = CACHE_DIR / "voice_previews"
    preview_dir.mkdir(parents=True, exist_ok=True)
    for old in preview_dir.glob("my_voice_raw.*"):
        old.unlink(missing_ok=True)

    ext = Path(file.filename or "grabacion.webm").suffix.lower() or ".webm"
    raw_path = preview_dir / f"my_voice_raw{ext}"
    raw_path.write_bytes(await file.read())

    # Convertir también el original a MP3 limpio sin filtros para reproducción universal en HTML5
    raw_play_mp3 = preview_dir / "my_voice_raw_play.mp3"
    import subprocess
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(raw_path), "-ac", "1", "-c:a", "libmp3lame", "-b:a", "192k", str(raw_play_mp3)],
        check=True,
        capture_output=True,
        text=True,
    )

    try:
        settings = json.loads(settings_json) if settings_json else {}
    except Exception:
        settings = {}

    processed_path = preview_dir / "my_voice_processed.mp3"
    try:
        info = process_recorded_voice(raw_path, processed_path, settings=settings)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {
        "ok": True,
        "raw_url": f"/cache/voice_previews/{raw_play_mp3.name}",
        "processed_url": f"/cache/voice_previews/{processed_path.name}",
        "duration": info["duration"],
    }


@app.post("/api/voice/my-voice/reprocess")
def api_reprocess_my_voice(req: MyVoiceProcessRequest) -> dict[str, Any]:
    raw_path = _latest_my_voice_raw()
    if raw_path is None:
        raise HTTPException(status_code=400, detail="Primero graba o sube una prueba con tu micrófono.")
    processed_path = CACHE_DIR / "voice_previews" / "my_voice_processed.mp3"
    try:
        info = process_recorded_voice(raw_path, processed_path, settings=req.model_dump(exclude_none=True))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return {
        "ok": True,
        "processed_url": f"/cache/voice_previews/{processed_path.name}",
        "duration": info["duration"],
    }


@app.post("/api/voice/my-voice/elevenlabs-sts")
def api_my_voice_elevenlabs_sts() -> dict[str, Any]:
    raw_path = CACHE_DIR / "voice_previews" / "my_voice_processed.mp3"
    if not raw_path.exists():
        raise HTTPException(status_code=400, detail="Primero graba o sube una muestra de tu voz.")
    cfg = load_voice_config()
    api_key = cfg.get("elevenlabs_api_key", "").strip()
    voice_id = cfg.get("elevenlabs_voice_id", "").strip()
    if not api_key or not voice_id:
        raise HTTPException(status_code=400, detail="Configura primero tu API Key y Voice ID de ElevenLabs.")
    out_path = CACHE_DIR / "voice_previews" / "my_voice_elevenlabs_sts.mp3"
    try:
        info = elevenlabs_speech_to_speech(raw_path, out_path, api_key=api_key, voice_id=voice_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error en ElevenLabs Voice Changer: {exc}") from exc
    return {
        "ok": True,
        "sts_url": f"/cache/voice_previews/{out_path.name}",
        "duration": info["duration"],
    }


# --- Proyectos y Escenas ---
@app.get("/api/projects")
def api_list_projects() -> dict[str, Any]:
    return {"projects": list_projects()}


@app.post("/api/projects")
def api_create_project(req: CreateProjectRequest) -> dict[str, Any]:
    proj = create_project(title=req.title, description=req.description)
    return {"ok": True, "project": proj}


@app.get("/api/projects/{project_id}")
def api_get_project(project_id: str) -> dict[str, Any]:
    try:
        return {"project": load_project(project_id)}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/projects/{project_id}/scenes")
def api_add_scene(project_id: str, req: AddSceneRequest) -> dict[str, Any]:
    proj = add_scene(
        project_id=project_id,
        title=req.title,
        scene_type=req.type,
        breadcrumb=req.breadcrumb,
        script=req.script,
        visual_direction=req.visual_direction,
        notes=req.notes,
    )
    return {"ok": True, "project": proj}


@app.put("/api/projects/{project_id}/scenes/{scene_id}")
def api_update_scene(project_id: str, scene_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    try:
        proj = update_scene(project_id, scene_id, payload)
        return {"ok": True, "project": proj}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.delete("/api/projects/{project_id}/scenes/{scene_id}")
def api_delete_scene(project_id: str, scene_id: str) -> dict[str, Any]:
    proj = delete_scene(project_id, scene_id)
    return {"ok": True, "project": proj}


@app.post("/api/projects/{project_id}/reorder")
def api_reorder_scenes(project_id: str, req: ReorderRequest) -> dict[str, Any]:
    proj = reorder_scenes(project_id, req.scene_ids)
    return {"ok": True, "project": proj}


@app.post("/api/projects/{project_id}/import")
async def api_import_document(project_id: str, file: UploadFile = File(...)) -> dict[str, Any]:
    raw = await file.read()
    proj = import_document_as_scenes(project_id, file.filename or "guion.txt", raw)
    return {"ok": True, "project": proj}


@app.post("/api/projects/{project_id}/scenes/{scene_id}/voice")
def api_generate_scene_voice(project_id: str, scene_id: str) -> dict[str, Any]:
    project = load_project(project_id)
    scene = next((s for s in project["scenes"] if s["id"] == scene_id), None)
    if not scene:
        raise HTTPException(status_code=404, detail="Escena no encontrada")
    script = scene.get("script", "").strip()
    if not script:
        raise HTTPException(status_code=400, detail="Escribe el guion de la escena antes de generar la voz.")
    out_audio = PROJECTS_DIR / project_id / "audio" / f"{scene_id}.mp3"
    try:
        info = synthesize_voice(script, out_audio, generate_subs=True)
        update_scene(project_id, scene_id, {"audio_source": "tts"})
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error generando voz: {exc}") from exc
    return {"ok": True, "voice_info": info, "project": load_project(project_id)}


@app.post("/api/projects/{project_id}/scenes/{scene_id}/voice-upload")
async def api_upload_scene_voice(
    project_id: str,
    scene_id: str,
    file: UploadFile = File(...),
) -> dict[str, Any]:
    """Graba o sube tu voz real para una escena, aplica tu filtro cálido y extrae timestamps con Whisper."""
    project = load_project(project_id)
    scene = next((s for s in project["scenes"] if s["id"] == scene_id), None)
    if not scene:
        raise HTTPException(status_code=404, detail="Escena no encontrada")

    audio_dir = PROJECTS_DIR / project_id / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    for old in audio_dir.glob(f"{scene_id}_raw.*"):
        old.unlink(missing_ok=True)

    ext = Path(file.filename or "escena.webm").suffix.lower() or ".webm"
    raw_path = audio_dir / f"{scene_id}_raw{ext}"
    raw_path.write_bytes(await file.read())

    out_audio = audio_dir / f"{scene_id}.mp3"
    cfg = load_voice_config().get("my_voice", {})
    try:
        process_recorded_voice(raw_path, out_audio, settings=cfg)
        info = transcribe_audio_with_timestamps(
            out_audio,
            fallback_script=scene.get("script", ""),
            use_whisper=bool(cfg.get("use_whisper", True)),
        )
        update_scene(project_id, scene_id, {"audio_source": "mic"})
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error procesando tu grabación: {exc}") from exc

    return {"ok": True, "voice_info": info, "project": load_project(project_id)}


@app.post("/api/projects/{project_id}/scenes/{scene_id}/render")
def api_render_scene(project_id: str, scene_id: str, req: RenderSceneRequest) -> dict[str, Any]:
    try:
        result = render_single_scene(
            project_id=project_id,
            scene_id=scene_id,
            quality=req.quality,
            regenerate_voice=req.regenerate_voice,
        )
        return {"ok": True, "result": result, "project": load_project(project_id)}
    except Exception as exc:
        return JSONResponse(
            status_code=500,
            content={"ok": False, "detail": str(exc), "trace": traceback.format_exc()},
        )


@app.post("/api/projects/{project_id}/assemble")
def api_assemble_project(project_id: str) -> dict[str, Any]:
    try:
        result = assemble_project(project_id)
        return {"ok": True, "result": result, "project": load_project(project_id)}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# --- Archivos estáticos y media ---
app.mount("/static", StaticFiles(directory=str(STUDIO_STATIC_DIR)), name="static")
app.mount("/media", StaticFiles(directory=str(PROJECTS_DIR)), name="media")
app.mount("/cache", StaticFiles(directory=str(CACHE_DIR)), name="cache")

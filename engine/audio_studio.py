"""Procesador de voz propia ('Efecto Voz en mi Cabeza'), ElevenLabs Voice Changer y Whisper timestamps."""
from __future__ import annotations

import json
import subprocess
import urllib.request
from pathlib import Path
from typing import Any

from engine.config_manager import load_theme, load_voice_config
from engine.voice import build_subtitle_chunks, get_audio_duration, write_subtitles

MY_VOICE_PRESETS: dict[str, dict[str, Any]] = {
    "voz_en_mi_cabeza": {
        "id": "voz_en_mi_cabeza",
        "name": "Voz en mi cabeza (Cálida)",
        "description": "Simula la conducción ósea: realza graves cálidos (140–220 Hz) y suaviza agudos metálicos.",
        "warmth_db": 6.0,
        "presence_db": 1.5,
        "de_ess_db": -3.5,
        "pitch_semitones": -0.3,
        "noise_reduction": True,
        "trim_silences": False,
    },
    "documental_intimo": {
        "id": "documental_intimo",
        "name": "Documental Íntimo",
        "description": "Equilibrio cálido y cercano, ideal para contar historias matemáticas con claridad.",
        "warmth_db": 4.2,
        "presence_db": 2.2,
        "de_ess_db": -2.5,
        "pitch_semitones": 0.0,
        "noise_reduction": True,
        "trim_silences": False,
    },
    "estudio_limpio": {
        "id": "estudio_limpio",
        "name": "Estudio Limpio (Natural)",
        "description": "Tu voz natural solo con limpieza de ruido, compresión suave y volumen profesional.",
        "warmth_db": 1.5,
        "presence_db": 1.0,
        "de_ess_db": -1.0,
        "pitch_semitones": 0.0,
        "noise_reduction": True,
        "trim_silences": False,
    },
    "radio_profunda": {
        "id": "radio_profunda",
        "name": "Radio Profunda",
        "description": "Mayor cuerpo grave y leve descenso de tono para un timbre aterciopelado.",
        "warmth_db": 7.5,
        "presence_db": 1.8,
        "de_ess_db": -4.0,
        "pitch_semitones": -0.8,
        "noise_reduction": True,
        "trim_silences": False,
    },
}

_WHISPER_MODEL: Any = None


def _get_whisper_model() -> Any:
    global _WHISPER_MODEL
    if _WHISPER_MODEL is None:
        from faster_whisper import WhisperModel

        _WHISPER_MODEL = WhisperModel("small", device="cpu", compute_type="int8")
    return _WHISPER_MODEL


def build_ffmpeg_voice_chain(settings: dict[str, Any]) -> str:
    """Construye la cadena de filtros FFmpeg para simular conducción ósea y mastering de locución."""
    warmth = float(settings.get("warmth_db", 6.0))
    presence = float(settings.get("presence_db", 1.5))
    de_ess = float(settings.get("de_ess_db", -3.5))
    pitch_st = float(settings.get("pitch_semitones", -0.3))
    noise_red = bool(settings.get("noise_reduction", True))
    trim_sil = bool(settings.get("trim_silences", False))

    filters: list[str] = [
        "aresample=48000",
        "highpass=f=72",  # Elimina retumbe grave de escritorio/viento
    ]

    if noise_red:
        filters.append("afftdn=nf=-24:tn=1")

    # Ajuste sutil de tono (preservando la velocidad original con atempo)
    if abs(pitch_st) >= 0.05:
        ratio = 2.0 ** (pitch_st / 12.0)
        inv_ratio = 1.0 / ratio
        filters.append(f"asetrate=48000*{ratio:.6f}")
        filters.append("aresample=48000")
        filters.append(f"atempo={inv_ratio:.6f}")

    # Realce de conducción ósea (calidez/cuerpo en 175 Hz + leve apoyo en 320 Hz)
    if abs(warmth) >= 0.1:
        filters.append(f"equalizer=f=175:t=q:w=1.1:g={warmth:.2f}")
        filters.append(f"equalizer=f=320:t=q:w=1.3:g={warmth * 0.35:.2f}")

    # Limpieza sutil de zona 'nasal/caja' en 520 Hz para claridad
    filters.append("equalizer=f=520:t=q:w=1.6:g=-1.5")

    # Presencia suave (inteligibilidad de consonantes sin dureza)
    if abs(presence) >= 0.1:
        filters.append(f"equalizer=f=2900:t=q:w=1.4:g={presence:.2f}")

    # Suavizado de sibilancias y brillo metálico (de-esser tonal)
    if abs(de_ess) >= 0.1:
        filters.append(f"equalizer=f=6800:t=q:w=1.3:g={de_ess:.2f}")
        filters.append(f"equalizer=f=10500:t=q:w=1.0:g={de_ess * 0.45:.2f}")

    # Compresor suave estilo estudio de locución
    filters.append("acompressor=threshold=-20dB:ratio=2.8:attack=12:release=140:makeup=2")

    # Recorte opcional de pausas excesivamente largas (>0.9s)
    if trim_sil:
        filters.append("silenceremove=stop_periods=-1:stop_duration=0.85:stop_threshold=-42dB")

    # Normalización final estándar podcast/YouTube (-15 LUFS)
    filters.append("loudnorm=I=-15:TP=-1.5:LRA=11")
    return ",".join(filters)


def process_recorded_voice(
    input_audio: Path,
    output_audio: Path,
    settings: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Aplica el filtro cálido ('Voz en mi cabeza') y exporta MP3 limpio de 192 kbps."""
    cfg = load_voice_config().get("my_voice", {})
    effective = dict(MY_VOICE_PRESETS["voz_en_mi_cabeza"])
    effective.update(cfg)
    if settings:
        effective.update({k: v for k, v in settings.items() if v is not None})

    af_chain = build_ffmpeg_voice_chain(effective)
    output_audio.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_audio),
        "-ac",
        "1",
        "-af",
        af_chain,
        "-c:a",
        "libmp3lame",
        "-b:a",
        "192k",
        str(output_audio),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Error procesando audio con FFmpeg:\n{res.stderr}")

    duration = get_audio_duration(output_audio)
    return {
        "audio_path": str(output_audio),
        "duration": round(duration, 3),
        "settings": effective,
    }


def elevenlabs_speech_to_speech(
    input_audio: Path,
    output_audio: Path,
    api_key: str,
    voice_id: str,
    model_id: str = "eleven_multilingual_sts_v2",
) -> dict[str, Any]:
    """Transforma tu grabación real con ElevenLabs Voice Changer conservando tu entonación."""
    boundary = "----EstudioVideosBoundary7MA4YWxkTrZu0gW"
    audio_bytes = input_audio.read_bytes()
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"model_id\"\r\n\r\n{model_id}\r\n".encode("utf-8"),
        (
            f"--{boundary}\r\n"
            f"Content-Disposition: form-data; name=\"audio\"; filename=\"{input_audio.name}\"\r\n"
            f"Content-Type: audio/mpeg\r\n\r\n"
        ).encode("utf-8"),
        audio_bytes,
        f"\r\n--{boundary}--\r\n".encode("utf-8"),
    ]
    body = b"".join(parts)

    url = f"https://api.elevenlabs.io/v1/speech-to-speech/{voice_id}"
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "xi-api-key": api_key,
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )
    output_audio.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(req, timeout=90) as resp:
        output_audio.write_bytes(resp.read())

    return {"audio_path": str(output_audio), "duration": round(get_audio_duration(output_audio), 3)}


def transcribe_audio_with_timestamps(
    audio_path: Path,
    fallback_script: str = "",
    use_whisper: bool = True,
) -> dict[str, Any]:
    """Extrae timestamps exactos palabra por palabra de tu grabación real y genera SRT/ASS."""
    duration = get_audio_duration(audio_path)
    words: list[dict[str, Any]] = []
    method = "proportional"

    if use_whisper:
        try:
            model = _get_whisper_model()
            segments, _info = model.transcribe(
                str(audio_path),
                language="es",
                word_timestamps=True,
                vad_filter=True,
                initial_prompt=fallback_script[:220] if fallback_script else None,
            )
            for seg in segments:
                if seg.words:
                    for w in seg.words:
                        tok = (w.word or "").strip()
                        if tok:
                            words.append(
                                {
                                    "text": tok,
                                    "start": round(float(w.start), 3),
                                    "end": round(float(w.end), 3),
                                }
                            )
            if words:
                method = "faster_whisper"
        except Exception:
            words = []

    if not words and fallback_script.strip():
        tokens = fallback_script.strip().split()
        total_chars = max(1, sum(len(t) for t in tokens))
        cursor = 0.0
        for tok in tokens:
            seg = duration * (len(tok) / total_chars)
            words.append({"text": tok, "start": round(cursor, 3), "end": round(cursor + seg, 3)})
            cursor += seg

    chunks = build_subtitle_chunks(words)
    timings_path = audio_path.with_suffix(".timings.json")
    payload = {
        "duration": round(duration, 3),
        "provider": "my_voice",
        "alignment_method": method,
        "text": " ".join(w["text"] for w in words) if words else fallback_script.strip(),
        "words": words,
        "chunks": chunks,
    }
    timings_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    srt_path = audio_path.with_suffix(".srt")
    ass_path = audio_path.with_suffix(".ass")
    write_subtitles(chunks, srt_path, ass_path, load_theme())

    return {
        "audio_path": str(audio_path),
        "timings_path": str(timings_path),
        "srt_path": str(srt_path),
        "ass_path": str(ass_path),
        "duration": round(duration, 3),
        "word_count": len(words),
        "alignment_method": method,
    }

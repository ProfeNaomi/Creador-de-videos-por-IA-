"""Síntesis de voz natural (Edge TTS + soporte ElevenLabs) con timestamps exactos y subtítulos."""
from __future__ import annotations

import asyncio
import json
import subprocess
import urllib.request
from pathlib import Path
from typing import Any

import edge_tts

from engine.config_manager import load_theme, load_voice_config


def get_audio_duration(audio_path: Path) -> float:
    """Obtiene la duración exacta de un archivo de audio en segundos usando ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def _hex_to_ass_color(hex_color: str, alpha: int = 0) -> str:
    """Convierte #RRGGBB al formato ASS &HAABBGGRR."""
    clean = hex_color.lstrip("#")
    if len(clean) != 6:
        clean = "ffffff"
    r, g, b = clean[0:2], clean[2:4], clean[4:6]
    return f"&H{alpha:02X}{b.upper()}{g.upper()}{r.upper()}"


def _format_srt_time(seconds: float) -> str:
    ms = int(round(max(0.0, seconds) * 1000))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _format_ass_time(seconds: float) -> str:
    cs = int(round(max(0.0, seconds) * 100))
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    s, cs = divmod(rem, 100)
    return f"{h:d}:{m:02d}:{s:02d}.{cs:02d}"


def build_subtitle_chunks(words: list[dict[str, Any]], max_chars: int = 44, max_words: int = 8) -> list[dict[str, Any]]:
    """Agrupa palabras con timestamps en bloques legibles de subtítulos."""
    chunks: list[dict[str, Any]] = []
    if not words:
        return chunks

    current: list[dict[str, Any]] = []
    current_len = 0

    for w in words:
        text = w["text"].strip()
        if not text:
            continue
        gap = (w["start"] - current[-1]["end"]) if current else 0.0
        ends_sentence = bool(current and current[-1]["text"][-1:] in ".?!;:")
        too_long = current and (len(current) >= max_words or current_len + len(text) + 1 > max_chars)

        if current and (too_long or gap > 0.65 or (ends_sentence and len(current) >= 3)):
            chunks.append(
                {
                    "start": current[0]["start"],
                    "end": current[-1]["end"],
                    "text": " ".join(item["text"] for item in current),
                }
            )
            current = []
            current_len = 0

        current.append(w)
        current_len += len(text) + 1

    if current:
        chunks.append(
            {
                "start": current[0]["start"],
                "end": current[-1]["end"],
                "text": " ".join(item["text"] for item in current),
            }
        )
    return chunks


def write_subtitles(chunks: list[dict[str, Any]], srt_path: Path, ass_path: Path, theme: dict[str, Any] | None = None) -> None:
    """Escribe subtítulos en formatos SRT y ASS (estilizado limpio para quemar con FFmpeg)."""
    theme = theme or load_theme()
    sub_cfg = theme.get("subtitles", {})
    font_name = theme.get("typography", {}).get("body_font", "Segoe UI")
    font_size = int(sub_cfg.get("font_size", 46))
    primary_color = _hex_to_ass_color(sub_cfg.get("color", "#ffffff"), alpha=0)
    outline_color = _hex_to_ass_color(sub_cfg.get("outline_color", "#0c0618"), alpha=32)
    shadow_color = _hex_to_ass_color("#000000", alpha=110)
    margin_v = int(sub_cfg.get("margin_bottom", 42))

    # SRT
    srt_lines: list[str] = []
    for idx, ch in enumerate(chunks, start=1):
        srt_lines.append(f"{idx}")
        srt_lines.append(f"{_format_srt_time(ch['start'])} --> {_format_srt_time(ch['end'])}")
        srt_lines.append(ch["text"])
        srt_lines.append("")
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

    # ASS (1920x1080 limpio, sin caja negra, con sombra suave estilo documental)
    ass_header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font_name},{font_size},{primary_color},{primary_color},{outline_color},{shadow_color},0,0,0,0,100,100,0,0,1,2.2,1.6,2,140,140,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass_events = []
    for ch in chunks:
        safe_text = ch["text"].replace("\n", " ").replace("{", "(").replace("}", ")")
        ass_events.append(
            f"Dialogue: 0,{_format_ass_time(ch['start'])},{_format_ass_time(ch['end'])},Default,,0,0,0,,{safe_text}"
        )
    ass_path.write_text(ass_header + "\n".join(ass_events) + "\n", encoding="utf-8")


async def _synthesize_edge_async(
    text: str,
    output_audio: Path,
    voice_id: str,
    rate: str = "-4%",
    pitch: str = "+0Hz",
) -> list[dict[str, Any]]:
    communicate = edge_tts.Communicate(
        text=text.strip(),
        voice=voice_id,
        rate=rate,
        pitch=pitch,
        boundary="WordBoundary",
    )
    words: list[dict[str, Any]] = []
    output_audio.parent.mkdir(parents=True, exist_ok=True)
    with output_audio.open("wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                words.append(
                    {
                        "text": chunk["text"],
                        "start": round(start_s, 3),
                        "end": round(start_s + dur_s, 3),
                    }
                )
    return words


def _synthesize_elevenlabs(
    text: str,
    output_audio: Path,
    api_key: str,
    voice_id: str,
    model_id: str = "eleven_multilingual_v2",
) -> list[dict[str, Any]]:
    """Síntesis vía ElevenLabs REST API (cuando el usuario configure su API key)."""
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    payload = json.dumps(
        {
            "text": text.strip(),
            "model_id": model_id,
            "voice_settings": {"stability": 0.55, "similarity_boost": 0.78, "style": 0.25},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )
    output_audio.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(req, timeout=60) as resp:
        output_audio.write_bytes(resp.read())

    # Estimación proporcional por palabra para subtítulos cuando no se usa endpoint de timestamps
    duration = get_audio_duration(output_audio)
    tokens = text.strip().split()
    total_chars = max(1, sum(len(t) for t in tokens))
    cursor = 0.0
    words: list[dict[str, Any]] = []
    for tok in tokens:
        seg = duration * (len(tok) / total_chars)
        words.append({"text": tok, "start": round(cursor, 3), "end": round(cursor + seg, 3)})
        cursor += seg
    return words


def synthesize_voice(
    text: str,
    output_audio: Path,
    voice_override: dict[str, Any] | None = None,
    generate_subs: bool = True,
) -> dict[str, Any]:
    """Genera audio, JSON de timings por palabra y opcionalmente subtítulos SRT/ASS."""
    cfg = load_voice_config()
    if voice_override:
        cfg.update({k: v for k, v in voice_override.items() if v is not None})

    provider = cfg.get("provider", "edge_tts")
    if provider == "elevenlabs" and cfg.get("elevenlabs_api_key") and cfg.get("elevenlabs_voice_id"):
        words = _synthesize_elevenlabs(
            text=text,
            output_audio=output_audio,
            api_key=cfg["elevenlabs_api_key"],
            voice_id=cfg["elevenlabs_voice_id"],
            model_id=cfg.get("elevenlabs_model_id", "eleven_multilingual_v2"),
        )
    else:
        words = asyncio.run(
            _synthesize_edge_async(
                text=text,
                output_audio=output_audio,
                voice_id=cfg.get("voice_id", "es-CL-CatalinaNeural"),
                rate=cfg.get("rate", "-4%"),
                pitch=cfg.get("pitch", "+0Hz"),
            )
        )

    duration = get_audio_duration(output_audio)
    chunks = build_subtitle_chunks(words)

    timings_path = output_audio.with_suffix(".timings.json")
    timings_payload = {
        "duration": round(duration, 3),
        "voice_id": cfg.get("voice_id"),
        "provider": provider,
        "text": text.strip(),
        "words": words,
        "chunks": chunks,
    }
    timings_path.write_text(json.dumps(timings_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    srt_path = output_audio.with_suffix(".srt")
    ass_path = output_audio.with_suffix(".ass")
    if generate_subs:
        write_subtitles(chunks, srt_path, ass_path, load_theme())

    return {
        "audio_path": str(output_audio),
        "timings_path": str(timings_path),
        "srt_path": str(srt_path) if generate_subs else None,
        "ass_path": str(ass_path) if generate_subs else None,
        "duration": round(duration, 3),
        "word_count": len(words),
    }


def find_cue_time(timings_path: Path, phrase: str, default: float = 0.0) -> float:
    """Busca el segundo exacto donde comienza una palabra o frase dentro del archivo timings.json."""
    if not timings_path.exists():
        return default
    data = json.loads(timings_path.read_text(encoding="utf-8"))
    words = data.get("words", [])
    target = [w.strip(".,;:¡!¿?\"'()").lower() for w in phrase.split() if w.strip()]
    if not target:
        return default
    cleaned = [w["text"].strip(".,;:¡!¿?\"'()").lower() for w in words]
    n = len(target)
    for i in range(len(cleaned) - n + 1):
        if cleaned[i : i + n] == target:
            return float(words[i]["start"])
    # Búsqueda flexible por primera palabra si no hubo match exacto
    for i, token in enumerate(cleaned):
        if token == target[0]:
            return float(words[i]["start"])
    return default

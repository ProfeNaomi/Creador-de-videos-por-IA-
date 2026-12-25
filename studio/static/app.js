const state = {
  theme: null,
  presets: {},
  voice: null,
  voiceCatalog: [],
  myVoicePresets: {},
  projects: [],
  currentProject: null,
  currentSceneId: null,
};

let activeRecorder = null;
let activeStream = null;
let recordedChunks = [];
let recordInterval = null;

const $ = (id) => document.getElementById(id);

function showToast(msg, duration = 2800) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => el.classList.remove("show"), duration);
}

function formatDuration(sec) {
  const total = Math.max(0, Math.round(sec || 0));
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${m}:${String(s).padStart(2, "0")}`;
}

async function api(url, options = {}) {
  const res = await fetch(url, options);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Error HTTP ${res.status}`);
  }
  return data;
}

// ==================== TABS ====================
document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    $(`tab-${btn.dataset.tab}`).classList.add("active");
  });
});

// ==================== ESTÉTICA ====================
const COLOR_KEYS = ["bg_center", "bg_edge", "primary", "secondary", "text", "highlight", "alert", "card_bg"];

function renderPresets() {
  const grid = $("preset-grid");
  grid.innerHTML = "";
  Object.values(state.presets).forEach((preset) => {
    const card = document.createElement("div");
    card.className = "preset-card" + (state.theme?.preset_id === preset.preset_id ? " active" : "");
    card.innerHTML = `
      <div class="preset-swatches">
        <span class="swatch" style="background:${preset.colors.bg_center}"></span>
        <span class="swatch" style="background:${preset.colors.primary}"></span>
        <span class="swatch" style="background:${preset.colors.secondary}"></span>
        <span class="swatch" style="background:${preset.colors.highlight}"></span>
      </div>
      <div class="preset-name">${preset.preset_name}</div>
      <div class="preset-desc">${preset.description}</div>
    `;
    card.addEventListener("click", () => {
      state.theme = JSON.parse(JSON.stringify(preset));
      syncThemeControls();
      updateThemePreview();
      renderPresets();
    });
    grid.appendChild(card);
  });
}

function syncThemeControls() {
  const t = state.theme;
  if (!t) return;
  COLOR_KEYS.forEach((k) => {
    const input = $(`col-${k}`);
    if (input) input.value = t.colors[k] || "#ffffff";
  });
  $("theme-bg-style").value = t.background_style || "radial_stars";
  $("theme-channel-name").value = t.branding?.channel_name || "Matemática en Historia";
  $("theme-watermark").value = t.branding?.watermark_text || "M·H";
  $("theme-show-watermark").checked = Boolean(t.branding?.show_watermark ?? true);
  $("theme-subs-enabled").checked = Boolean(t.subtitles?.enabled ?? true);

  $("topbar-title").textContent = t.branding?.channel_name || "Matemática en Historia";
  $("topbar-badge").textContent = t.branding?.watermark_text || "M·H";
}

function readThemeFromControls() {
  COLOR_KEYS.forEach((k) => {
    const input = $(`col-${k}`);
    if (input) state.theme.colors[k] = input.value;
  });
  state.theme.background_style = $("theme-bg-style").value;
  state.theme.branding.channel_name = $("theme-channel-name").value.trim() || "Matemática en Historia";
  state.theme.branding.watermark_text = $("theme-watermark").value.trim() || "M·H";
  state.theme.branding.show_watermark = $("theme-show-watermark").checked;
  state.theme.subtitles.enabled = $("theme-subs-enabled").checked;
}

function updateThemePreview() {
  const t = state.theme;
  if (!t) return;
  const c = t.colors;
  const canvas = $("live-canvas");
  canvas.style.background = `radial-gradient(circle at 50% 45%, ${c.bg_center} 0%, ${c.bg_edge} 78%)`;

  const tex = $("canvas-texture");
  if (t.background_style === "radial_grid") {
    tex.style.backgroundImage = `linear-gradient(${c.secondary}22 1px, transparent 1px), linear-gradient(90deg, ${c.secondary}22 1px, transparent 1px)`;
    tex.style.backgroundSize = "38px 38px";
  } else if (t.background_style === "radial_stars") {
    tex.style.backgroundImage = `radial-gradient(2px 2px at 14% 22%, #ffffff66, transparent), radial-gradient(1.5px 1.5px at 78% 18%, ${c.secondary}88, transparent), radial-gradient(1.5px 1.5px at 32% 74%, #ffffff55, transparent), radial-gradient(2px 2px at 86% 68%, ${c.secondary}77, transparent), radial-gradient(1px 1px at 58% 30%, #ffffff55, transparent)`;
    tex.style.backgroundSize = "100% 100%";
  } else {
    tex.style.backgroundImage = "none";
  }

  $("canvas-breadcrumb").style.color = c.primary;
  $("canvas-pill").style.color = c.highlight;
  $("canvas-pill").style.borderColor = c.highlight;
  $("canvas-pill").style.background = `${c.card_bg}cc`;

  $("canvas-title").style.color = c.primary;
  $("canvas-underline").style.background = c.primary;

  $("canvas-card").style.background = `${c.card_bg}dd`;
  $("canvas-card").style.borderColor = c.secondary;
  $("canvas-card-title").style.color = c.secondary;
  $("canvas-equation").style.color = c.text;

  $("canvas-subtitle").style.display = t.subtitles.enabled ? "block" : "none";
  $("canvas-watermark").style.display = t.branding.show_watermark ? "grid" : "none";
  $("canvas-watermark").textContent = t.branding.watermark_text || "M·H";
  $("canvas-watermark").style.color = c.primary;
  $("canvas-watermark").style.borderColor = c.primary;

  $("topbar-title").textContent = t.branding.channel_name || "Matemática en Historia";
  $("topbar-badge").textContent = t.branding.watermark_text || "M·H";
}

function bindThemeEvents() {
  COLOR_KEYS.forEach((k) => {
    $(`col-${k}`).addEventListener("input", () => {
      readThemeFromControls();
      updateThemePreview();
    });
  });
  ["theme-bg-style", "theme-channel-name", "theme-watermark", "theme-show-watermark", "theme-subs-enabled"].forEach((id) => {
    $(id).addEventListener("input", () => {
      readThemeFromControls();
      updateThemePreview();
    });
    $(id).addEventListener("change", () => {
      readThemeFromControls();
      updateThemePreview();
    });
  });

  $("btn-save-theme").addEventListener("click", async () => {
    readThemeFromControls();
    try {
      const res = await api("/api/theme", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(state.theme),
      });
      state.theme = res.theme;
      showToast("Estética guardada como predeterminada ✨");
    } catch (err) {
      showToast(err.message);
    }
  });
}

// ==================== ESTUDIO DE VOZ (PROPIA + IA) ====================
function renderMyVoicePresets() {
  const grid = $("my-voice-preset-grid");
  if (!grid) return;
  grid.innerHTML = "";
  const activeId = state.voice?.my_voice?.preset || "voz_en_mi_cabeza";
  Object.values(state.myVoicePresets).forEach((p) => {
    const card = document.createElement("div");
    card.className = "preset-card" + (activeId === p.id ? " active" : "");
    card.innerHTML = `
      <div class="preset-name">${p.name}</div>
      <div class="preset-desc">${p.description}</div>
    `;
    card.addEventListener("click", () => {
      state.voice.my_voice = {
        ...(state.voice.my_voice || {}),
        preset: p.id,
        warmth_db: p.warmth_db,
        presence_db: p.presence_db,
        de_ess_db: p.de_ess_db,
        pitch_semitones: p.pitch_semitones,
        noise_reduction: p.noise_reduction,
        trim_silences: p.trim_silences,
      };
      syncMyVoiceControls();
      renderMyVoicePresets();
    });
    grid.appendChild(card);
  });
}

function syncMyVoiceControls() {
  const mv = state.voice?.my_voice || {};
  const w = Number(mv.warmth_db ?? 6.0);
  const pr = Number(mv.presence_db ?? 1.5);
  const de = Number(mv.de_ess_db ?? -3.5);
  const pt = Number(mv.pitch_semitones ?? -0.3);

  $("mv-warmth").value = w;
  $("mv-warmth-lbl").textContent = `${w >= 0 ? "+" : ""}${w.toFixed(1)} dB`;
  $("mv-presence").value = pr;
  $("mv-presence-lbl").textContent = `${pr >= 0 ? "+" : ""}${pr.toFixed(1)} dB`;
  $("mv-deess").value = de;
  $("mv-deess-lbl").textContent = `${de >= 0 ? "+" : ""}${de.toFixed(1)} dB`;
  $("mv-pitch").value = pt;
  $("mv-pitch-lbl").textContent = `${pt >= 0 ? "+" : ""}${pt.toFixed(1)} st`;
  $("mv-denoise").checked = Boolean(mv.noise_reduction ?? true);
  $("mv-trim").checked = Boolean(mv.trim_silences ?? false);
  $("mv-whisper").checked = Boolean(mv.use_whisper ?? true);
}

function readMyVoiceControls() {
  if (!state.voice.my_voice) state.voice.my_voice = {};
  state.voice.my_voice.warmth_db = parseFloat($("mv-warmth").value);
  state.voice.my_voice.presence_db = parseFloat($("mv-presence").value);
  state.voice.my_voice.de_ess_db = parseFloat($("mv-deess").value);
  state.voice.my_voice.pitch_semitones = parseFloat($("mv-pitch").value);
  state.voice.my_voice.noise_reduction = $("mv-denoise").checked;
  state.voice.my_voice.trim_silences = $("mv-trim").checked;
  state.voice.my_voice.use_whisper = $("mv-whisper").checked;
  return state.voice.my_voice;
}

async function startStopMicRecording(buttonEl, idleLabel, onAudioBlob) {
  if (activeRecorder && activeRecorder.state === "recording") {
    activeRecorder.stop();
    clearInterval(recordInterval);
    buttonEl.classList.remove("recording");
    buttonEl.textContent = "⏳ Procesando...";
    return;
  }

  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    showToast("Tu micrófono no pudo abrirse aquí; usa «Subir grabación» (.wav/.mp3).", 4500);
    return;
  }

  try {
    activeStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    recordedChunks = [];
    const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus" : "audio/webm";
    activeRecorder = new MediaRecorder(activeStream, { mimeType: mime });
    activeRecorder.ondataavailable = (e) => {
      if (e.data && e.data.size > 0) recordedChunks.push(e.data);
    };
    activeRecorder.onstop = async () => {
      activeStream.getTracks().forEach((t) => t.stop());
      const blob = new Blob(recordedChunks, { type: "audio/webm" });
      try {
        await onAudioBlob(blob, "grabacion.webm");
      } finally {
        buttonEl.textContent = idleLabel;
      }
    };
    activeRecorder.start();
    let secs = 0;
    buttonEl.classList.add("recording");
    buttonEl.textContent = "⏹️ Detener (0s)";
    recordInterval = setInterval(() => {
      secs += 1;
      buttonEl.textContent = `⏹️ Detener (${secs}s)`;
    }, 1000);
  } catch (err) {
    showToast(`No se pudo acceder al micrófono (${err.message}). Puedes usar «Subir grabación».`, 5000);
    buttonEl.textContent = idleLabel;
  }
}

async function uploadMyVoiceBlob(blobOrFile, filename) {
  const settings = readMyVoiceControls();
  const form = new FormData();
  form.append("file", blobOrFile, filename || blobOrFile.name || "prueba.webm");
  form.append("settings_json", JSON.stringify(settings));
  const res = await api("/api/voice/my-voice/upload", { method: "POST", body: form });
  const t = Date.now();
  $("mv-audio-raw").src = `${res.raw_url}?t=${t}`;
  $("mv-audio-raw").style.display = "block";
  $("mv-raw-empty").style.display = "none";

  $("mv-audio-proc").src = `${res.processed_url}?t=${t}`;
  $("mv-audio-proc").style.display = "block";
  $("mv-proc-empty").style.display = "none";
  $("mv-audio-proc").play().catch(() => {});
  showToast(`¡Listo! Compara A (original) vs B (cálida) · ${res.duration.toFixed(1)} s 🎧`, 3800);
}

function renderVoices() {
  const grid = $("voice-grid");
  grid.innerHTML = "";
  state.voiceCatalog.forEach((v) => {
    const card = document.createElement("div");
    card.className = "voice-card" + (state.voice?.voice_id === v.id ? " active" : "");
    card.innerHTML = `
      <div class="voice-card-header">
        <span class="voice-name">${v.name}</span>
        <span class="voice-region">${v.region}</span>
      </div>
      <div class="voice-gender">${v.gender}</div>
      <div class="voice-note">${v.note}</div>
    `;
    card.addEventListener("click", () => {
      state.voice.voice_id = v.id;
      renderVoices();
    });
    grid.appendChild(card);
  });
}

function syncVoiceControls() {
  if (!state.voice) return;
  const rateNum = parseInt(String(state.voice.rate || "-4%").replace("%", ""), 10) || 0;
  const pitchNum = parseInt(String(state.voice.pitch || "+0Hz").replace("Hz", ""), 10) || 0;
  $("voice-rate").value = rateNum;
  $("voice-rate-label").textContent = `${rateNum >= 0 ? "+" : ""}${rateNum}%`;
  $("voice-pitch").value = pitchNum;
  $("voice-pitch-label").textContent = `${pitchNum >= 0 ? "+" : ""}${pitchNum}Hz`;
  $("voice-provider").value = state.voice.provider || "edge_tts";
  $("el-api-key").value = state.voice.elevenlabs_api_key || "";
  $("el-voice-id").value = state.voice.elevenlabs_voice_id || "";
}

function readVoiceFromControls() {
  const rateNum = parseInt($("voice-rate").value, 10);
  const pitchNum = parseInt($("voice-pitch").value, 10);
  state.voice.rate = `${rateNum >= 0 ? "+" : ""}${rateNum}%`;
  state.voice.pitch = `${pitchNum >= 0 ? "+" : ""}${pitchNum}Hz`;
  state.voice.provider = $("voice-provider").value;
  state.voice.elevenlabs_api_key = $("el-api-key").value.trim();
  state.voice.elevenlabs_voice_id = $("el-voice-id").value.trim();
}

function bindVoiceEvents() {
  // Sliders "Voz en mi cabeza"
  [
    ["mv-warmth", "mv-warmth-lbl", " dB"],
    ["mv-presence", "mv-presence-lbl", " dB"],
    ["mv-deess", "mv-deess-lbl", " dB"],
    ["mv-pitch", "mv-pitch-lbl", " st"],
  ].forEach(([id, lblId, unit]) => {
    $(id).addEventListener("input", () => {
      const val = parseFloat($(id).value);
      $(lblId).textContent = `${val >= 0 ? "+" : ""}${val.toFixed(1)}${unit}`;
    });
  });

  $("btn-my-voice-record").addEventListener("click", () => {
    startStopMicRecording($("btn-my-voice-record"), "🔴 Grabar prueba (micrófono)", uploadMyVoiceBlob);
  });

  $("my-voice-file-input").addEventListener("change", async (ev) => {
    const file = ev.target.files?.[0];
    if (!file) return;
    try {
      await uploadMyVoiceBlob(file, file.name);
    } catch (err) {
      showToast(err.message, 4500);
    } finally {
      ev.target.value = "";
    }
  });

  $("btn-mv-reprocess").addEventListener("click", async () => {
    const btn = $("btn-mv-reprocess");
    btn.disabled = true;
    btn.textContent = "⏳ Procesando...";
    try {
      const settings = readMyVoiceControls();
      const res = await api("/api/voice/my-voice/reprocess", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(settings),
      });
      $("mv-audio-proc").src = `${res.processed_url}?t=${Date.now()}`;
      $("mv-audio-proc").style.display = "block";
      $("mv-proc-empty").style.display = "none";
      $("mv-audio-proc").play().catch(() => {});
      showToast("Filtro aplicado · escucha B para comparar ✨");
    } catch (err) {
      showToast(err.message, 4000);
    } finally {
      btn.disabled = false;
      btn.textContent = "✨ Aplicar filtro y comparar";
    }
  });

  $("btn-mv-save").addEventListener("click", async () => {
    readMyVoiceControls();
    readVoiceFromControls();
    try {
      const res = await api("/api/voice", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(state.voice),
      });
      state.voice = res.voice;
      showToast("Perfil de tu voz guardado como predeterminado 🎤");
    } catch (err) {
      showToast(err.message);
    }
  });

  $("btn-mv-sts").addEventListener("click", async () => {
    readVoiceFromControls();
    await api("/api/voice", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(state.voice),
    });
    const btn = $("btn-mv-sts");
    btn.disabled = true;
    btn.textContent = "⏳ Transformando en ElevenLabs...";
    try {
      const res = await api("/api/voice/my-voice/elevenlabs-sts", { method: "POST" });
      $("mv-sts-box").style.display = "block";
      $("mv-audio-sts").src = `${res.sts_url}?t=${Date.now()}`;
      $("mv-audio-sts").play().catch(() => {});
      showToast("Transformación ElevenLabs lista 🪄");
    } catch (err) {
      showToast(err.message, 4500);
    } finally {
      btn.disabled = false;
      btn.textContent = "🪄 Probar con ElevenLabs Voice Changer";
    }
  });

  $("voice-rate").addEventListener("input", () => {
    const val = parseInt($("voice-rate").value, 10);
    $("voice-rate-label").textContent = `${val >= 0 ? "+" : ""}${val}%`;
  });
  $("voice-pitch").addEventListener("input", () => {
    const val = parseInt($("voice-pitch").value, 10);
    $("voice-pitch-label").textContent = `${val >= 0 ? "+" : ""}${val}Hz`;
  });

  $("btn-test-voice").addEventListener("click", async () => {
    readVoiceFromControls();
    const btn = $("btn-test-voice");
    btn.disabled = true;
    btn.textContent = "⏳ Generando prueba...";
    try {
      const res = await api("/api/voice/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: $("voice-test-text").value,
          provider: state.voice.provider,
          voice_id: state.voice.voice_id,
          rate: state.voice.rate,
          pitch: state.voice.pitch,
          elevenlabs_api_key: state.voice.elevenlabs_api_key,
          elevenlabs_voice_id: state.voice.elevenlabs_voice_id,
        }),
      });
      $("voice-player-wrap").style.display = "block";
      const audio = $("voice-preview-audio");
      audio.src = `${res.audio_url}?t=${Date.now()}`;
      audio.play().catch(() => {});
      showToast(`Prueba lista (${res.duration.toFixed(1)} s)`);
    } catch (err) {
      showToast(err.message, 4000);
    } finally {
      btn.disabled = false;
      btn.textContent = "▶️ Escuchar prueba";
    }
  });

  $("btn-save-voice").addEventListener("click", async () => {
    readVoiceFromControls();
    try {
      const res = await api("/api/voice", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(state.voice),
      });
      state.voice = res.voice;
      showToast("Voz guardada como predeterminada 🎙️");
    } catch (err) {
      showToast(err.message);
    }
  });
}

// ==================== PROYECTOS Y ESCENAS ====================
function renderProjectSelect() {
  const select = $("project-select");
  select.innerHTML = "";
  state.projects.forEach((p) => {
    const opt = document.createElement("option");
    opt.value = p.id;
    opt.textContent = `${p.title} (${p.scene_count} esc.)`;
    if (state.currentProject?.id === p.id) opt.selected = true;
    select.appendChild(opt);
  });
}

function updateScriptCounter() {
  const text = $("scene-script").value.trim();
  const words = text ? text.split(/\s+/).length : 0;
  const estSec = words ? Math.max(2, Math.round((words / 142) * 60)) : 0;
  $("script-counter").textContent = `${words} palabras · ~${formatDuration(estSec)}`;
}

function renderSceneList() {
  const proj = state.currentProject;
  if (!proj) return;
  const list = $("scene-list");
  list.innerHTML = "";

  const totalSec = proj.scenes.reduce((acc, s) => acc + (s.actual_seconds || s.estimated_seconds || 0), 0);
  const renderedCount = proj.scenes.filter((s) => s.has_render).length;
  $("project-stats").textContent = `${proj.scenes.length} escenas (${renderedCount} listas) · ~${formatDuration(totalSec)}`;
  $("final-video-box").style.display = proj.has_final_video ? "block" : "none";

  proj.scenes.forEach((scene, idx) => {
    const item = document.createElement("div");
    item.className = "scene-item" + (scene.id === state.currentSceneId ? " active" : "");
    const dur = scene.actual_seconds ? `${scene.actual_seconds.toFixed(0)}s` : `~${scene.estimated_seconds}s`;
    item.innerHTML = `
      <div class="scene-item-top">
        <span class="badge badge-${scene.type}">${scene.type}</span>
        <div class="scene-order-btns">
          <button class="icon-mini" data-move="up" title="Subir">▲</button>
          <button class="icon-mini" data-move="down" title="Bajar">▼</button>
        </div>
      </div>
      <div class="scene-item-title">${idx + 1}. ${scene.title}</div>
      <div class="scene-item-meta">
        <span><span class="status-dot status-${scene.status}"></span>${scene.status.replaceAll("_", " ")}</span>
        <span>${scene.has_render ? "🎬 " : ""}${dur}</span>
      </div>
    `;
    item.addEventListener("click", (ev) => {
      if (ev.target.dataset.move) return;
      state.currentSceneId = scene.id;
      renderSceneList();
      renderActiveScene();
    });
    item.querySelectorAll("[data-move]").forEach((btn) => {
      btn.addEventListener("click", async (ev) => {
        ev.stopPropagation();
        const dir = btn.dataset.move === "up" ? -1 : 1;
        const target = idx + dir;
        if (target < 0 || target >= proj.scenes.length) return;
        const ids = proj.scenes.map((s) => s.id);
        [ids[idx], ids[target]] = [ids[target], ids[idx]];
        const res = await api(`/api/projects/${proj.id}/reorder`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ scene_ids: ids }),
        });
        state.currentProject = res.project;
        renderSceneList();
      });
    });
    list.appendChild(item);
  });
}

function renderActiveScene() {
  const proj = state.currentProject;
  const scene = proj?.scenes.find((s) => s.id === state.currentSceneId);
  if (!scene) {
    $("scene-empty").style.display = "block";
    $("scene-form").style.display = "none";
    return;
  }
  $("scene-empty").style.display = "none";
  $("scene-form").style.display = "block";

  $("scene-title").value = scene.title || "";
  $("scene-type").value = scene.type || "escena";
  $("scene-breadcrumb").value = scene.breadcrumb || "";
  $("scene-status").value = scene.status || "borrador";
  $("scene-script").value = scene.script || "";
  $("scene-visual").value = scene.visual_direction || "";
  $("scene-notes").value = scene.notes || "";
  updateScriptCounter();

  // Video preview
  const videoEl = $("scene-video-player");
  const placeholder = $("scene-video-placeholder");
  if (scene.has_render && scene.video_url) {
    placeholder.style.display = "none";
    videoEl.style.display = "block";
    videoEl.src = `${scene.video_url}?t=${Date.now()}`;
  } else {
    videoEl.pause();
    videoEl.removeAttribute("src");
    videoEl.style.display = "none";
    placeholder.style.display = "block";
  }

  // Audio preview
  const audioEl = $("scene-audio-player");
  if (scene.has_audio && scene.audio_url) {
    audioEl.style.display = "block";
    audioEl.src = `${scene.audio_url}?t=${Date.now()}`;
    $("scene-audio-empty").style.display = "none";
    $("scene-audio-duration").textContent = scene.actual_seconds ? `${scene.actual_seconds.toFixed(1)} s` : "Generado";
  } else {
    audioEl.pause();
    audioEl.removeAttribute("src");
    audioEl.style.display = "none";
    $("scene-audio-empty").style.display = "block";
    $("scene-audio-duration").textContent = "Sin generar";
  }

  $("btn-rerender-scene").style.display = scene.has_code ? "inline-flex" : "none";
}

async function saveCurrentScene(silent = false) {
  if (!state.currentProject || !state.currentSceneId) return;
  const payload = {
    title: $("scene-title").value.trim() || "Escena sin título",
    type: $("scene-type").value,
    breadcrumb: $("scene-breadcrumb").value.trim(),
    status: $("scene-status").value,
    script: $("scene-script").value,
    visual_direction: $("scene-visual").value,
    notes: $("scene-notes").value,
  };
  const res = await api(`/api/projects/${state.currentProject.id}/scenes/${state.currentSceneId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  state.currentProject = res.project;
  renderSceneList();
  if (!silent) showToast("Escena guardada 💾");
}

async function loadProjectById(projectId) {
  const res = await api(`/api/projects/${projectId}`);
  state.currentProject = res.project;
  state.currentSceneId = res.project.scenes[0]?.id || null;
  renderProjectSelect();
  renderSceneList();
  renderActiveScene();
}

function bindSceneEvents() {
  $("scene-script").addEventListener("input", updateScriptCounter);

  $("project-select").addEventListener("change", (ev) => {
    loadProjectById(ev.target.value);
  });

  $("btn-new-project").addEventListener("click", async () => {
    const title = prompt("Nombre del nuevo video (ej: Los Números Enteros):");
    if (!title || !title.trim()) return;
    const res = await api("/api/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: title.trim() }),
    });
    const listRes = await api("/api/projects");
    state.projects = listRes.projects;
    state.currentProject = res.project;
    state.currentSceneId = res.project.scenes[0]?.id || null;
    renderProjectSelect();
    renderSceneList();
    renderActiveScene();
    showToast(`Video «${res.project.title}» creado`);
  });

  $("import-doc-input").addEventListener("change", async (ev) => {
    const file = ev.target.files?.[0];
    if (!file || !state.currentProject) return;
    const form = new FormData();
    form.append("file", file);
    try {
      const res = await api(`/api/projects/${state.currentProject.id}/import`, {
        method: "POST",
        body: form,
      });
      state.currentProject = res.project;
      state.currentSceneId = res.project.scenes[res.project.scenes.length - 1]?.id || null;
      renderSceneList();
      renderActiveScene();
      showToast(`Documento «${file.name}» importado en escenas 📄`);
    } catch (err) {
      showToast(err.message, 4000);
    } finally {
      ev.target.value = "";
    }
  });

  async function handleAddScene(type) {
    if (!state.currentProject) return;
    const defaults = {
      escena: `Escena ${state.currentProject.scenes.length + 1}`,
      intro: "Sello de inicio (Intro)",
      capitulo: "Portada de capítulo",
      outro: "Cierre y agradecimientos",
    };
    const res = await api(`/api/projects/${state.currentProject.id}/scenes`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: defaults[type] || "Nueva escena", type }),
    });
    state.currentProject = res.project;
    state.currentSceneId = res.project.scenes[res.project.scenes.length - 1]?.id || null;
    renderSceneList();
    renderActiveScene();
    showToast("Escena agregada");
  }

  $("btn-add-scene").addEventListener("click", () => handleAddScene("escena"));
  document.querySelectorAll("[data-add-type]").forEach((btn) => {
    btn.addEventListener("click", () => handleAddScene(btn.dataset.addType));
  });

  $("btn-save-scene").addEventListener("click", () => saveCurrentScene(false));

  async function uploadSceneVoiceBlob(blobOrFile, filename) {
    if (!state.currentProject || !state.currentSceneId) return;
    await saveCurrentScene(true);
    const form = new FormData();
    form.append("file", blobOrFile, filename || blobOrFile.name || "escena.webm");
    showToast("Procesando tu voz cálida y sincronizando tiempos...", 3500);
    const res = await api(
      `/api/projects/${state.currentProject.id}/scenes/${state.currentSceneId}/voice-upload`,
      { method: "POST", body: form }
    );
    state.currentProject = res.project;
    renderSceneList();
    renderActiveScene();
    $("scene-audio-player").play().catch(() => {});
    showToast(
      `Tu voz lista (${res.voice_info.duration.toFixed(1)} s · sync ${res.voice_info.alignment_method}) 🎤`,
      4000
    );
  }

  $("btn-record-scene-voice").addEventListener("click", () => {
    startStopMicRecording($("btn-record-scene-voice"), "🎤 Grabar mi voz", uploadSceneVoiceBlob);
  });

  $("upload-scene-voice-input").addEventListener("change", async (ev) => {
    const file = ev.target.files?.[0];
    if (!file) return;
    try {
      await uploadSceneVoiceBlob(file, file.name);
    } catch (err) {
      showToast(err.message, 4500);
    } finally {
      ev.target.value = "";
    }
  });

  $("btn-gen-scene-voice").addEventListener("click", async () => {
    if (!state.currentProject || !state.currentSceneId) return;
    const btn = $("btn-gen-scene-voice");
    btn.disabled = true;
    btn.textContent = "⏳ Generando voz...";
    try {
      await saveCurrentScene(true);
      const res = await api(`/api/projects/${state.currentProject.id}/scenes/${state.currentSceneId}/voice`, {
        method: "POST",
      });
      state.currentProject = res.project;
      renderSceneList();
      renderActiveScene();
      $("scene-audio-player").play().catch(() => {});
      showToast(`Voz lista (${res.voice_info.duration.toFixed(1)} s) 🎙️`);
    } catch (err) {
      showToast(err.message, 4000);
    } finally {
      btn.disabled = false;
      btn.textContent = "🤖 Voz IA";
    }
  });

  $("btn-rerender-scene").addEventListener("click", async () => {
    if (!state.currentProject || !state.currentSceneId) return;
    const btn = $("btn-rerender-scene");
    btn.disabled = true;
    btn.textContent = "⏳ Renderizando Manim...";
    try {
      await saveCurrentScene(true);
      const res = await api(`/api/projects/${state.currentProject.id}/scenes/${state.currentSceneId}/render`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ quality: "m", regenerate_voice: true }),
      });
      state.currentProject = res.project;
      renderSceneList();
      renderActiveScene();
      showToast("Escena re-renderizada con tu estética y voz actuales ✨", 3500);
    } catch (err) {
      showToast(err.message, 5000);
    } finally {
      btn.disabled = false;
      btn.textContent = "✨ Re-renderizar con estética/voz actual";
    }
  });

  $("btn-delete-scene").addEventListener("click", async () => {
    if (!state.currentProject || !state.currentSceneId) return;
    if (!confirm("¿Eliminar esta escena del proyecto?")) return;
    const res = await api(`/api/projects/${state.currentProject.id}/scenes/${state.currentSceneId}`, {
      method: "DELETE",
    });
    state.currentProject = res.project;
    state.currentSceneId = res.project.scenes[0]?.id || null;
    renderSceneList();
    renderActiveScene();
    showToast("Escena eliminada");
  });

  $("btn-assemble").addEventListener("click", async () => {
    if (!state.currentProject) return;
    const btn = $("btn-assemble");
    btn.disabled = true;
    btn.textContent = "⏳ Ensamblando...";
    try {
      const res = await api(`/api/projects/${state.currentProject.id}/assemble`, { method: "POST" });
      state.currentProject = res.project;
      renderSceneList();
      openFinalModal();
      showToast(`Video completo ensamblado (${formatDuration(res.result.total_duration)}) 🎞️`, 3500);
    } catch (err) {
      showToast(err.message, 4500);
    } finally {
      btn.disabled = false;
      btn.textContent = "🎞️ Ensamblar video completo";
    }
  });

  $("btn-open-final-modal").addEventListener("click", openFinalModal);
  $("btn-close-final-modal").addEventListener("click", () => {
    $("final-video-player").pause();
    $("final-modal").style.display = "none";
  });

  // Atajo Ctrl+S
  window.addEventListener("keydown", (ev) => {
    if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "s") {
      ev.preventDefault();
      if ($("tab-scenes").classList.contains("active")) saveCurrentScene(false);
    }
  });
}

function openFinalModal() {
  const proj = state.currentProject;
  if (!proj?.final_video_url) return;
  $("final-video-player").src = `${proj.final_video_url}?t=${Date.now()}`;
  $("final-chapters-text").value = proj.chapters_text || "";
  $("final-modal").style.display = "grid";
}

// ==================== INIT ====================
async function init() {
  try {
    const [themeRes, voiceRes, projectsRes] = await Promise.all([
      api("/api/theme"),
      api("/api/voice"),
      api("/api/projects"),
    ]);

    state.theme = themeRes.theme;
    state.presets = themeRes.presets;
    renderPresets();
    syncThemeControls();
    updateThemePreview();
    bindThemeEvents();

    state.voice = voiceRes.voice;
    state.voiceCatalog = voiceRes.catalog;
    state.myVoicePresets = voiceRes.my_voice_presets || {};
    renderMyVoicePresets();
    syncMyVoiceControls();
    if (voiceRes.has_raw_sample && voiceRes.raw_sample_url) {
      $("mv-audio-raw").src = voiceRes.raw_sample_url;
      $("mv-audio-raw").style.display = "block";
      $("mv-raw-empty").style.display = "none";
    }
    if (voiceRes.processed_sample_url) {
      $("mv-audio-proc").src = voiceRes.processed_sample_url;
      $("mv-audio-proc").style.display = "block";
      $("mv-proc-empty").style.display = "none";
    }
    renderVoices();
    syncVoiceControls();
    bindVoiceEvents();

    state.projects = projectsRes.projects;
    bindSceneEvents();

    if (state.projects.length > 0) {
      await loadProjectById(state.projects[0].id);
    }
  } catch (err) {
    showToast(`Error al iniciar: ${err.message}`, 5000);
  }
}

init();

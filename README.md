# Estudio de Videos Educativos · Matemática en Historia

Plataforma de escritorio y motor modular en **Python + Manim Community + Voz Natural + FFmpeg** diseñado para producir videos educativos largos (15–20+ minutos) a partir de escenas pequeñas, narradas como una historia.

## Cómo abrir la App de Escritorio
Haz doble clic en **`Abrir_Estudio.bat`** o ejecuta desde la terminal:

```powershell
python -m studio.desktop
```

## Cómo trabajamos juntos
1. **Estética (Tu Sello):** Elige una propuesta en gama morada o personaliza tus colores, fondo, marca de agua y subtítulos. Queda guardado en `config/theme.json` y todas las escenas de Manim lo heredan automáticamente.
2. **Estudio de Voz:** Escucha y elige tu voz natural en español (voces neuronales gratuitas incluidas + soporte listo para ElevenLabs). Queda guardado en `config/voice.json`.
3. **Guion y Escenas:** Crea tu video, divide la historia en escenas pequeñas (incluyendo Intro, Capítulos, Escenas y Outro), escribe el **guion** y la **dirección visual** (qué aparece en pantalla y en qué orden), y agrega notas si quieres pulir el texto.
4. **Producción con Antigravity:** Pídele a Antigravity que produzca o ajuste cualquier escena. El video renderizado aparece inmediatamente en la app para que lo revises.
5. **Ensamblaje final:** Pulsa **Ensamblar video completo** para unir todas las escenas en un MP4 1080p con capítulos listos para YouTube.

## Comandos útiles del motor
Renderizar una escena individual desde terminal:
```powershell
python -m engine.render_scene 01_piloto_45s s01_origen_numeros -q h
```

# Paint Explainer — Todos los Sesgos Cognitivos (16:9)

Video animado en formato **16:9 (1920×1080, 30 fps)** estilo *The Paint Explainer*, con voz narrada en español, subtítulos sincronizados, efectos de sonido, infografías animadas y miniaturas para YouTube.

## Archivos principales
- `script.json` — Guion completo (intro + 14 sesgos cognitivos + outro).
- `generate_audio.py` — Síntesis de voz en español (`edge-tts`), subtítulos sincronizados, SFX y música lo-fi de fondo.
- `prepare_images.py` — Preparación de las 16 ilustraciones en `assets/images/`.
- `render_video_v3.py` — Motor de renderizado final (papel cálido texturizado, pizarra oscura mate, 96 cambios visuales).
- `make_thumbnails.py` — Generador de miniaturas 16:9 (`1280×720`) para YouTube.
- `output/Todos_Los_Sesgos_Cognitivos_v3_Estudio_16x9.mp4` — Video final listo para publicar.
- `output/Miniatura_A_Te_Miente_16x9.png` / `output/Miniatura_B_Cerebro_16x9.png` — Miniaturas A/B.

## Cómo regenerar
```powershell
py generate_audio.py
py render_video_v3.py
py make_thumbnails.py
```

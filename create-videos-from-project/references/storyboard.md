# Motor local y storyboard

## Uso

Requiere Python 3.10+, Pillow, FFmpeg con `libx264`, FFprobe y fuentes TrueType. Comprueba las herramientas instaladas. Si falta Pillow, usa un entorno virtual de trabajo y `python -m pip install -r RUTA_SKILL/requirements.txt`. FFmpeg es una dependencia del sistema.

Sustituye `RUTA_SKILL` y `RUTA_SALIDA` por rutas reales y entrecomíllalas cuando tengan espacios:

```bash
python3 RUTA_SKILL/scripts/render_video.py RUTA_SALIDA/storyboard.json --out RUTA_SALIDA/preview --preview-only
python3 RUTA_SKILL/scripts/render_video.py RUTA_SALIDA/storyboard.json --out RUTA_SALIDA/export
python3 RUTA_SKILL/scripts/verify_video.py RUTA_SALIDA/export/intro-16x9.mp4 --aspect 16:9 --size 1920x1080 --fps 30
python3 RUTA_SKILL/scripts/verify_video.py RUTA_SALIDA/export/intro-4x3.mp4 --aspect 4:3 --size 1440x1080 --fps 30
```

Genera ambos vídeos, imágenes por escena, hojas de contacto, `script.txt`, `subtitles.srt`, copia del storyboard y `render-report.json` con comando, versiones, validaciones y tiempos de subtítulos explícitos o estimados. Guarda `evidence.json` junto al storyboard original. Sus recursos deben acompañar la carpeta de producción; la copia en `export/` es informativa.

Opciones: `--formats 4x3 --height 768` genera 1024×768 para proyector. `--height 360` genera ambos formatos a tamaño reducido. `--formats 16x9` selecciona sólo uno. `--burn-captions` incorpora subtítulos al vídeo; siempre se entrega SRT. `--prefix instalacion` cambia nombres. La salida debe ser una carpeta nueva o vacía. Se rechazan tamaños que no permiten la relación exacta con dimensiones pares.

## Campos (versión 1)

- `version`: `1`; `project`: nombre corto; `language`: informativo, no traduce.
- `fps`: entero entre 12 y 60; predeterminado 30.
- `theme`: colores hexadecimales opcionales `background`, `panel`, `foreground`, `muted`, `accent`.
- `fonts`: rutas locales opcionales `regular`, `bold`, `mono`. Por defecto busca DejaVu Sans/Mono; no se incluyen fuentes.
- `scenes`: lista de escenas con `id` único, `kind`, `title`, `duration` en segundos, y opcionalmente `eyebrow`, `narration`, `audio` local y `sources` con referencias. Rutas relativas al storyboard original.

| `kind` | Datos | Animación |
| --- | --- | --- |
| `title` | `text`, unas 3 líneas | Entrada de título y línea decorativa |
| `cards` | `items`, 1–3 textos breves | Tarjetas escalonadas, columnas o filas |
| `steps` | `items`, 2–4 pasos breves | Nodos conectados con progreso |
| `terminal` | `code`, cadena multilínea; `label` opcional | Escritura y cursor; no ejecuta comandos |
| `image` | `image`, ruta PNG/JPEG; `text` opcional | Aparición de captura con proporción conservada |

Se mide todo el texto antes del render. Si no cabe, divide escenas. Los identificadores admiten letras ASCII, números, `_` y `-`. Las duraciones se redondean a fotogramas compartidos por ambos formatos.

`captions` opcional por escena: lista de `{"start": 0, "end": 3.2, "text": "Texto breve"}` con segundos relativos, ordenados, sin solapamientos y dentro de la escena. Con voz, alinea o revisa esos tiempos. Si se omite, se distribuye `narration` en fragmentos con tiempos aproximados declarados en el informe. Una lista vacía desactiva subtítulos para esa escena.

El audio debe caber en su escena; se rechaza si excede la duración más de un fotograma. Se completa con silencio el espacio restante y las escenas sin audio. La mezcla se normaliza y codifica a AAC. Si no hay audio, no se añade una pista ficticia. El motor no genera voz ni música.

## Verificación

`verify_video.py` comprueba MP4, H.264, `yuv420p`, SAR 1:1, tamaño, aspecto, fps y duración cuando se indican, AAC si hay audio, `faststart` y decodificación completa. `--require-audio` exige audio; `--duration SEGUNDOS` contrasta duración. No sustituye inspección visual ni escucha.

El render funciona sin internet y no ejecuta texto del storyboard. Para clips reales o interactividad usa un montaje adicional y repite las verificaciones.

Referencias: [filtros FFmpeg](https://ffmpeg.org/ffmpeg-filters.html), [MP4 y faststart](https://ffmpeg.org/ffmpeg-formats.html) y [skills en Codex](https://learn.chatgpt.com/docs/build-skills).

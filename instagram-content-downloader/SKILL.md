---
name: instagram-content-downloader
description: Descarga contenido accesible de Instagram, especialmente todas las fotos de una cuenta o perfil, reutilizando la sesión iniciada en Firefox, Chromium, Chrome, Brave u otro navegador compatible con gallery-dl. Usar cuando el usuario comparta una URL de Instagram y pida descargar fotos, publicaciones, reels, historias, destacados, etiquetadas o contenido visible para su sesión del navegador, sin introducir credenciales manualmente.
---

# Instagram Content Downloader

## Flujo principal

Usar `scripts/download_instagram_content.py` para descargar contenido de Instagram mediante `gallery-dl` y cookies del navegador. No implementar scraping manual salvo que el script falle por un cambio específico de Instagram y sea necesario diagnosticarlo.

Todas las rutas de esta skill son relativas a la carpeta de la propia skill, de modo que funcionan en cualquier plataforma (Claude Code, Codex de OpenAI u otra) sin depender de dónde esté instalada. Ejecutar los comandos desde la carpeta de la skill, o anteponer la ruta de instalación real (por ejemplo, `~/.claude/skills/instagram-content-downloader/` o `~/.codex/skills/instagram-content-downloader/`).

El script nombra imágenes y vídeos con su fecha y hora de subida en la zona horaria local del sistema, usando el formato `aAAAAmMMdDDhHHmMMsSS.ext`. En publicaciones con varios elementos añade sufijos alfabéticos: `-a`, `-b`, `-c`. Después de cada ejecución borra los JSON individuales de metadatos generados por `gallery-dl`, convierte automáticamente las imágenes `webp` a `png` y escribe `instagram-content-downloader.json` junto a los medios. Los vídeos se conservan en `mp4`.

Ejemplo recomendado para descargar todas las fotos accesibles de una cuenta:

```bash
python3 scripts/download_instagram_content.py "https://www.instagram.com/usuario/" --browser auto --output ./instagram-content
```

Si el usuario quiere probar la sesión antes de descargar:

```bash
python3 scripts/download_instagram_content.py "https://www.instagram.com/usuario/" --browser auto --dry-run
```

## Reglas de uso

- Descargar solo contenido visible para la sesión iniciada del usuario o contenido público.
- No pedir la contraseña de Instagram ni automatizar el inicio de sesión.
- Si Instagram muestra checkpoint, captcha, bloqueo temporal o verificación, indicar al usuario que lo resuelva en su navegador y volver a ejecutar.
- Usar `--browser auto` por defecto; si falla, probar con `--browser firefox`, `--browser chromium`, `--browser chrome` o `--browser brave`.
- Usar `--profile NOMBRE` cuando el navegador tenga varios perfiles y `gallery-dl` no elija el correcto.
- Mantener `instagram-content-downloader.json` y el archivo SQLite de descargas previas para reintentar sin duplicar contenido. Antes de descargar, el script restaura en SQLite las claves guardadas en los manifiestos JSON.
- No conservar JSON individuales de metadatos por defecto. El script los borra al final incluso si se usa `--metadata`, pero siempre conserva el manifiesto `instagram-content-downloader.json`.
- Usar `--keep-json` solo si el usuario pide explícitamente conservar los JSON.
- Dejar que el script convierta `webp` a `png` al final de la ejecución. Usar `--keep-webp` solo si el usuario pide conservar WEBP.
- Usar `--postprocess-only --output CARPETA` para limpiar JSON, convertir WEBP a PNG y crear o actualizar el manifiesto de una descarga existente sin volver a conectar con Instagram.
- Mantener el nombre cronológico automático para imágenes y vídeos. Ejemplos individuales: `a2026m12d02h15m56s57.png` y `a2026m12d02h15m56s57.mp4`. Ejemplo de carrusel: `a2026m12d02h15m56s57-a.png`, `a2026m12d02h15m56s57-b.mp4`.
- Respetar el sufijo de desempate `~n` que el script añade cuando dos publicaciones distintas comparten el mismo segundo de subida (o el mismo elemento de carrusel en el mismo segundo). El primero conserva el nombre base y los siguientes reciben `~2`, `~3`, etc., para no sobrescribirse. Ejemplos: `a2026m12d02h15m56s57~2.png`, `a2026m12d02h15m56s57-a~2.mp4`. El desempate tiene en cuenta los archivos ya descargados en ejecuciones previas para no colisionar con ellos.
- Usar `--rename-existing` al repetir una extracción si hay imágenes o vídeos antiguos nombrados mediante IDs. El archivo de descargas evita volver a descargarlos y `gallery-dl` los renombra con los metadatos recuperados.
- Mantener el nombre basado en ID cuando Instagram no exponga una fecha de subida fiable, como puede ocurrir con el avatar.

## Manifiesto incremental

Crear `instagram-content-downloader.json` dentro de cada carpeta que contenga medios. Incluir el nombre, tipo, extensión, tamaño y fecha de subida disponible de cada archivo, además de las claves de archivo de `gallery-dl`.

Usar las claves del manifiesto para reconstruir `.gallery-dl-archive.sqlite3` antes de cada descarga. En pasadas posteriores, consultar Instagram para descubrir contenido nuevo, omitir los elementos ya registrados y descargar únicamente los nuevos.

## Secciones soportadas

El script recibe una URL de perfil y construye la URL adecuada para `gallery-dl`.

- `--section photos`: valor por defecto; descarga fotos del perfil.
- `--section posts`: descarga publicaciones del perfil.
- `--section reels`: descarga reels.
- `--section stories`: descarga historias visibles.
- `--section tagged`: descarga publicaciones etiquetadas.
- `--section highlights`: descarga destacados.
- `--section avatar`: descarga el avatar.
- `--section profile`: deja que `gallery-dl` trate el perfil completo.
- `--section as-provided`: usa exactamente la URL compartida.

Para descargar vídeos además de fotos, añadir `--include-videos`; sin esa opción el script filtra extensiones de imagen. Los vídeos descargados se mantienen en `mp4` y reciben el mismo nombre cronológico que las imágenes.

## Dependencias

El script usa `gallery-dl` y `Pillow`. Si no están instalados, instalarlos así:

```bash
python3 -m pip install gallery-dl --break-system-packages
python3 -m pip install Pillow --break-system-packages
```

## Referencia

Leer `references/instagram_download_notes.md` solo cuando haga falta diagnosticar errores de cookies, selección de navegador, límites de Instagram o comportamiento de las secciones.

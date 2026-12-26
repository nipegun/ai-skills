# ai-skills

This README is also available in:\
[en-GB](README.en-GB.md), [en-US](../README.md), [es-AR](README.es-AR.md), es-ES

## Qué es

Mi conjunto de skills originales para el día a día. O quizá no...

Una colección de skills reutilizables para agentes de IA, compatibles con Claude Code, OpenAI Codex, OpenCode y Google Antigravity. Cada skill vive en su propia carpeta con una especificación `SKILL.md` y una definición `agents/openai.yaml`.

## Skills

- **[create-videos-from-project](../create-videos-from-project/)**: Genera vídeos animados explicativos a partir de un repositorio o carpeta de software mostrando qué hace el proyecto, cómo instalarlo y cómo usarlo, en composiciones 16:9 y 4:3 con guion, subtítulos y fuentes editables.
- **[flickr-album-downloader](../flickr-album-downloader/)**: Descarga todas las fotos de un álbum de Flickr a la máxima resolución disponible mediante un envoltorio de `gallery-dl`, sin dejar archivos auxiliares JSON, registros ni historiales.
- **[generate-futbol-streaming-links](../generate-futbol-streaming-links/)**: Captura enlaces de retransmisión de fútbol en directo desde `futbol-libres.su` y genera lanzadores ejecutables en Bash con prefijo `SinDRM-` (renueva el flujo y lo abre en VLC) o `DRM-` (abre el reproductor web original con reproducción automática en un navegador compatible con DRM).
- **[govern-stats-search-ar](../govern-stats-search-ar/)**: Busca, consulta y verifica estadísticas oficiales, series temporales, cuadros, informes y metodologías del INDEC de Argentina (`indec.gob.ar`), citando el período de referencia, la cobertura y la fuente primaria.
- **[govern-stats-search-es](../govern-stats-search-es/)**: Busca, consulta y verifica estadísticas oficiales, series, tablas, notas de prensa y metodologías del INE de España (`ine.es` e INEbase), citando el período exacto, el ámbito territorial y la fuente oficial.
- **[instagram-content-downloader](../instagram-content-downloader/)**: Descarga contenido accesible de Instagram (fotos, publicaciones, reels, historias, destacados y etiquetados) mediante `gallery-dl`, reutilizando la sesión ya iniciada en el navegador sin introducir credenciales manualmente.
- **[linux-filesystem-replicator-local](../linux-filesystem-replicator-local/)**: Replica una instalación o carpeta local de Linux en otro sistema de archivos o directorio montado localmente con `rsync`, conservando los metadatos de Unix y omitiendo rutas volátiles de ejecución al clonar una raíz del sistema.
- **[linux-filesystem-replicator-remote](../linux-filesystem-replicator-remote/)**: Descubre las particiones montadas en un sistema Linux remoto por SSH y replica cada partición con `rsync` en carpetas locales independientes (como `PartRoot`, `PartEFI`, `PartHome` y `PartVar`), conservando los metadatos de Unix y excluyendo datos de ejecución.
- **[local-hardware-debian-kernel-compiler](../local-hardware-debian-kernel-compiler/)**: Compila paquetes `.deb` mínimos del kernel de Debian a medida del hardware local (modo normal o `PREEMPT_RT`) a partir de fuentes verificadas con GPG desde `kernel.org`, eligiendo la versión estable más reciente compatible con todos los módulos estables requeridos y eliminando opciones de Kconfig innecesarias.
- **[modem-quectel-em061kgl-doctor](../modem-quectel-em061kgl-doctor/)**: Diagnostica y recupera el módem LTE Quectel EM061K-GL (especialmente en Debian y portátiles Lenovo ThinkPad), abarcando composición USB (`RmNet`/QMI o MBIM), recuperación por DTR, estado de radio de bajo consumo, SIM, desbloqueo FCC/DPR y auditoría de firmware OEM/EDL.
- **[pdf-book-to-latex](../pdf-book-to-latex/)**: Convierte libros en PDF (con texto incrustado, contenido mixto o páginas escaneadas mediante OCR con Tesseract) en documentos LaTeX (`.tex`) fieles, estructurados y compilables, nombrados según año de publicación, título y autor, conservando capítulos, tablas, figuras, fórmulas y bloques de código.
- **[pdf-book-to-markdown](../pdf-book-to-markdown/)**: Convierte libros en PDF (con texto incrustado, contenido mixto o páginas escaneadas mediante OCR con Tesseract) en documentos Markdown (`.md`) fieles al original, nombrados según año de publicación, título y autor, conservando el orden de lectura, capítulos, notas, tablas, figuras y bloques de código.
- **[tryhackme-rooms-to-satisfy-job-offer](../tryhackme-rooms-to-satisfy-job-offer/)**: Empareja los requisitos de una oferta de trabajo de ciberseguridad con salas y módulos relevantes de TryHackMe —usando por defecto los catálogos incluidos o una actualización autenticada en vivo— y genera un informe HTML autocontenido con el plan de formación.
- **[web-frontend-designer](../web-frontend-designer/)**: Diseña, implementa, rediseña y audita interfaces web accesibles y adaptables: páginas de aterrizaje, tiendas, porfolios, paneles, formularios, sistemas visuales, tipografía, paletas de color, variables CSS, interacciones y revisiones de UI/UX.
- **[web-frontend-designer-material-3](../web-frontend-designer-material-3/)**: Construye interfaces web accesibles y adaptables utilizando los Material Web Components oficiales de Google (`@material/web`), Material Symbols y el sistema de tokens CSS de Material Design 3 (`--md-sys-*`).
- **[web-frontend-designer-parrot](../web-frontend-designer-parrot/)**: Diseña interfaces web y páginas de descarga con la estética de Parrot Security OS (`parrotsec.org`), con degradados violeta oscuro, acentos cian/turquesa (`#00FFF0`), superficies translúcidas violáceas, rejilla de puntos y tipografía Inter.
- **[web-frontend-designer-saas-dark](../web-frontend-designer-saas-dark/)**: Construye paneles SaaS en modo oscuro, plataformas de analítica e interfaces fintech (HTML/CSS/JS o React) con estética glassmorphism, degradados púrpura-azul, navegación lateral, gráficos y tarjetas de KPI.
- **[whisper-tts-transcript-audio](../whisper-tts-transcript-audio/)**: Transcribe archivos o carpetas de audio locales a `.txt` y subtítulos `.srt` con `whisper.cpp` (`large-v3`), CUDA y Silero VAD, conservando la mezcla de español de España, español de Argentina e inglés estadounidense y revisando repeticiones o segmentos omitidos.
- **[youtube-video-downloader-loop](../youtube-video-downloader-loop/)**: Descarga un vídeo de YouTube o las subidas de un canal a la máxima resolución disponible, exporta el audio completo en MP3 CBR a 192 kb/s y genera un bucle MP4 sin sonido cuando detecta una repetición visual.
- **[yts-scifi-parser](../yts-scifi-parser/)**: Consulta el catálogo y la API de YTS para buscar, filtrar y ordenar películas de ciencia ficción (u otros géneros), obtener fichas y enlaces torrent/magnet (incluidas ediciones Blu-ray) y comparar el catálogo con carpetas locales para detectar qué títulos faltan.

## Instalación

Copia o enlaza simbólicamente la carpeta de la skill deseada (o todas) en el directorio de skills de tu agente:

### Global (todos los proyectos)

```bash
# Claude Code
mkdir -p ~/.claude/skills && cp -r <carpeta-de-la-skill> ~/.claude/skills/

# OpenAI Codex
mkdir -p ~/.codex/skills && cp -r <carpeta-de-la-skill> ~/.codex/skills/

# OpenCode
mkdir -p ~/.config/opencode/skills && cp -r <carpeta-de-la-skill> ~/.config/opencode/skills/

# Google Antigravity
mkdir -p ~/.gemini/config/skills && cp -r <carpeta-de-la-skill> ~/.gemini/config/skills/
```

### Por proyecto (en la raíz de un repositorio)

```bash
# Claude Code
mkdir -p .claude/skills && cp -r /ruta/a/<carpeta-de-la-skill> .claude/skills/

# OpenAI Codex / Google Antigravity
mkdir -p .agents/skills && cp -r /ruta/a/<carpeta-de-la-skill> .agents/skills/

# OpenCode
mkdir -p .opencode/skills && cp -r /ruta/a/<carpeta-de-la-skill> .opencode/skills/
```

## Patrocina este proyecto

Apoya el desarrollo mediante [GitHub Sponsors](https://github.com/sponsors/nipegun).

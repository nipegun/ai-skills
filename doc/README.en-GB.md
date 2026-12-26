# ai-skills

This README is also available in:\
en-GB, [en-US](../README.md), [es-AR](README.es-AR.md), [es-ES](README.es-ES.md)

## What is it

My set of original skills for everyday use. Or maybe not...

A collection of reusable AI agent skills compatible with Claude Code, OpenAI Codex, OpenCode, and Google Antigravity. Each skill lives in its own folder with a `SKILL.md` specification and an `agents/openai.yaml` definition.

## Skills

- **[create-videos-from-project](../create-videos-from-project/)**: Generates animated explainer videos from a software repository or folder covering what the project does, how to install it, and how to use it, outputting 16:9 and 4:3 compositions with script, subtitles, and editable sources.
- **[flickr-album-downloader](../flickr-album-downloader/)**: Downloads all photos from a Flickr album URL at the highest available resolution using a `gallery-dl` wrapper, without leaving JSON, log, or archive sidecar files.
- **[generate-futbol-streaming-links](../generate-futbol-streaming-links/)**: Captures live football streaming links from `futbol-libres.su` and creates executable Bash launchers prefixed with `SinDRM-` (renews the stream and opens VLC) or `DRM-` (opens the web player with autoplay in a DRM-capable browser).
- **[govern-stats-search-ar](../govern-stats-search-ar/)**: Searches, queries, and verifies official statistics, time series, tables, reports, and methodologies from Argentina's INDEC (`indec.gob.ar`), citing the reference period, coverage, and primary source.
- **[govern-stats-search-es](../govern-stats-search-es/)**: Searches, queries, and verifies official statistics, series, tables, press releases, and methodologies from Spain's INE (`ine.es` and INEbase), citing the exact period, territory, and official source.
- **[instagram-content-downloader](../instagram-content-downloader/)**: Downloads accessible Instagram content (photos, posts, reels, stories, highlights, and tagged media) via `gallery-dl` by reusing an existing logged-in browser session without manual credential entry.
- **[linux-filesystem-replicator-local](../linux-filesystem-replicator-local/)**: Replicates a local Linux installation or directory onto another local mounted filesystem or folder with `rsync`, preserving Unix metadata and skipping volatile runtime paths when cloning a system root.
- **[linux-filesystem-replicator-remote](../linux-filesystem-replicator-remote/)**: Discovers mounted partitions on a remote Linux system over SSH and replicates each partition with `rsync` into dedicated local directories (such as `PartRoot`, `PartEFI`, `PartHome`, and `PartVar`), preserving Unix metadata and skipping runtime data.
- **[local-hardware-debian-kernel-compiler](../local-hardware-debian-kernel-compiler/)**: Compiles minimal hardware-specific Debian kernel packages (`.deb`, normal or `PREEMPT_RT`) from GPG-verified `kernel.org` sources, selecting the newest stable Linux release compatible with all required stable modules and pruning unused Kconfig options.
- **[modem-quectel-em061kgl-doctor](../modem-quectel-em061kgl-doctor/)**: Diagnoses and recovers the Quectel EM061K-GL LTE modem (especially on Debian and Lenovo ThinkPad laptops), covering USB composition (`RmNet`/QMI vs MBIM), DTR recovery, low-power radio state, SIM, FCC/DPR unlock, and OEM firmware/EDL auditing.
- **[pdf-book-to-latex](../pdf-book-to-latex/)**: Converts PDF books (embedded text, mixed layouts, or scanned pages via Tesseract OCR) into faithful, structured, compilable LaTeX (`.tex`) documents named after publication year, title, and author, preserving chapters, tables, figures, formulas, and code blocks.
- **[pdf-book-to-markdown](../pdf-book-to-markdown/)**: Converts PDF books (embedded text, mixed layouts, or scanned pages via Tesseract OCR) into faithful Markdown (`.md`) documents named after publication year, title, and author, preserving reading order, chapters, notes, tables, figures, and fenced code blocks.
- **[tryhackme-rooms-to-satisfy-job-offer](../tryhackme-rooms-to-satisfy-job-offer/)**: Matches the requirements of a cyber-security job offer to relevant TryHackMe rooms and modules—using bundled catalogues by default or an optional authenticated live refresh—and generates a self-contained HTML training report.
- **[web-frontend-designer](../web-frontend-designer/)**: Designs, builds, redesigns, and audits accessible, responsive web interfaces—covering landing pages, stores, portfolios, dashboards, forms, visual systems, typography, colour palettes, CSS variables, interactions, and UI/UX reviews.
- **[web-frontend-designer-material-3](../web-frontend-designer-material-3/)**: Builds accessible, responsive web frontends using Google's official Material Web Components (`@material/web`), Material Symbols, and the Material Design 3 CSS token system (`--md-sys-*`).
- **[web-frontend-designer-parrot](../web-frontend-designer-parrot/)**: Designs web frontends and landing pages styled after Parrot Security OS (`parrotsec.org`), featuring dark violet gradients, cyan/turquoise accents (`#00FFF0`), frosted violet glass surfaces, dot-grid backgrounds, and Inter typography.
- **[web-frontend-designer-saas-dark](../web-frontend-designer-saas-dark/)**: Builds dark-mode SaaS dashboards, analytics panels, and fintech web interfaces (HTML/CSS/JS or React) featuring glassmorphism, purple-blue gradients, sidebar navigation, charts, and KPI cards.
- **[whisper-tts-transcript-audio](../whisper-tts-transcript-audio/)**: Transcribes local audio files or batch folders into `.txt` and `.srt` subtitles using `whisper.cpp` (`large-v3`), CUDA, and Silero VAD, preserving mixed Spanish (Spain and Argentina) and American English speech while auditing for repetitions or omitted segments.
- **[youtube-video-downloader-loop](../youtube-video-downloader-loop/)**: Downloads a YouTube video or all uploads listed by a channel at the highest available resolution, exports full 192 kb/s CBR MP3 audio, and creates a silent MP4 loop whenever a visual repeat is detected.
- **[yts-scifi-parser](../yts-scifi-parser/)**: Queries the YTS catalogue and API to search, filter, and sort sci-fi (or other genre) films, retrieve details and torrent/magnet links (including Blu-ray releases), and compare YTS listings against local film folders to find missing titles.

## Install

Copy or symlink the desired skill folder (or all of them) into your agent's skills directory:

### Global (all projects)

```bash
# Claude Code
mkdir -p ~/.claude/skills && cp -r <skill-folder> ~/.claude/skills/

# OpenAI Codex
mkdir -p ~/.codex/skills && cp -r <skill-folder> ~/.codex/skills/

# OpenCode
mkdir -p ~/.config/opencode/skills && cp -r <skill-folder> ~/.config/opencode/skills/

# Google Antigravity
mkdir -p ~/.gemini/config/skills && cp -r <skill-folder> ~/.gemini/config/skills/
```

### Per-project (inside a repository root)

```bash
# Claude Code
mkdir -p .claude/skills && cp -r /path/to/<skill-folder> .claude/skills/

# OpenAI Codex / Google Antigravity
mkdir -p .agents/skills && cp -r /path/to/<skill-folder> .agents/skills/

# OpenCode
mkdir -p .opencode/skills && cp -r /path/to/<skill-folder> .opencode/skills/
```

## Sponsor this project

Support development via [GitHub Sponsors](https://github.com/sponsors/nipegun).

---
name: generate-futbol-streaming-links
description: Captures the streaming links from the web futbol-libres.su and saves executable Bash launchers prefixed with SinDRM- or DRM-. SinDRM launchers renew the stream and open VLC; included DRM launchers open the original web player in a DRM-capable browser and request autoplay. Use it when the user wants to list the football agenda, get streaming links, distinguish DRM from non-DRM outputs, or open a match in VLC or a browser from futbol-libres.su (or mentions "futbol libre", "futbol-libres", "agenda de partidos", "enlaces de emisión", "ver partido en VLC").
---

# generate-futbol-streaming-links

Captures the broadcast (streaming) links from `futbol-libres.su` and generates an
executable `.sh` launcher that opens VLC for non-DRM streams or the original web
player for DRM streams.

## How it works (fast path, default)

1. Downloads the agenda from `https://futbol-libres.su/agenda/` (plain server-rendered HTML).
2. Parses the events and providers. Each provider link carries the real player URL
   **base64-encoded** in the `?r=` parameter.
3. Resolves each player with a plain HTTP request (no browser): most players
   (`vidzenvivo.cc`) embed the signed `.m3u8` URL right in the page HTML, so a single
   `curl`/`urllib` GET is enough. This is why the default run takes ~2 s, not minutes.
4. For non-DRM HLS, writes an executable `.sh` launcher. Running it invokes
   `scripts/fReproducir.sh`, which re-fetches the player, extracts a **freshly signed**
   stream URL (valid for the current IP and time) and launches VLC.
5. For included DRM streams, writes a `DRM-*.sh` launcher that invokes
   `scripts/fReproducirDrm.sh` with the original provider page. The helper prefers
   Google Chrome with autoplay requested, then Firefox, Chromium or the default
   browser. Chromium needs an available Widevine/CDM installation for DRM playback.
6. Prefixes every generated filename with `SinDRM-` or `DRM-` from the detected
   classification. DRM launchers require `--profundo --incluir-drm`.

## Why the launcher (this is the key design point)

The stream URL is signed by the CDN with a token that embeds **your IP** and a ~15 h
expiry. You **cannot** strip the IP out of the link — the CDN validates it. But the
player re-issues a fresh token, for whatever IP asks, on every request. So instead of
saving a link that expires and is IP-locked, the launcher **re-resolves at play time**.
That removes both the expiry and the IP dependency, and needs no browser.

## Important facts about the source

- Providers on `vidzenvivo.cc` serve **plain HLS** and resolve by `curl` → these are
  the ones turned into launchers.
- Providers on `esvidzypro.sbs` hide the link behind obfuscated JavaScript and are
  **mostly DRM-encrypted DASH** that VLC cannot play. They are **skipped by default**.
  `--profundo --incluir-drm` generates browser launchers for them (slower).
- Every written file is classified in its name: `SinDRM-<event>__<provider>.<ext>` for
  non-DRM streams and `DRM-<event>__<provider>.sh` for included DRM streams.
- A DRM launcher opens the original web player so its JavaScript, browser CDM, cookies
  and license flow can run. It does not bypass DRM and cannot guarantee authorization,
  geographic access or autoplay.
- A channel can be offline when opened (a scheduled match that has not started yet):
  VLC or the browser can fail even though the launcher is correct. Try near kickoff.

## How to run it

The workhorse is `scripts/fCapturarEnlaces.py`. Run it from the folder where the user
wants the files (it writes to the current directory by default).

- **List the agenda first (recommended)** — no browser, no files:
  ```
  python3 scripts/fCapturarEnlaces.py --solo-listar
  ```
- **Generate executable Bash launchers for everything playable** in the current folder (fast, default):
  ```
  python3 scripts/fCapturarEnlaces.py
  ```
- **Filter by event and/or provider** (case-insensitive substring, repeatable):
  ```
  python3 scripts/fCapturarEnlaces.py --evento "River" --proveedor "DSports"
  ```
- **Options**: `--profundo` also try the JS/DRM players via headless browser;
  `--incluir-drm` (with `--profundo`) write `DRM-*.sh` browser launchers;
  `--formato m3u` write a static `.m3u` (IP-locked, expires ~15 h) instead of a
  launcher; `--carpeta <dir>` output folder; `--url-agenda <url>` if the domain changes.

## Requirements

- Default run: `python3` (3.13+) and `vlc`. A supported graphical browser is needed
  only when executing DRM launchers.
- `--profundo` only: Playwright + Chromium:
  ```
  python3 -m pip install playwright --break-system-packages
  python3 -m playwright install chromium
  ```

## After running

Report to the user: how many launchers were generated and where, and how many
providers were skipped (needing `--profundo`). The launchers do not expire and are not
IP-locked (they re-resolve when run), so no need to warn about that. Do not open VLC
or a browser yourself unless the user asks. Note the generated `.sh` files are
executable and can be run with `./archivo.sh`; some file managers require choosing
"Run as Program".

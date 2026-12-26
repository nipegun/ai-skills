#!/bin/bash

set -euo pipefail

# Resolver de reproducción para generate-futbol-streaming-links.
# Recibe la URL del reproductor (embed) de futbol-libres.su, regenera el enlace
# firmado del stream (token fresco, válido para la IP actual) y lanza VLC.
# Al regenerar en el momento de reproducir, el enlace nunca caduca ni depende de
# una IP fija: siempre se firma para la IP desde la que se abre.

cUserAgent="Mozilla/5.0 (X11; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0"
cRefererBase="https://futbol-libres.su/"
vArchivoTemporal=""

fCleanup() {
  if [ -n "${vArchivoTemporal}" ] && [ -f "${vArchivoTemporal}" ]; then
    rm -f "${vArchivoTemporal}"
  fi
}

trap fCleanup EXIT

fAvisar() {
  # Muestra un aviso al usuario por el canal gráfico disponible (si lo hay).
  vMensaje="$1"
  if command -v notify-send > /dev/null 2>&1; then
    notify-send "Fútbol Libre - VLC" "${vMensaje}" > /dev/null 2>&1 || true
  elif command -v zenity > /dev/null 2>&1; then
    zenity --error --text "${vMensaje}" > /dev/null 2>&1 || true
  fi
  echo "${vMensaje}" >&2
}

fMain() {
  if [ "$#" -lt 1 ]; then
    fAvisar "Uso: fReproducir.sh <url-del-reproductor>"
    return 1
  fi
  vUrlEmbed="$1"

  # Origen del reproductor, usado como referer del stream.
  vOrigen="$(printf '%s' "${vUrlEmbed}" | sed 's|\(https\?://[^/]*\).*|\1/|')"

  # Descarga el HTML del reproductor y extrae la URL del stream (.m3u8) recién firmada.
  vHtml="$(curl -s -A "${cUserAgent}" -e "${cRefererBase}" --max-time 25 "${vUrlEmbed}")"
  vStream="$(printf '%s' "${vHtml}" | grep -oE 'https?://[^ "]+\.m3u8[^ "]*' | head -n 1)"

  if [ -z "${vStream}" ]; then
    fAvisar "No se pudo obtener el enlace del stream. El canal puede estar caído o requerir el modo profundo."
    return 1
  fi

  # Lanza VLC con las cabeceras que necesita el CDN.
  exec vlc --http-referrer="${vOrigen}" --http-user-agent="${cUserAgent}" "${vStream}"
}

if ! fMain "$@"; then
  fAvisar "No se pudo iniciar la reproducción."
  exit 1
fi

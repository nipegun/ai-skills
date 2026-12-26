#!/bin/bash

set -euo pipefail

fCleanup() {
  :
}

trap fCleanup EXIT

fAvisar() {
  # Muestra un aviso al usuario por el canal gráfico disponible (si lo hay).
  vMensaje="$1"
  if command -v notify-send > /dev/null 2>&1; then
    notify-send "Fútbol Libre - DRM" "${vMensaje}" > /dev/null 2>&1 || true
  elif command -v zenity > /dev/null 2>&1; then
    zenity --error --text "${vMensaje}" > /dev/null 2>&1 || true
  fi
  echo "${vMensaje}" >&2
}

fMain() {
  if [ "$#" -lt 1 ]; then
    fAvisar "Uso: fReproducirDrm.sh <url-del-reproductor-web>"
    return 1
  fi
  vUrlPagina="$1"

  if command -v google-chrome > /dev/null 2>&1; then
    exec google-chrome --new-window --autoplay-policy=no-user-gesture-required "${vUrlPagina}"
  elif command -v google-chrome-stable > /dev/null 2>&1; then
    exec google-chrome-stable --new-window --autoplay-policy=no-user-gesture-required "${vUrlPagina}"
  elif command -v firefox > /dev/null 2>&1; then
    exec firefox --new-window "${vUrlPagina}"
  elif command -v chromium > /dev/null 2>&1; then
    exec chromium --new-window --autoplay-policy=no-user-gesture-required "${vUrlPagina}"
  elif command -v chromium-browser > /dev/null 2>&1; then
    exec chromium-browser --new-window --autoplay-policy=no-user-gesture-required "${vUrlPagina}"
  elif command -v xdg-open > /dev/null 2>&1; then
    exec xdg-open "${vUrlPagina}"
  fi

  fAvisar "No se encontró un navegador web compatible."
  return 1
}

if ! fMain "$@"; then
  fAvisar "No se pudo abrir el reproductor web con DRM."
  exit 1
fi

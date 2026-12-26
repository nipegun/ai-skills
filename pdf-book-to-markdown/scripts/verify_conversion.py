#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3
"""Comprueba estructura, cobertura y cercas de un borrador Markdown."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any


cPageMarker = re.compile(
  r"<!--\s*source-page:\s*(\d+)(?:\s*;[^>]*)?\s*-->", flags=re.IGNORECASE
)
cToken = re.compile(r"\w+", flags=re.UNICODE)
cFence = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})(.*)$")
cHtmlComment = re.compile(r"<!--.*?-->", flags=re.DOTALL)
cMarkdownSuffixes = frozenset({".md", ".markdown"})


def fTokenizeSource(pText: str) -> Counter[str]:
  """Cuenta los tokens del texto extraído del PDF.

  No se le aplica ninguna limpieza de Markdown: en una página de un libro
  sobre HTML un comentario `<!-- ... -->` es contenido real, y descartarlo
  borraría del recuento texto que sí debe aparecer en el entregable.
  """
  return Counter(vToken.casefold() for vToken in cToken.findall(pText))


def fTokenizeMarkdown(pText: str) -> Counter[str]:
  """Cuenta los tokens del Markdown sin sus comentarios de procedencia."""
  return fTokenizeSource(cHtmlComment.sub(" ", pText))


def fCoverage(pSource: str, pTarget: str) -> float:
  vSourceTokens = fTokenizeSource(pSource)
  if not vSourceTokens:
    return 1.0
  vTargetTokens = fTokenizeMarkdown(pTarget)
  vMatched = sum((vSourceTokens & vTargetTokens).values())
  return vMatched / sum(vSourceTokens.values())


def fCheckFences(pMarkdown: str) -> tuple[list[str], int, int]:
  aErrors: list[str] = []
  vActive: tuple[str, int, int] | None = None
  vBlocks = 0
  vTildeBlocks = 0
  for vLineNumber, vLine in enumerate(pMarkdown.splitlines(), start=1):
    vMatch = cFence.match(vLine)
    if not vMatch:
      continue
    vRun = vMatch.group(1)
    vCharacter = vRun[0]
    vInfo = vMatch.group(2).strip()
    if vActive is None:
      # La etiqueta de una cerca de acentos graves no admite acentos graves.
      if vCharacter == "`" and "`" in vInfo:
        continue
      vActive = (vCharacter, len(vRun), vLineNumber)
      vBlocks += 1
      if vCharacter == "~":
        vTildeBlocks += 1
    # Una cerca de cierre debe ser del mismo carácter, no más corta que la
    # de apertura y sin etiqueta; con etiqueta sigue siendo contenido.
    elif vCharacter == vActive[0] and len(vRun) >= vActive[1] and not vInfo:
      vActive = None
  if vActive is not None:
    aErrors.append(
      f"Cerca de código sin cerrar, abierta en la línea {vActive[2]} "
      f"con {vActive[1]} caracteres «{vActive[0]}»."
    )
  return aErrors, vBlocks, vTildeBlocks


def fPageSections(pMarkdown: str) -> tuple[list[int], dict[int, str]]:
  aMatches = list(cPageMarker.finditer(pMarkdown))
  aOrder: list[int] = []
  dSections: dict[int, str] = {}
  for vIndex, vMatch in enumerate(aMatches):
    vPage = int(vMatch.group(1))
    aOrder.append(vPage)
    vStart = vMatch.end()
    vEnd = aMatches[vIndex + 1].start() if vIndex + 1 < len(aMatches) else len(pMarkdown)
    dSections[vPage] = pMarkdown[vStart:vEnd]
  return aOrder, dSections


def fReadPageText(pWorkdir: Path, pPage: dict[str, Any]) -> str:
  vRelative = pPage.get("selected_text")
  if not isinstance(vRelative, str) or not vRelative:
    raise ValueError(f"La página {pPage.get('page')} no tiene selected_text.")
  vPath = pWorkdir / vRelative
  return vPath.read_text(encoding="utf-8", errors="strict")


def fParseArguments(pArgv: list[str] | None = None) -> argparse.Namespace:
  vParser = argparse.ArgumentParser(
    description=(
      "Compara un Markdown reconstruido con los artefactos de extract_pdf.py. "
      "Las métricas orientan la revisión, pero no sustituyen la inspección visual."
    )
  )
  vParser.add_argument("workdir", type=Path, help="Directorio creado por extract_pdf.py.")
  vParser.add_argument("markdown", type=Path, help="Borrador o Markdown final.")
  vParser.add_argument(
    "--min-page-coverage",
    type=float,
    default=0.65,
    help="Cobertura mínima por página antes de emitir un aviso (por omisión: 0.65).",
  )
  vParser.add_argument(
    "--require-page-markers",
    action="store_true",
    help="Trata como error cualquier marcador de página ausente.",
  )
  return vParser.parse_args(pArgv)


def fMain(pArgv: list[str] | None = None) -> int:
  vArguments = fParseArguments(pArgv)
  aErrors: list[str] = []
  aWarnings: list[str] = []

  try:
    vWorkdir = vArguments.workdir.expanduser().resolve()
    vMarkdownPath = vArguments.markdown.expanduser().resolve()
    if not 0.0 <= vArguments.min_page_coverage <= 1.0:
      raise ValueError("--min-page-coverage debe estar entre 0 y 1.")

    vManifestPath = vWorkdir / "manifest.json"
    if not vManifestPath.is_file():
      raise ValueError(f"No existe {vManifestPath}.")
    if not vMarkdownPath.is_file():
      raise ValueError(f"No existe {vMarkdownPath}.")
    if vMarkdownPath.suffix.casefold() not in cMarkdownSuffixes:
      raise ValueError(
        f"El documento no tiene extensión Markdown: {vMarkdownPath}."
      )

    vManifest = json.loads(vManifestPath.read_text(encoding="utf-8", errors="strict"))
    vMarkdown = vMarkdownPath.read_text(encoding="utf-8", errors="strict")
    vPages = vManifest.get("pages")
    if not isinstance(vPages, list) or not vPages:
      raise ValueError("El manifiesto no contiene páginas procesadas.")
    aExpectedPages = [int(vPage["page"]) for vPage in vPages]

    vFenceErrors, vCodeBlocks, vTildeBlocks = fCheckFences(vMarkdown)
    aErrors.extend(vFenceErrors)
    if vTildeBlocks:
      aWarnings.append(
        f"Hay {vTildeBlocks} cercas con virgulillas; usar acentos graves para el código."
      )
    vMarkerOrder, vSections = fPageSections(vMarkdown)

    aDuplicateMarkers = sorted(
      vPage for vPage, vCount in Counter(vMarkerOrder).items() if vCount > 1
    )
    if aDuplicateMarkers:
      aErrors.append(
        "Hay marcadores de página duplicados: "
        + ", ".join(map(str, aDuplicateMarkers))
      )
    if vMarkerOrder and vMarkerOrder != sorted(vMarkerOrder):
      aErrors.append("Los marcadores de página no están en orden ascendente.")

    aMissingMarkers = [vPage for vPage in aExpectedPages if vPage not in vSections]
    aExtraMarkers = [vPage for vPage in vMarkerOrder if vPage not in aExpectedPages]
    if aMissingMarkers:
      if len(aMissingMarkers) <= 20:
        vDetail = ", ".join(map(str, aMissingMarkers))
      else:
        vDetail = (
          f"{len(aMissingMarkers)} páginas "
          f"(desde {aMissingMarkers[0]} hasta {aMissingMarkers[-1]})"
        )
      vMessage = "Faltan marcadores para: " + vDetail
      if vArguments.require_page_markers:
        aErrors.append(vMessage)
      elif vMarkerOrder:
        aWarnings.append(vMessage)
    if aExtraMarkers:
      aWarnings.append(
        "Hay marcadores ajenos a la extracción: "
        + ", ".join(map(str, aExtraMarkers))
      )

    aLowCoverage: list[tuple[int, float]] = []
    aSourceAll: list[str] = []
    for vPage in vPages:
      vSource = fReadPageText(vWorkdir, vPage)
      aSourceAll.append(vSource)
      vPageNumber = int(vPage["page"])
      if vPageNumber in vSections:
        vRatio = fCoverage(vSource, vSections[vPageNumber])
        if vRatio < vArguments.min_page_coverage and fTokenizeSource(vSource):
          aLowCoverage.append((vPageNumber, vRatio))

      for vWarning in vPage.get("warnings") or []:
        aWarnings.append(f"Página {vPageNumber}: {vWarning}")

    if aLowCoverage:
      vFormatted = ", ".join(
        f"{vPage} ({vRatio:.0%})" for vPage, vRatio in aLowCoverage
      )
      aWarnings.append("Cobertura baja por página: " + vFormatted)

    vGlobalCoverage = fCoverage("\n".join(aSourceAll), vMarkdown)
    if vGlobalCoverage < vArguments.min_page_coverage:
      aWarnings.append(
        f"Cobertura global baja: {vGlobalCoverage:.1%} "
        f"(umbral {vArguments.min_page_coverage:.1%})."
      )

    vHeadings = len(re.findall(r"^#{1,6}\s+\S", vMarkdown, flags=re.MULTILINE))
    if vHeadings == 0:
      aWarnings.append("No se detectaron encabezados Markdown.")

    print(f"Archivo: {vMarkdownPath}")
    print(f"Páginas de origen: {len(aExpectedPages)}")
    print(f"Marcadores detectados: {len(vMarkerOrder)}")
    print(f"Encabezados: {vHeadings}")
    print(f"Bloques cercados: {vCodeBlocks}")
    print(f"Cobertura global aproximada: {vGlobalCoverage:.1%}")
    for vMessage in aErrors:
      print(f"ERROR: {vMessage}")
    for vMessage in aWarnings:
      print(f"AVISO: {vMessage}")

    if aErrors:
      print(
        f"Resultado: {len(aErrors)} errores y {len(aWarnings)} avisos.",
        file=sys.stderr,
      )
      return 1
    print(f"Resultado: sin errores estructurales; {len(aWarnings)} avisos.")
    return 0
  except (OSError, UnicodeError, json.JSONDecodeError, ValueError, KeyError) as vExc:
    print(f"Error: {vExc}", file=sys.stderr)
    return 2


if __name__ == "__main__":
  raise SystemExit(fMain())

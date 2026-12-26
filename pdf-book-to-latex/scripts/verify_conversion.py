#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3
"""Comprueba estructura, cobertura y compilación de un documento LaTeX."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any


cPageMarker = re.compile(
  r"^[ \t]*%[ \t]*source-page:[ \t]*(\d+)(?:[ \t]*;[^\r\n]*?)?[ \t]*$",
  flags=re.IGNORECASE | re.MULTILINE,
)
cToken = re.compile(r"\w+", flags=re.UNICODE)
cEnvironment = re.compile(r"\\(begin|end)\{([^{}]+)\}")
cSection = re.compile(
  r"\\(?:part|chapter|section|subsection|subsubsection|paragraph|subparagraph)"
  r"\*?(?:\[[^\]]*\])?\{"
)
cIncludegraphics = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^{}]+)\}")
cMarkdownHeading = re.compile(r"^[ \t]{0,3}#{1,6}[ \t]+\S", flags=re.MULTILINE)
cMarkdownFence = re.compile(r"^[ \t]{0,3}(?:`{3,}|~{3,})", flags=re.MULTILINE)
cVerbatimEnvironments = frozenset(
  {
    "verbatim",
    "verbatim*",
    "lstlisting",
    "minted",
    "Verbatim",
    "BVerbatim",
    "LVerbatim",
    "SaveVerbatim",
  }
)
cGraphicExtensions = (".pdf", ".png", ".jpg", ".jpeg", ".eps")
cVerbatimBegin = re.compile(
  r"\\begin\{(" + "|".join(map(re.escape, sorted(cVerbatimEnvironments))) + r")\}"
)
# Comandos que reproducen código literal dentro de una línea de prosa.
cInlineLiteral = re.compile(
  r"\\(?P<command>verb\*?|lstinline|mintinline)(?![A-Za-z])(?:\[[^\]]*\])?"
)
cClosingDelimiter = {"{": "}"}


def fStripUnescapedComment(pLine: str) -> str:
  for vIndex, vCharacter in enumerate(pLine):
    if vCharacter != "%":
      continue
    vSlashes = 0
    vCursor = vIndex - 1
    while vCursor >= 0 and pLine[vCursor] == "\\":
      vSlashes += 1
      vCursor -= 1
    if vSlashes % 2 == 0:
      return pLine[:vIndex]
  return pLine


def fMaskInlineLiterals(pLine: str) -> str:
  """Sustituye por espacios el cuerpo de \\verb, \\lstinline y \\mintinline."""
  aCharacters = list(pLine)
  vCursor = 0
  while vCursor < len(pLine):
    vMatch = cInlineLiteral.search(pLine, vCursor)
    if vMatch is None:
      break
    vStart = vMatch.start()
    vBodyStart = vMatch.end()
    vCommand = vMatch.group("command")

    if vCommand == "mintinline":
      # El primer grupo entre llaves declara el lenguaje, no el código.
      if vBodyStart >= len(pLine) or pLine[vBodyStart] != "{":
        vCursor = vBodyStart
        continue
      vLanguageEnd = pLine.find("}", vBodyStart + 1)
      if vLanguageEnd < 0:
        break
      vBodyStart = vLanguageEnd + 1
    if not vCommand.startswith("verb"):
      # \lstinline y \mintinline admiten espacios antes del delimitador;
      # \verb toma siempre el carácter inmediatamente posterior.
      while vBodyStart < len(pLine) and pLine[vBodyStart].isspace():
        vBodyStart += 1

    if vBodyStart >= len(pLine):
      for vIndex in range(vStart, len(aCharacters)):
        aCharacters[vIndex] = " "
      break
    vOpening = pLine[vBodyStart]
    vClosing = cClosingDelimiter.get(vOpening, vOpening)
    vEnd = pLine.find(vClosing, vBodyStart + 1)
    if vEnd < 0:
      for vIndex in range(vStart, len(aCharacters)):
        aCharacters[vIndex] = " "
      break
    for vIndex in range(vStart, vEnd + 1):
      aCharacters[vIndex] = " "
    vCursor = vEnd + 1
  return "".join(aCharacters)


def fVisiblePrefix(pLine: str) -> tuple[str, str]:
  """Devuelve la línea y su versión enmascarada, ambas sin el comentario final.

  Enmascarar antes de cortar evita tomar por comentario un «%» que forme
  parte de un \\verb o de un \\lstinline.
  """
  vMasked = fMaskInlineLiterals(pLine)
  vCut = len(fStripUnescapedComment(vMasked))
  return pLine[:vCut], vMasked[:vCut]


def fStructuralText(pLatex: str) -> str:
  """Oculta comentarios y cuerpos literales sin perder sus delimitadores."""
  aOutput: list[str] = []
  vActive: str | None = None
  for vOriginalLine in pLatex.splitlines():
    if vActive is not None:
      vEndMarker = rf"\end{{{vActive}}}"
      vPosition = vOriginalLine.find(vEndMarker)
      if vPosition < 0:
        aOutput.append("")
        continue
      _, vRemainder = fVisiblePrefix(vOriginalLine[vPosition + len(vEndMarker) :])
      aOutput.append(vEndMarker + vRemainder)
      vActive = None
      continue

    _, vLine = fVisiblePrefix(vOriginalLine)
    vBeginMatch = cVerbatimBegin.search(vLine)
    if vBeginMatch is None:
      aOutput.append(vLine)
      continue

    vEnvironment = vBeginMatch.group(1)
    vEndMarker = rf"\end{{{vEnvironment}}}"
    vEndPosition = vLine.find(vEndMarker, vBeginMatch.end())
    if vEndPosition >= 0:
      vVisible = vLine[: vBeginMatch.end()] + vEndMarker
      vVisible += vLine[vEndPosition + len(vEndMarker) :]
      aOutput.append(vVisible)
    else:
      aOutput.append(vLine[: vBeginMatch.end()])
      vActive = vEnvironment
  return "\n".join(aOutput)


def fCoverageText(pLatex: str) -> str:
  """Quita comentarios LaTeX, pero conserva literalmente el código transcrito."""
  aOutput: list[str] = []
  vActive: str | None = None
  for vOriginalLine in pLatex.splitlines():
    if vActive is not None:
      aOutput.append(vOriginalLine)
      if rf"\end{{{vActive}}}" in vOriginalLine:
        vActive = None
      continue

    vLine, vMasked = fVisiblePrefix(vOriginalLine)
    aOutput.append(vLine)
    vBeginMatch = cVerbatimBegin.search(vMasked)
    if vBeginMatch is None:
      continue
    vEnvironment = vBeginMatch.group(1)
    if rf"\end{{{vEnvironment}}}" not in vMasked[vBeginMatch.end() :]:
      vActive = vEnvironment
  return "\n".join(aOutput)


def fTokenizeSource(pText: str) -> Counter[str]:
  """Cuenta los tokens del texto extraído del PDF.

  No se le aplica ninguna limpieza de LaTeX: en una página de un libro «%»
  es un carácter más, y descartar lo que le sigue borraría del recuento
  texto real, ocultando precisamente las omisiones que hay que detectar.
  """
  return Counter(vToken.casefold() for vToken in cToken.findall(pText))


def fTokenizeLatex(pText: str) -> Counter[str]:
  """Cuenta los tokens del documento LaTeX descartando sus comentarios."""
  return fTokenizeSource(fCoverageText(pText))


def fCoverage(pSource: str, pTarget: str) -> float:
  vSourceTokens = fTokenizeSource(pSource)
  if not vSourceTokens:
    return 1.0
  vTargetTokens = fTokenizeLatex(pTarget)
  vMatched = sum((vSourceTokens & vTargetTokens).values())
  return vMatched / sum(vSourceTokens.values())


def fPageSections(pLatex: str) -> tuple[list[int], dict[int, str]]:
  aMatches = list(cPageMarker.finditer(pLatex))
  aOrder: list[int] = []
  dSections: dict[int, str] = {}
  for vIndex, vMatch in enumerate(aMatches):
    vPage = int(vMatch.group(1))
    aOrder.append(vPage)
    vStart = vMatch.end()
    vEnd = aMatches[vIndex + 1].start() if vIndex + 1 < len(aMatches) else len(pLatex)
    dSections[vPage] = pLatex[vStart:vEnd]
  return aOrder, dSections


def fCheckEnvironments(pText: str) -> list[str]:
  aErrors: list[str] = []
  aStack: list[tuple[str, int]] = []
  for vMatch in cEnvironment.finditer(pText):
    vAction, vEnvironment = vMatch.groups()
    vLine = pText.count("\n", 0, vMatch.start()) + 1
    if vAction == "begin":
      aStack.append((vEnvironment, vLine))
    elif not aStack:
      aErrors.append(
        f"Entorno «{vEnvironment}» cerrado en la línea {vLine} sin apertura."
      )
    elif aStack[-1][0] != vEnvironment:
      vExpected, vOpeningLine = aStack[-1]
      aErrors.append(
        f"Se cierra «{vEnvironment}» en la línea {vLine}, pero «{vExpected}» "
        f"sigue abierto desde la línea {vOpeningLine}."
      )
    else:
      aStack.pop()
  for vEnvironment, vLine in reversed(aStack):
    aErrors.append(f"Entorno «{vEnvironment}» sin cerrar, abierto en la línea {vLine}.")
  return aErrors


def fIsEscaped(pText: str, pIndex: int) -> bool:
  vSlashes = 0
  vCursor = pIndex - 1
  while vCursor >= 0 and pText[vCursor] == "\\":
    vSlashes += 1
    vCursor -= 1
  return vSlashes % 2 == 1


def fCheckBraces(pText: str) -> list[str]:
  aErrors: list[str] = []
  aStack: list[int] = []
  for vIndex, vCharacter in enumerate(pText):
    if vCharacter not in "{}" or fIsEscaped(pText, vIndex):
      continue
    vLine = pText.count("\n", 0, vIndex) + 1
    if vCharacter == "{":
      aStack.append(vLine)
    elif not aStack:
      aErrors.append(f"Llave de cierre sin apertura en la línea {vLine}.")
    else:
      aStack.pop()
  for vLine in reversed(aStack):
    aErrors.append(f"Llave de apertura sin cierre en la línea {vLine}.")
  return aErrors


def fCheckRequiredDocumentCommands(pText: str) -> list[str]:
  aErrors: list[str] = []
  if re.search(r"\\documentclass(?:\[[^\]]*\])?\{[^{}]+\}", pText) is None:
    aErrors.append("Falta un comando \\documentclass válido.")
  aBegins = list(re.finditer(r"\\begin\{document\}", pText))
  aEnds = list(re.finditer(r"\\end\{document\}", pText))
  if len(aBegins) != 1:
    aErrors.append(f"Se esperaban 1 apertura de document y se encontraron {len(aBegins)}.")
  if len(aEnds) != 1:
    aErrors.append(f"Se esperaban 1 cierre de document y se encontraron {len(aEnds)}.")
  if aBegins and aEnds and aBegins[0].start() > aEnds[0].start():
    aErrors.append("El entorno document termina antes de comenzar.")
  return aErrors


def fFindMissingGraphics(pLatexPath: Path, pText: str) -> list[str]:
  aMissing: list[str] = []
  for vMatch in cIncludegraphics.finditer(pText):
    vRawPath = vMatch.group(1).strip()
    if not vRawPath or "\\" in vRawPath or "://" in vRawPath:
      continue
    vCandidate = pLatexPath.parent / vRawPath
    aCandidates = [vCandidate]
    if not vCandidate.suffix:
      aCandidates.extend(
        vCandidate.with_suffix(vExtension) for vExtension in cGraphicExtensions
      )
    if any(vPath.is_file() for vPath in aCandidates):
      continue
    aMissing.append(vRawPath)
  return sorted(set(aMissing))


def fReadPageText(pWorkdir: Path, pPage: dict[str, Any]) -> str:
  vRelative = pPage.get("selected_text")
  if not isinstance(vRelative, str) or not vRelative:
    raise ValueError(f"La página {pPage.get('page')} no tiene selected_text.")
  return (pWorkdir / vRelative).read_text(encoding="utf-8", errors="strict")


def fChooseEngines(pRequested: str) -> list[str]:
  if pRequested != "auto":
    if shutil.which(pRequested) is None:
      raise ValueError(f"No se encontró el motor LaTeX solicitado: {pRequested}.")
    return [pRequested]
  aEngines = [
    vCandidate
    for vCandidate in ("lualatex", "xelatex", "pdflatex")
    if shutil.which(vCandidate) is not None
  ]
  if not aEngines:
    raise ValueError("No se encontró lualatex, xelatex ni pdflatex.")
  return aEngines


def fCompileLatex(pLatexPath: Path, pRequestedEngine: str) -> tuple[str, str | None]:
  aDiagnostics: list[str] = []
  vEngines = fChooseEngines(pRequestedEngine)
  for vEngine in vEngines:
    with tempfile.TemporaryDirectory(
      prefix=f"pdf-book-to-latex-{vEngine}-"
    ) as vTemporary:
      vOutputDirectory = Path(vTemporary)
      aCommand = [
        vEngine,
        "-interaction=nonstopmode",
        "-halt-on-error",
        "-file-line-error",
        f"-output-directory={vOutputDirectory}",
        pLatexPath.name,
      ]
      for _ in range(2):
        try:
          vCompleted = subprocess.run(
            aCommand,
            cwd=pLatexPath.parent,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=180,
            check=False,
          )
        # Un motor bloqueado no debe impedir que se pruebe el siguiente.
        except subprocess.TimeoutExpired:
          aDiagnostics.append(
            f"{vEngine}: se agotó el tiempo de compilación de 180 segundos."
          )
          break
        if vCompleted.returncode != 0:
          aLines = vCompleted.stdout.rstrip().splitlines()
          vExcerpt = "\n".join(aLines[-20:])
          aDiagnostics.append(
            f"{vEngine}:\n{vExcerpt or 'El motor terminó sin diagnóstico.'}"
          )
          break
      else:
        return vEngine, None
  return ", ".join(vEngines), "\n\n".join(aDiagnostics)


def fParseArguments(pArgv: list[str] | None = None) -> argparse.Namespace:
  vParser = argparse.ArgumentParser(
    description=(
      "Compara un LaTeX reconstruido con los artefactos de extract_pdf.py, "
      "comprueba su estructura y puede compilarlo."
    )
  )
  vParser.add_argument("workdir", type=Path, help="Directorio creado por extract_pdf.py.")
  vParser.add_argument("latex", type=Path, help="Borrador o documento LaTeX final.")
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
  vParser.add_argument(
    "--compile",
    action="store_true",
    dest="compile_document",
    help="Compila dos veces en un directorio temporal y trata el fallo como error.",
  )
  vParser.add_argument(
    "--engine",
    choices=("auto", "lualatex", "xelatex", "pdflatex"),
    default="auto",
    help="Motor de compilación; auto prefiere LuaLaTeX, XeLaTeX y pdfLaTeX.",
  )
  return vParser.parse_args(pArgv)


def fMain(pArgv: list[str] | None = None) -> int:
  vArguments = fParseArguments(pArgv)
  aErrors: list[str] = []
  aWarnings: list[str] = []

  try:
    vWorkdir = vArguments.workdir.expanduser().resolve()
    vLatexPath = vArguments.latex.expanduser().resolve()
    if not 0.0 <= vArguments.min_page_coverage <= 1.0:
      raise ValueError("--min-page-coverage debe estar entre 0 y 1.")

    vManifestPath = vWorkdir / "manifest.json"
    if not vManifestPath.is_file():
      raise ValueError(f"No existe {vManifestPath}.")
    if not vLatexPath.is_file():
      raise ValueError(f"No existe {vLatexPath}.")
    if vLatexPath.suffix.casefold() != ".tex":
      raise ValueError(f"El documento no tiene extensión .tex: {vLatexPath}.")

    vManifest = json.loads(vManifestPath.read_text(encoding="utf-8", errors="strict"))
    vLatex = vLatexPath.read_text(encoding="utf-8", errors="strict")
    vPages = vManifest.get("pages")
    if not isinstance(vPages, list) or not vPages:
      raise ValueError("El manifiesto no contiene páginas procesadas.")
    aExpectedPages = [int(vPage["page"]) for vPage in vPages]
    vStructure = fStructuralText(vLatex)

    aErrors.extend(fCheckRequiredDocumentCommands(vStructure))
    aErrors.extend(fCheckEnvironments(vStructure))
    aErrors.extend(fCheckBraces(vStructure))

    if cMarkdownHeading.search(vStructure):
      aErrors.append("Se detectó un encabezado Markdown fuera de un entorno literal.")
    if cMarkdownFence.search(vStructure):
      aErrors.append("Se detectó una cerca Markdown fuera de un entorno literal.")

    vDollars = sum(
      1
      for vIndex, vCharacter in enumerate(vStructure)
      if vCharacter == "$" and not fIsEscaped(vStructure, vIndex)
    )
    if vDollars % 2:
      aErrors.append("Hay un número impar de delimitadores matemáticos «$».")

    vMissingGraphics = fFindMissingGraphics(vLatexPath, vStructure)
    if vMissingGraphics:
      aErrors.append(
        "No se encontraron estos recursos gráficos: " + ", ".join(vMissingGraphics)
      )

    vMarkerOrder, vSections = fPageSections(vLatex)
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
      aWarnings.append(
        "Cobertura baja por página: "
        + ", ".join(f"{vPage} ({vRatio:.0%})" for vPage, vRatio in aLowCoverage)
      )

    vGlobalCoverage = fCoverage("\n".join(aSourceAll), vLatex)
    if vGlobalCoverage < vArguments.min_page_coverage:
      aWarnings.append(
        f"Cobertura global baja: {vGlobalCoverage:.1%} "
        f"(umbral {vArguments.min_page_coverage:.1%})."
      )

    vHeadings = len(cSection.findall(vStructure))
    vCodeBlocks = len(
      re.findall(
        r"\\begin\{(?:lstlisting|verbatim\*?|minted|Verbatim)\}",
        vStructure,
      )
    )
    if vHeadings == 0:
      aWarnings.append("No se detectaron comandos de sección.")

    vCompiledWith: str | None = None
    if vArguments.compile_document and not aErrors:
      vCompiledWith, vCompilationError = fCompileLatex(
        vLatexPath, vArguments.engine
      )
      if vCompilationError is not None:
        aErrors.append(
          f"La compilación con {vCompiledWith} falló:\n{vCompilationError}"
        )

    print(f"Archivo: {vLatexPath}")
    print(f"Páginas de origen: {len(aExpectedPages)}")
    print(f"Marcadores detectados: {len(vMarkerOrder)}")
    print(f"Comandos de sección: {vHeadings}")
    print(f"Bloques de código literal: {vCodeBlocks}")
    print(f"Cobertura global aproximada: {vGlobalCoverage:.1%}")
    if vCompiledWith is not None and not any(
      vMessage.startswith("La compilación") for vMessage in aErrors
    ):
      print(f"Compilación: correcta con {vCompiledWith} (dos pasadas).")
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
  except (
    OSError,
    UnicodeError,
    json.JSONDecodeError,
    ValueError,
    KeyError,
    subprocess.TimeoutExpired,
  ) as vExc:
    print(f"Error: {vExc}", file=sys.stderr)
    return 2


if __name__ == "__main__":
  raise SystemExit(fMain())

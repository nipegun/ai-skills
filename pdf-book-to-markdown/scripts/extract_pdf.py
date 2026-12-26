#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3
"""Extrae un PDF por páginas y prepara artefactos auditables para Markdown."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


cSchemaVersion = 1
# Nombre de modelo aceptado por «tesseract --list-langs», incluidas las
# variantes de escritura como «script/Latin».
cModelName = re.compile(r"[A-Za-z0-9_]+(?:/[A-Za-z0-9_]+)*")


class ExtractionError(RuntimeError):
  """Error controlado de preparación o extracción."""


def fRunCommand(pCommand: list[str]) -> subprocess.CompletedProcess[str]:
  vEnvironment = os.environ.copy()
  vEnvironment["LC_ALL"] = "C"
  try:
    vResult = subprocess.run(
      pCommand,
      check=False,
      capture_output=True,
      text=True,
      encoding="utf-8",
      errors="replace",
      env=vEnvironment,
    )
  except OSError as vExc:
    raise ExtractionError(f"No se pudo ejecutar {pCommand[0]}: {vExc}") from vExc
  if vResult.returncode != 0:
    vDetail = vResult.stderr.strip() or vResult.stdout.strip() or "sin detalles"
    raise ExtractionError(
      f"Falló {pCommand[0]} (código {vResult.returncode}): {vDetail}"
    )
  return vResult


def fAtomicWriteText(pPath: Path, pContent: str) -> None:
  pPath.parent.mkdir(parents=True, exist_ok=True)
  vDescriptor, vTemporaryName = tempfile.mkstemp(
    prefix=f".{pPath.name}.", dir=pPath.parent
  )
  try:
    with os.fdopen(vDescriptor, "w", encoding="utf-8", newline="\n") as vHandle:
      vHandle.write(pContent)
    os.replace(vTemporaryName, pPath)
  except BaseException:
    try:
      os.unlink(vTemporaryName)
    except FileNotFoundError:
      pass
    raise


def fAtomicWriteJson(pPath: Path, pValue: Any) -> None:
  fAtomicWriteText(
    pPath, json.dumps(pValue, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
  )


def fSha256File(pPath: Path) -> str:
  vDigest = hashlib.sha256()
  with pPath.open("rb") as vHandle:
    for vChunk in iter(lambda: vHandle.read(1024 * 1024), b""):
      vDigest.update(vChunk)
  return vDigest.hexdigest()


def fRequireTools(pNames: Iterable[str]) -> None:
  aMissing = [vName for vName in pNames if shutil.which(vName) is None]
  if aMissing:
    raise ExtractionError(
      "Faltan herramientas requeridas: " + ", ".join(sorted(aMissing))
    )


def fPdfPageCount(pPdfPath: Path) -> int:
  vOutput = fRunCommand(["pdfinfo", str(pPdfPath)]).stdout
  vMatch = re.search(r"^Pages:\s+(\d+)\s*$", vOutput, flags=re.MULTILINE)
  if not vMatch:
    raise ExtractionError("No se pudo determinar el número de páginas con pdfinfo.")
  return int(vMatch.group(1))


def fParsePageSpec(pSpecification: str | None, pTotalPages: int) -> list[int]:
  if not pSpecification:
    return list(range(1, pTotalPages + 1))

  aPages: set[int] = set()
  for vRawPiece in pSpecification.split(","):
    vPiece = vRawPiece.strip()
    if not vPiece:
      raise ExtractionError("La selección de páginas contiene un elemento vacío.")
    vRangeMatch = re.fullmatch(r"(\d+)-(\d+)", vPiece)
    vNumberMatch = re.fullmatch(r"\d+", vPiece)
    if vRangeMatch:
      vFirst, vLast = map(int, vRangeMatch.groups())
      if vFirst > vLast:
        raise ExtractionError(f"Rango de páginas invertido: {vPiece}")
      aPages.update(range(vFirst, vLast + 1))
    elif vNumberMatch:
      aPages.add(int(vPiece))
    else:
      raise ExtractionError(f"Selección de páginas no válida: {vPiece}")

  aInvalid = sorted(vPage for vPage in aPages if vPage < 1 or vPage > pTotalPages)
  if aInvalid:
    raise ExtractionError(
      f"Páginas fuera del intervalo 1-{pTotalPages}: "
      + ", ".join(map(str, aInvalid))
    )
  return sorted(aPages)


def fNormalizeText(pText: str) -> str:
  pText = unicodedata.normalize("NFC", pText.replace("\r\n", "\n").replace("\r", "\n"))
  pText = pText.replace("\x0c", "")
  aLines = [vLine.rstrip() for vLine in pText.split("\n")]
  while aLines and not aLines[0]:
    aLines.pop(0)
  while aLines and not aLines[-1]:
    aLines.pop()
  return "\n".join(aLines)


def fTextMetrics(pText: str) -> dict[str, float | int]:
  vCharacters = len(pText)
  vMeaningful = sum(vCharacter.isalnum() for vCharacter in pText)
  aWords = re.findall(r"\w+", pText, flags=re.UNICODE)
  vReplacements = pText.count("\ufffd")
  vControls = sum(
    unicodedata.category(vCharacter) == "Cc" and vCharacter not in "\n\t"
    for vCharacter in pText
  )
  vVisible = sum(vCharacter.isprintable() or vCharacter in "\n\t" for vCharacter in pText)

  if vCharacters:
    vAlphanumericRatio = vMeaningful / vCharacters
    vPrintableRatio = vVisible / vCharacters
    vDamagedRatio = (vReplacements + vControls) / vCharacters
  else:
    vAlphanumericRatio = vPrintableRatio = vDamagedRatio = 0.0

  vLengthComponent = min(vMeaningful / 250.0, 1.0)
  vWordComponent = min(len(aWords) / 45.0, 1.0)
  vScore = (
    0.30 * vLengthComponent
    + 0.20 * vWordComponent
    + 0.25 * min(vAlphanumericRatio / 0.70, 1.0)
    + 0.25 * vPrintableRatio
    - min(vDamagedRatio * 8.0, 0.50)
  )
  if vMeaningful == 0:
    vScore = 0.0

  return {
    "characters": vCharacters,
    "meaningful_characters": vMeaningful,
    "words": len(aWords),
    "replacement_characters": vReplacements,
    "control_characters": vControls,
    "alphanumeric_ratio": round(vAlphanumericRatio, 4),
    "printable_ratio": round(vPrintableRatio, 4),
    "score": round(max(0.0, min(vScore, 1.0)), 4),
  }


def fExtractEmbeddedText(pPdfPath: Path, pPage: int) -> str:
  vResult = fRunCommand(
    [
      "pdftotext",
      "-f",
      str(pPage),
      "-l",
      str(pPage),
      "-layout",
      "-enc",
      "UTF-8",
      "-nopgbrk",
      str(pPdfPath),
      "-",
    ]
  )
  return fNormalizeText(vResult.stdout)


def fRenderPage(pPdfPath: Path, pPage: int, pDpi: int, pImagePath: Path) -> None:
  pImagePath.parent.mkdir(parents=True, exist_ok=True)
  vPrefix = pImagePath.with_suffix("")
  fRunCommand(
    [
      "pdftoppm",
      "-f",
      str(pPage),
      "-l",
      str(pPage),
      "-r",
      str(pDpi),
      "-png",
      "-gray",
      "-singlefile",
      str(pPdfPath),
      str(vPrefix),
    ]
  )
  if not pImagePath.is_file():
    raise ExtractionError(f"No se generó la imagen de la página {pPage}.")


def fTesseractLanguages() -> set[str]:
  vResult = fRunCommand(["tesseract", "--list-langs"])
  vCombined = vResult.stdout + "\n" + vResult.stderr
  return {
    vLine.strip()
    for vLine in vCombined.splitlines()
    if cModelName.fullmatch(vLine.strip())
  }


def fValidateOcrLanguages(pLanguageSpecification: str) -> None:
  aRequested = {vItem.strip() for vItem in pLanguageSpecification.split("+") if vItem.strip()}
  if not aRequested:
    raise ExtractionError("--ocr-lang no puede estar vacío.")
  vAvailable = fTesseractLanguages()
  aMissing = sorted(aRequested - vAvailable)
  if aMissing:
    raise ExtractionError(
      "Faltan modelos de Tesseract para: "
      + ", ".join(aMissing)
      + ". Modelos disponibles: "
      + ", ".join(sorted(vAvailable))
    )


def fValidateTesseractConfigs(pValues: list[str]) -> list[str]:
  aNormalized: list[str] = []
  for vValue in pValues:
    if "=" not in vValue or vValue.startswith("="):
      raise ExtractionError(
        f"Configuración de Tesseract no válida (se espera clave=valor): {vValue}"
      )
    if any(vCharacter in vValue for vCharacter in "\r\n\x00"):
      raise ExtractionError("La configuración de Tesseract contiene caracteres no válidos.")
    aNormalized.append(vValue)
  return aNormalized


def fRunOcr(
  pImagePath: Path,
  pOutputBase: Path,
  pLanguages: str,
  pPsm: int,
  pConfigurations: list[str],
) -> tuple[str, float | None]:
  pOutputBase.parent.mkdir(parents=True, exist_ok=True)
  aCommand = [
    "tesseract",
    str(pImagePath),
    str(pOutputBase),
    "-l",
    pLanguages,
    "--psm",
    str(pPsm),
    "-c",
    "preserve_interword_spaces=1",
  ]
  for vConfiguration in pConfigurations:
    aCommand.extend(["-c", vConfiguration])
  aCommand.extend(["txt", "tsv", "hocr"])
  fRunCommand(aCommand)

  vTextPath = pOutputBase.with_suffix(".txt")
  vTsvPath = pOutputBase.with_suffix(".tsv")
  if not vTextPath.is_file() or not vTsvPath.is_file():
    raise ExtractionError(f"Tesseract no produjo todos los archivos para {pImagePath.name}.")

  vText = fNormalizeText(vTextPath.read_text(encoding="utf-8", errors="replace"))
  fAtomicWriteText(vTextPath, vText + ("\n" if vText else ""))
  vConfidence = fMeanTesseractConfidence(vTsvPath)
  return vText, vConfidence


def fMeanTesseractConfidence(pTsvPath: Path) -> float | None:
  vWeightedTotal = 0.0
  vWeight = 0
  # QUOTE_NONE es obligatorio: Tesseract emite el texto reconocido sin escapar,
  # y una palabra que empiece por comilla doble haría que el lector CSV fusionara
  # campos o absorbiera el resto del archivo.
  with pTsvPath.open("r", encoding="utf-8", errors="replace", newline="") as vHandle:
    vReader = csv.DictReader(vHandle, delimiter="\t", quoting=csv.QUOTE_NONE)
    for vRow in vReader:
      vContent = (vRow.get("text") or "").strip()
      try:
        vConfidence = float(vRow.get("conf", "-1"))
      except ValueError:
        continue
      if not vContent or vConfidence < 0:
        continue
      vItemWeight = max(1, len(vContent))
      vWeightedTotal += vConfidence * vItemWeight
      vWeight += vItemWeight
  if not vWeight:
    return None
  return round(vWeightedTotal / vWeight, 2)


def fRelativePath(pPath: Path, pWorkdir: Path) -> str:
  return pPath.relative_to(pWorkdir).as_posix()


def fProcessPage(
  *,
  pPdfPath: Path,
  pWorkdir: Path,
  pPage: int,
  pMode: str,
  pOcrLanguages: str,
  pDpi: int,
  pPsm: int,
  pConfigurations: list[str],
  pRenderAll: bool,
  pMinimumTextCharacters: int,
  pMinimumTextScore: float,
) -> dict[str, Any]:
  vPageLabel = f"page-{pPage:04d}"
  vEmbeddedPath = pWorkdir / "embedded" / f"{vPageLabel}.txt"
  vSelectedPath = pWorkdir / "pages" / f"{vPageLabel}.txt"
  vImagePath = pWorkdir / "images" / f"{vPageLabel}.png"
  vOcrBase = pWorkdir / "ocr" / vPageLabel

  vEmbeddedText = fExtractEmbeddedText(pPdfPath, pPage)
  vEmbeddedMetrics = fTextMetrics(vEmbeddedText)
  fAtomicWriteText(vEmbeddedPath, vEmbeddedText + ("\n" if vEmbeddedText else ""))

  vEmbeddedIsGood = (
    int(vEmbeddedMetrics["meaningful_characters"]) >= pMinimumTextCharacters
    and float(vEmbeddedMetrics["score"]) >= pMinimumTextScore
  )
  vNeedsOcr = pMode == "ocr" or (pMode == "auto" and not vEmbeddedIsGood)
  vNeedsRender = pRenderAll or vNeedsOcr

  vOcrText = ""
  vOcrMetrics: dict[str, float | int] | None = None
  vOcrConfidence: float | None = None
  if vNeedsRender:
    fRenderPage(pPdfPath, pPage, pDpi, vImagePath)
  if vNeedsOcr:
    vOcrText, vOcrConfidence = fRunOcr(
      vImagePath, vOcrBase, pOcrLanguages, pPsm, pConfigurations
    )
    vOcrMetrics = fTextMetrics(vOcrText)

  if pMode == "text":
    vMethod = "embedded"
    vSelectedText = vEmbeddedText
    vSelectedMetrics = vEmbeddedMetrics
  elif pMode == "ocr":
    vMethod = "ocr"
    vSelectedText = vOcrText
    vSelectedMetrics = vOcrMetrics or fTextMetrics("")
  elif not vNeedsOcr:
    vMethod = "embedded"
    vSelectedText = vEmbeddedText
    vSelectedMetrics = vEmbeddedMetrics
  else:
    assert vOcrMetrics is not None
    vEmbeddedScore = float(vEmbeddedMetrics["score"])
    vOcrScore = float(vOcrMetrics["score"])
    if (
      int(vOcrMetrics["meaningful_characters"]) > 0
      and (
        int(vEmbeddedMetrics["meaningful_characters"])
        < pMinimumTextCharacters
        or vOcrScore >= vEmbeddedScore + 0.02
      )
    ):
      vMethod = "ocr"
      vSelectedText = vOcrText
      vSelectedMetrics = vOcrMetrics
    else:
      vMethod = "embedded"
      vSelectedText = vEmbeddedText
      vSelectedMetrics = vEmbeddedMetrics

  if int(vSelectedMetrics["meaningful_characters"]) == 0:
    vMethod = "blank"

  fAtomicWriteText(vSelectedPath, vSelectedText + ("\n" if vSelectedText else ""))

  aWarnings: list[str] = []
  if vMethod == "blank":
    aWarnings.append("No se detectó texto; comprobar si la página está realmente vacía.")
  elif int(vSelectedMetrics["meaningful_characters"]) < pMinimumTextCharacters:
    aWarnings.append("Se detectó muy poco texto; revisar la página visualmente.")
  if vMethod == "ocr" and vOcrConfidence is not None and vOcrConfidence < 85:
    aWarnings.append(f"Confianza OCR baja: {vOcrConfidence:.2f}.")
  if int(vSelectedMetrics["replacement_characters"]) > 0:
    aWarnings.append("El texto contiene caracteres de sustitución.")

  dMetadata: dict[str, Any] = {
    "page": pPage,
    "method": vMethod,
    "selected_text": fRelativePath(vSelectedPath, pWorkdir),
    "embedded_text": fRelativePath(vEmbeddedPath, pWorkdir),
    "selected_metrics": vSelectedMetrics,
    "embedded_metrics": vEmbeddedMetrics,
    "ocr_metrics": vOcrMetrics,
    "ocr_confidence": vOcrConfidence,
    "image": fRelativePath(vImagePath, pWorkdir) if vNeedsRender else None,
    "ocr_text": fRelativePath(vOcrBase.with_suffix(".txt"), pWorkdir)
    if vNeedsOcr
    else None,
    "ocr_tsv": fRelativePath(vOcrBase.with_suffix(".tsv"), pWorkdir)
    if vNeedsOcr
    else None,
    "ocr_hocr": fRelativePath(vOcrBase.with_suffix(".hocr"), pWorkdir)
    if vNeedsOcr
    else None,
    "warnings": aWarnings,
  }
  vMetadataPath = pWorkdir / "metadata" / f"{vPageLabel}.json"
  fAtomicWriteJson(vMetadataPath, dMetadata)
  return dMetadata


def fBuildRawMarkdown(pWorkdir: Path, pPages: list[dict[str, Any]]) -> None:
  aSections: list[str] = []
  for vPage in pPages:
    vConfidence = vPage.get("ocr_confidence")
    vConfidenceText = "n/a" if vConfidence is None else f"{vConfidence:.2f}"
    vMarker = (
      f"<!-- source-page: {vPage['page']}; method: {vPage['method']}; "
      f"confidence: {vConfidenceText} -->"
    )
    vTextPath = pWorkdir / vPage["selected_text"]
    vText = vTextPath.read_text(encoding="utf-8", errors="replace").strip()
    if not vText:
      vText = "<!-- Página sin texto detectado. -->"
    aSections.append(vMarker + "\n\n" + vText)
  fAtomicWriteText(pWorkdir / "raw.md", "\n\n".join(aSections) + "\n")


def fBuildReviewTable(pWorkdir: Path, pPages: list[dict[str, Any]]) -> None:
  vOutput = pWorkdir / "review.tsv"
  vDescriptor, vTemporaryName = tempfile.mkstemp(prefix=".review.", dir=pWorkdir)
  try:
    with os.fdopen(vDescriptor, "w", encoding="utf-8", newline="") as vHandle:
      vWriter = csv.writer(vHandle, delimiter="\t")
      vWriter.writerow(
        [
          "page",
          "method",
          "characters",
          "words",
          "score",
          "ocr_confidence",
          "warnings",
          "image",
        ]
      )
      for vPage in pPages:
        vMetrics = vPage["selected_metrics"]
        vWriter.writerow(
          [
            vPage["page"],
            vPage["method"],
            vMetrics["characters"],
            vMetrics["words"],
            vMetrics["score"],
            vPage["ocr_confidence"] if vPage["ocr_confidence"] is not None else "",
            " | ".join(vPage["warnings"]),
            vPage["image"] or "",
          ]
        )
    os.replace(vTemporaryName, vOutput)
  except BaseException:
    try:
      os.unlink(vTemporaryName)
    except FileNotFoundError:
      pass
    raise


def fLoadCompletedPage(pWorkdir: Path, pPage: int) -> dict[str, Any] | None:
  vMetadataPath = pWorkdir / "metadata" / f"page-{pPage:04d}.json"
  if not vMetadataPath.is_file():
    return None
  try:
    vMetadata = json.loads(vMetadataPath.read_text(encoding="utf-8"))
  except (json.JSONDecodeError, OSError):
    return None
  vSelectedPath = pWorkdir / str(vMetadata.get("selected_text", ""))
  if vMetadata.get("page") != pPage or not vSelectedPath.is_file():
    return None
  return vMetadata


def fConfigurationForRun(
  *,
  pPdfPath: Path,
  pSourceHash: str,
  pTotalPages: int,
  pSelectedPages: list[int],
  pArguments: argparse.Namespace,
  pConfigurations: list[str],
) -> dict[str, Any]:
  return {
    "schema_version": cSchemaVersion,
    "source_pdf": str(pPdfPath),
    "source_sha256": pSourceHash,
    "total_pdf_pages": pTotalPages,
    "selected_pages": pSelectedPages,
    "mode": pArguments.mode,
    "ocr_languages": pArguments.ocr_lang,
    "dpi": pArguments.dpi,
    "psm": pArguments.psm,
    "tesseract_configurations": pConfigurations,
    "render_all": pArguments.render_all,
    "minimum_text_characters": pArguments.min_text_characters,
    "minimum_text_score": pArguments.min_text_score,
  }


def fPrepareWorkdir(
  pWorkdir: Path, pConfiguration: dict[str, Any], pResume: bool
) -> None:
  vConfigPath = pWorkdir / "run-config.json"
  if pWorkdir.exists() and any(pWorkdir.iterdir()):
    if not pResume:
      raise ExtractionError(
        f"El directorio de trabajo no está vacío: {pWorkdir}. "
        "Elegir otro o usar --resume con la misma configuración."
      )
    if not vConfigPath.is_file():
      raise ExtractionError("No existe run-config.json; no es seguro reanudar.")
    vExisting = json.loads(vConfigPath.read_text(encoding="utf-8"))
    if vExisting != pConfiguration:
      raise ExtractionError(
        "La configuración no coincide con la ejecución anterior; "
        "usar otro directorio de trabajo."
      )
  else:
    pWorkdir.mkdir(parents=True, exist_ok=True)
    fAtomicWriteJson(vConfigPath, pConfiguration)

  for vDirectory in ("embedded", "pages", "metadata"):
    (pWorkdir / vDirectory).mkdir(parents=True, exist_ok=True)


def fBuildManifest(
  *,
  pWorkdir: Path,
  pConfiguration: dict[str, Any],
  pPages: list[dict[str, Any]],
  pStatus: str,
  pErrors: list[str],
) -> None:
  dManifest = {
    **pConfiguration,
    "status": pStatus,
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "processed_page_count": len(pPages),
    "pages": pPages,
    "errors": pErrors,
  }
  fAtomicWriteJson(pWorkdir / "manifest.json", dManifest)
  fBuildReviewTable(pWorkdir, pPages)
  fBuildRawMarkdown(pWorkdir, pPages)


def fParseArguments() -> argparse.Namespace:
  vParser = argparse.ArgumentParser(
    description=(
      "Extrae texto incrustado u OCR página por página y crea artefactos "
      "para reconstruir un PDF como Markdown."
    )
  )
  vParser.add_argument("pdf", type=Path, help="PDF de entrada; nunca se modifica.")
  vParser.add_argument(
    "--workdir",
    required=True,
    type=Path,
    help="Directorio nuevo para imágenes, textos, métricas y raw.md.",
  )
  vParser.add_argument(
    "--mode",
    choices=("auto", "text", "ocr"),
    default="auto",
    help="auto mezcla texto y OCR; text fuerza texto; ocr fuerza OCR.",
  )
  vParser.add_argument(
    "--ocr-lang",
    help=(
      "Idiomas confirmados de Tesseract, por ejemplo eng, spa o spa+eng. "
      "Es obligatorio para auto y ocr."
    ),
  )
  vParser.add_argument(
    "--pages",
    help="Páginas PDF, por ejemplo 1-20,25,30-35. Por omisión procesa todas.",
  )
  vParser.add_argument(
    "--dpi",
    type=int,
    default=300,
    help="Resolución de rasterizado para OCR (por omisión: 300).",
  )
  vParser.add_argument(
    "--psm",
    type=int,
    default=3,
    choices=(1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13),
    metavar="{1,3-13}",
    help="Modo de segmentación de Tesseract (por omisión: 3).",
  )
  vParser.add_argument(
    "--jobs",
    type=int,
    default=2,
    help="Páginas procesadas en paralelo (por omisión: 2).",
  )
  vParser.add_argument(
    "--render-all",
    action="store_true",
    help="Renderiza también las páginas que usan texto incrustado.",
  )
  vParser.add_argument(
    "--min-text-characters",
    type=int,
    default=80,
    help="Caracteres alfanuméricos mínimos para aceptar texto automático.",
  )
  vParser.add_argument(
    "--min-text-score",
    type=float,
    default=0.55,
    help="Puntuación mínima 0-1 para aceptar texto automático.",
  )
  vParser.add_argument(
    "--tesseract-config",
    action="append",
    default=[],
    metavar="CLAVE=VALOR",
    help="Opción -c adicional de Tesseract; puede repetirse.",
  )
  vParser.add_argument(
    "--resume",
    action="store_true",
    help="Reanuda artefactos completos con una configuración idéntica.",
  )
  return vParser.parse_args()


def fMain() -> int:
  vArguments = fParseArguments()
  try:
    vPdfPath = vArguments.pdf.expanduser().resolve()
    vWorkdir = vArguments.workdir.expanduser().resolve()
    if not vPdfPath.is_file():
      raise ExtractionError(f"No existe el PDF de entrada: {vPdfPath}")
    if vPdfPath.suffix.lower() != ".pdf":
      raise ExtractionError("El archivo de entrada debe tener extensión .pdf.")
    if vArguments.dpi < 72 or vArguments.dpi > 1200:
      raise ExtractionError("--dpi debe estar entre 72 y 1200.")
    if vArguments.jobs < 1 or vArguments.jobs > 32:
      raise ExtractionError("--jobs debe estar entre 1 y 32.")
    if vArguments.min_text_characters < 0:
      raise ExtractionError("--min-text-characters no puede ser negativo.")
    if not 0.0 <= vArguments.min_text_score <= 1.0:
      raise ExtractionError("--min-text-score debe estar entre 0 y 1.")
    if vArguments.mode in {"auto", "ocr"} and not vArguments.ocr_lang:
      raise ExtractionError(
        "Falta --ocr-lang. Ejecutar primero detect_pdf_languages.py, "
        "confirmar los idiomas y comprobar sus modelos de Tesseract."
      )
    if vPdfPath == vWorkdir or vWorkdir in vPdfPath.parents:
      raise ExtractionError("El directorio de trabajo no puede contener el PDF.")

    aRequired = ["pdfinfo", "pdftotext"]
    if vArguments.mode in {"auto", "ocr"} or vArguments.render_all:
      aRequired.append("pdftoppm")
    if vArguments.mode in {"auto", "ocr"}:
      aRequired.append("tesseract")
    fRequireTools(aRequired)

    vConfigurations = fValidateTesseractConfigs(vArguments.tesseract_config)
    if vArguments.mode in {"auto", "ocr"}:
      assert vArguments.ocr_lang is not None
      fValidateOcrLanguages(vArguments.ocr_lang)

    vTotalPages = fPdfPageCount(vPdfPath)
    vSelectedPages = fParsePageSpec(vArguments.pages, vTotalPages)
    vSourceHash = fSha256File(vPdfPath)
    vConfiguration = fConfigurationForRun(
      pPdfPath=vPdfPath,
      pSourceHash=vSourceHash,
      pTotalPages=vTotalPages,
      pSelectedPages=vSelectedPages,
      pArguments=vArguments,
      pConfigurations=vConfigurations,
    )
    fPrepareWorkdir(vWorkdir, vConfiguration, vArguments.resume)

    dCompleted: dict[int, dict[str, Any]] = {}
    aPending: list[int] = []
    for vPage in vSelectedPages:
      vExisting = fLoadCompletedPage(vWorkdir, vPage) if vArguments.resume else None
      if vExisting is not None:
        dCompleted[vPage] = vExisting
        print(f"[reanudada] página {vPage}/{vTotalPages}", flush=True)
      else:
        aPending.append(vPage)

    aErrors: list[str] = []
    dWorkerArguments = {
      "pdf_path": vPdfPath,
      "workdir": vWorkdir,
      "mode": vArguments.mode,
      "ocr_languages": vArguments.ocr_lang,
      "dpi": vArguments.dpi,
      "psm": vArguments.psm,
      "configurations": vConfigurations,
      "render_all": vArguments.render_all,
      "minimum_text_characters": vArguments.min_text_characters,
      "minimum_text_score": vArguments.min_text_score,
    }
    with ThreadPoolExecutor(max_workers=vArguments.jobs) as vExecutor:
      dFutures = {
        vExecutor.submit(fProcessPage, page=vPage, **dWorkerArguments): vPage
        for vPage in aPending
      }
      for vFuture in as_completed(dFutures):
        vPage = dFutures[vFuture]
        try:
          vMetadata = vFuture.result()
          dCompleted[vPage] = vMetadata
          vConfidence = vMetadata["ocr_confidence"]
          vConfidenceLabel = (
            "" if vConfidence is None else f", confianza {vConfidence:.2f}"
          )
          print(
            f"[completa] página {vPage}/{vTotalPages}: "
            f"{vMetadata['method']}{vConfidenceLabel}",
            flush=True,
          )
        # Conservar las páginas completadas aunque falle un trabajo aislado.
        except Exception as vExc:  # pylint: disable=broad-exception-caught
          vMessage = f"Página {vPage}: {vExc}"
          aErrors.append(vMessage)
          print(f"[error] {vMessage}", file=sys.stderr, flush=True)

    aOrderedPages = [dCompleted[vPage] for vPage in vSelectedPages if vPage in dCompleted]
    vComplete = not aErrors and len(aOrderedPages) == len(vSelectedPages)
    vStatus = "complete" if vComplete else "partial"
    fBuildManifest(
      pWorkdir=vWorkdir,
      pConfiguration=vConfiguration,
      pPages=aOrderedPages,
      pStatus=vStatus,
      pErrors=aErrors,
    )
    if vStatus != "complete":
      raise ExtractionError(
        f"La extracción quedó incompleta: {len(aOrderedPages)}/"
        f"{len(vSelectedPages)} páginas. Usar --resume después de corregir el problema."
      )

    vWarningCount = sum(len(vPage["warnings"]) for vPage in aOrderedPages)
    print(
      f"Extracción completa: {len(aOrderedPages)} páginas; "
      f"{vWarningCount} avisos. Revisar {vWorkdir / 'review.tsv'}."
    )
    print(f"Borrador sin reconstruir: {vWorkdir / 'raw.md'}")
    return 0
  except (ExtractionError, json.JSONDecodeError, OSError) as vExc:
    print(f"Error: {vExc}", file=sys.stderr)
    return 2


if __name__ == "__main__":
  raise SystemExit(fMain())

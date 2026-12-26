#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3
"""Resuelve un nombre LaTeX único a partir de los metadatos de un libro."""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path


cUnknownYear = "0000"
cUnknownTitle = "Unknown title"
cUnknownAuthor = "Unknown author"
cExtension = ".tex"

# Límite habitual de un nombre de archivo en Linux y en macOS. Se reserva
# margen para el sufijo « NNN» que se añade al resolver una colisión.
cNameMaxBytes = 255
cSequenceMargin = 4

cUnknownTitleVariants = frozenset({"unknown title", "unkown title"})
cUnknownAuthorVariants = frozenset({"unknown author", "unknown autor"})

cStructuredStemRe = re.compile(
  r"^(?P<year>\d{4}) - (?P<title>.+) \[(?P<author>[^\[\]]+)\]$"
)
cInvalidComponentRe = re.compile(r'[\[\]<>:"/\\|?*\x00-\x1f]+')
cWhitespaceRe = re.compile(r"\s+")


@dataclass(frozen=True)
class BookMetadata:
  year: str
  title: str
  author: str


@dataclass(frozen=True)
class FilenameResolution:
  source_pdf: str
  output_directory: str
  year: str
  title: str
  author: str
  filename: str
  output_path: str
  sequence: int | None


def fParseStructuredStem(pStem: str) -> BookMetadata | None:
  """Extrae metadatos de un nombre que ya sigue el formato de la skill."""
  vMatch = cStructuredStemRe.fullmatch(pStem)
  if vMatch is None:
    return None
  return BookMetadata(
    year=vMatch.group("year"),
    title=vMatch.group("title"),
    author=vMatch.group("author"),
  )


def fSanitizeComponent(pValue: str | None, pFallback: str) -> str:
  """Normaliza un componente sin traducir ni modificar su capitalización."""
  if pValue is None:
    return pFallback
  vNormalized = unicodedata.normalize("NFKC", pValue)
  # Un título de portada llega repartido en varias líneas: sus saltos son
  # separadores, no caracteres prohibidos, y deben colapsarse antes de
  # sustituir lo que el sistema de archivos no admite.
  vNormalized = cWhitespaceRe.sub(" ", vNormalized)
  vNormalized = cInvalidComponentRe.sub("-", vNormalized)
  vNormalized = cWhitespaceRe.sub(" ", vNormalized).strip(" .")
  return vNormalized or pFallback


def fTruncateToBytes(pValue: str, pLimit: int) -> str:
  """Recorta a un número de bytes UTF-8 sin partir ningún carácter."""
  vEncoded = pValue.encode("utf-8")
  if len(vEncoded) <= pLimit:
    return pValue
  vTruncated = vEncoded[:pLimit].decode("utf-8", errors="ignore").rstrip(" .-")
  return vTruncated or pValue[:1]


def fFilenameLength(pMetadata: BookMetadata) -> int:
  """Bytes del nombre base más el margen reservado al sufijo de secuencia."""
  vBase = f"{pMetadata.year} - {pMetadata.title} [{pMetadata.author}]{cExtension}"
  return len(vBase.encode("utf-8")) + cSequenceMargin


def fFitMetadataLength(pMetadata: BookMetadata) -> BookMetadata:
  """Acorta título y autor cuando el nombre no cabría en el sistema de archivos."""
  vExcess = fFilenameLength(pMetadata) - cNameMaxBytes
  if vExcess <= 0:
    return pMetadata

  vTitleBytes = len(pMetadata.title.encode("utf-8"))
  vFitted = BookMetadata(
    pMetadata.year,
    fTruncateToBytes(pMetadata.title, max(1, vTitleBytes - vExcess)),
    pMetadata.author,
  )
  vExcess = fFilenameLength(vFitted) - cNameMaxBytes
  if vExcess <= 0:
    return vFitted

  vAuthorBytes = len(vFitted.author.encode("utf-8"))
  return BookMetadata(
    vFitted.year,
    vFitted.title,
    fTruncateToBytes(vFitted.author, max(1, vAuthorBytes - vExcess)),
  )


def fNormalizeYear(pValue: str | None) -> str:
  """Acepta un año de cuatro cifras o usa el marcador de año desconocido."""
  if pValue is None:
    return cUnknownYear
  vCandidate = pValue.strip()
  return vCandidate if re.fullmatch(r"\d{4}", vCandidate) else cUnknownYear


def fIsUnknownTitle(pValue: str) -> bool:
  return pValue.casefold() in cUnknownTitleVariants


def fIsUnknownAuthor(pValue: str) -> bool:
  return pValue.casefold() in cUnknownAuthorVariants


def fResolveMetadata(
  pSourcePdf: Path,
  *,
  pYear: str | None = None,
  pTitle: str | None = None,
  pAuthor: str | None = None,
) -> BookMetadata:
  """Combina valores confirmados con los componentes del nombre de entrada."""
  vParsed = fParseStructuredStem(pSourcePdf.stem)
  vParsedYear = vParsed.year if vParsed is not None else None
  vParsedTitle = vParsed.title if vParsed is not None else None
  vParsedAuthor = vParsed.author if vParsed is not None else None

  return fFitMetadataLength(
    BookMetadata(
      year=fNormalizeYear(pYear if pYear is not None else vParsedYear),
      title=fSanitizeComponent(
        pTitle if pTitle is not None else vParsedTitle,
        cUnknownTitle,
      ),
      author=fSanitizeComponent(
        pAuthor if pAuthor is not None else vParsedAuthor,
        cUnknownAuthor,
      ),
    )
  )


def fFamilyPattern(pMetadata: BookMetadata) -> re.Pattern[str]:
  """Crea el patrón de la familia base y de sus sufijos secuenciales."""
  return re.compile(
    rf"^{re.escape(pMetadata.year)} - "
    rf"{re.escape(pMetadata.title)}"
    rf"(?: (?P<sequence>\d{{3,}}))? "
    rf"\[{re.escape(pMetadata.author)}\]{re.escape(cExtension)}$"
  )


def fExistingSequences(pOutputDirectory: Path, pMetadata: BookMetadata) -> list[int]:
  """Devuelve cero para el nombre base y los sufijos ya ocupados."""
  vPattern = fFamilyPattern(pMetadata)
  aSequences: list[int] = []
  for vEntry in pOutputDirectory.iterdir():
    vMatch = vPattern.fullmatch(vEntry.name)
    if vMatch is None:
      continue
    vRawSequence = vMatch.group("sequence")
    aSequences.append(0 if vRawSequence is None else int(vRawSequence))
  return aSequences


def fSelectUnknownFamily(
  pOutputDirectory: Path,
  pMetadata: BookMetadata,
) -> BookMetadata:
  """Continúa una variante histórica desconocida si ya existe en el destino."""
  if not (fIsUnknownTitle(pMetadata.title) and fIsUnknownAuthor(pMetadata.author)):
    return pMetadata

  aVariants = [
    pMetadata,
    BookMetadata(pMetadata.year, cUnknownTitle, cUnknownAuthor),
    BookMetadata(pMetadata.year, "Unkown title", cUnknownAuthor),
    BookMetadata(pMetadata.year, cUnknownTitle, "Unknown autor"),
    BookMetadata(pMetadata.year, "Unkown title", "Unknown autor"),
  ]
  aUniqueVariants: list[BookMetadata] = []
  for vVariant in aVariants:
    if vVariant not in aUniqueVariants:
      aUniqueVariants.append(vVariant)

  for vVariant in aUniqueVariants:
    if fExistingSequences(pOutputDirectory, vVariant):
      return vVariant
  return pMetadata


def fAllocateFilename(
  pOutputDirectory: Path,
  pMetadata: BookMetadata,
) -> tuple[str, int | None, BookMetadata]:
  """Calcula el siguiente nombre de la familia sin crear ni sobrescribir."""
  vSelected = fSelectUnknownFamily(pOutputDirectory, pMetadata)
  vOccupied = fExistingSequences(pOutputDirectory, vSelected)
  vBaseFilename = (
    f"{vSelected.year} - {vSelected.title} [{vSelected.author}]{cExtension}"
  )
  if not vOccupied:
    if not (pOutputDirectory / vBaseFilename).exists():
      return vBaseFilename, None, vSelected
    vOccupied = [0]

  vSequence = max(vOccupied) + 1
  while True:
    vFilename = (
      f"{vSelected.year} - {vSelected.title} {vSequence:03d} "
      f"[{vSelected.author}]{cExtension}"
    )
    if not (pOutputDirectory / vFilename).exists():
      return vFilename, vSequence, vSelected
    vSequence += 1


def fResolveOutputFilename(
  pSourcePdf: Path,
  pOutputDirectory: Path,
  *,
  pYear: str | None = None,
  pTitle: str | None = None,
  pAuthor: str | None = None,
) -> FilenameResolution:
  """Resuelve metadatos y devuelve una ruta absoluta que todavía está libre."""
  pSourcePdf = pSourcePdf.expanduser().resolve()
  pOutputDirectory = pOutputDirectory.expanduser().resolve()

  if not pSourcePdf.is_file():
    raise ValueError(f"El PDF de entrada no existe: {pSourcePdf}")
  if pSourcePdf.suffix.casefold() != ".pdf":
    raise ValueError(f"El archivo de entrada no tiene extensión PDF: {pSourcePdf}")
  if not pOutputDirectory.is_dir():
    raise ValueError(
      f"El directorio de salida no existe o no es un directorio: "
      f"{pOutputDirectory}"
    )

  vMetadata = fResolveMetadata(
    pSourcePdf,
    pYear=pYear,
    pTitle=pTitle,
    pAuthor=pAuthor,
  )
  vFilename, vSequence, vSelected = fAllocateFilename(pOutputDirectory, vMetadata)
  vOutputPath = pOutputDirectory / vFilename

  return FilenameResolution(
    source_pdf=str(pSourcePdf),
    output_directory=str(pOutputDirectory),
    year=vSelected.year,
    title=vSelected.title,
    author=vSelected.author,
    filename=vFilename,
    output_path=str(vOutputPath),
    sequence=vSequence,
  )


def fBuildParser() -> argparse.ArgumentParser:
  vParser = argparse.ArgumentParser(
    description=(
      "Calcula un nombre LaTeX único con el formato "
      "'AAAA - Título [Autor].tex'. No crea ni sobrescribe archivos."
    )
  )
  vParser.add_argument("pdf", type=Path, help="PDF de entrada.")
  vParser.add_argument(
    "--output-dir",
    type=Path,
    required=True,
    help="Directorio existente donde se guardará el documento LaTeX.",
  )
  vParser.add_argument(
    "--year",
    help="Año de publicación confirmado; usa 0000 si no son cuatro cifras.",
  )
  vParser.add_argument(
    "--title",
    help="Título confirmado; usa 'Unknown title' si se omite y no está en el nombre.",
  )
  vParser.add_argument(
    "--author",
    help="Autor confirmado; usa 'Unknown author' si se omite y no está en el nombre.",
  )
  vParser.add_argument(
    "--json",
    action="store_true",
    help="Imprime todos los datos de la resolución en JSON.",
  )
  return vParser


def fMain(pArgv: list[str] | None = None) -> int:
  vParser = fBuildParser()
  vArgs = vParser.parse_args(pArgv)
  try:
    vResolution = fResolveOutputFilename(
      vArgs.pdf,
      vArgs.output_dir,
      pYear=vArgs.year,
      pTitle=vArgs.title,
      pAuthor=vArgs.author,
    )
  except (OSError, ValueError, RuntimeError) as vExc:
    print(f"ERROR: {vExc}", file=sys.stderr)
    return 2

  if vArgs.json:
    print(json.dumps(asdict(vResolution), ensure_ascii=False, indent=2))
  else:
    print(vResolution.output_path)
  return 0


if __name__ == "__main__":
  raise SystemExit(fMain())

#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3
"""Detecta idiomas probables de un PDF y propone modelos de Tesseract."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


cSchemaVersion = 1
cTokenPattern = re.compile(r"[^\W\d_]+", flags=re.UNICODE)
# Nombre de modelo aceptado por «tesseract --list-langs», incluidas las
# variantes de escritura como «script/Latin».
cModelName = re.compile(r"[A-Za-z0-9_]+(?:/[A-Za-z0-9_]+)*")

cLanguageProfilesRaw: dict[str, tuple[str, str]] = {
  "eng": (
    "inglés",
    "the and of to in is that for with on as are this from by be or an which "
    "not have has was were at it its their can will may chapter page book",
  ),
  "spa": (
    "español",
    "el la los las de del que y en un una unos unas para por con se es como "
    "al su sus esta este estos estas son no ha han más pero entre sobre libro "
    "capítulo página",
  ),
  "fra": (
    "francés",
    "le la les de des du et un une en que qui pour dans est avec par sur ce "
    "cette ces au aux sont pas plus mais entre livre chapitre page",
  ),
  "deu": (
    "alemán",
    "der die das und ist ein eine zu den von mit auf für des dem nicht im sich "
    "als auch es sind oder bei aus buch kapitel seite",
  ),
  "ita": (
    "italiano",
    "il lo la i gli le di del della e un una in che per con non si come da al "
    "nel sono più ma tra libro capitolo pagina",
  ),
  "por": (
    "portugués",
    "o a os as de do da dos das e um uma em que para por com na no se como "
    "é são não mais mas entre livro capítulo página",
  ),
  "cat": (
    "catalán",
    "el la els les de del dels i un una en que per amb no és són al com més "
    "però entre llibre capítol pàgina",
  ),
  "nld": (
    "neerlandés",
    "de het een en van dat in is op voor met als te die niet aan om uit zijn "
    "maar meer boek hoofdstuk pagina",
  ),
  "pol": (
    "polaco",
    "i w z na do że to jest nie się oraz od za dla jako po są przez ale więcej "
    "książka rozdział strona",
  ),
  "tur": (
    "turco",
    "ve bir bu için ile olan da de olarak çok daha ancak sonra değil vardır "
    "kitap bölüm sayfa",
  ),
  "rus": (
    "ruso",
    "и в не на что с по это для как из к от или при его их книга глава "
    "страница",
  ),
  "ukr": (
    "ucraniano",
    "і в не на що з по це для як із до від або при його їх книга розділ "
    "сторінка",
  ),
  "ell": (
    "griego",
    "και το η τα των σε είναι για με από που ως δεν ένα μια βιβλίο κεφάλαιο "
    "σελίδα",
  ),
  "ara": (
    "árabe",
    "في من على إلى أن هذا هذه التي الذي مع عن هو هي لا كتاب فصل صفحة",
  ),
}

cLanguageNames = {
  vCode: vName for vCode, (vName, vWords) in cLanguageProfilesRaw.items()
}
cLanguageNames.update(
  {
    "bul": "búlgaro",
    "srp": "serbio",
    "mkd": "macedonio",
    "fas": "persa",
    "urd": "urdu",
    "heb": "hebreo",
    "chi_sim": "chino simplificado",
    "chi_tra": "chino tradicional",
    "jpn": "japonés",
    "kor": "coreano",
    "hin": "hindi",
    "mar": "maratí",
    "nep": "nepalí",
    "san": "sánscrito",
    "ben": "bengalí",
    "tam": "tamil",
    "tha": "tailandés",
  }
)

cSignatures = {
  "spa": "ñ¿¡",
  "fra": "œç",
  "deu": "ßäöü",
  "por": "ãõ",
  "cat": "·",
  "pol": "ąćęłńóśźż",
  "tur": "ğış",
  "ukr": "іїєґ",
}

cScriptCandidates = {
  "cyrillic": ["rus", "ukr", "bul", "srp", "mkd"],
  "greek": ["ell"],
  "arabic": ["ara", "fas", "urd"],
  "hebrew": ["heb"],
  "han": ["chi_sim", "chi_tra", "jpn"],
  "japanese": ["jpn"],
  "korean": ["kor"],
  "hangul": ["kor"],
  "devanagari": ["hin", "mar", "nep", "san"],
  "bengali": ["ben"],
  "tamil": ["tam"],
  "thai": ["tha"],
}

cSpecialTesseractModels = {"osd", "equ", "snum"}


class DetectionError(RuntimeError):
  """Error controlado durante la detección."""


def fNormalizeWord(pWord: str) -> str:
  vDecomposed = unicodedata.normalize("NFKD", pWord.casefold())
  return "".join(
    vCharacter
    for vCharacter in vDecomposed
    if unicodedata.category(vCharacter) != "Mn"
  )


cLanguageProfiles = {
  vCode: {fNormalizeWord(vWord) for vWord in vWords.split()}
  for vCode, (vName, vWords) in cLanguageProfilesRaw.items()
}
cProfileFrequency: Counter[str] = Counter(
  vWord for vProfile in cLanguageProfiles.values() for vWord in vProfile
)


def fRunCommand(
  pCommand: list[str], *, pRequired: bool = True
) -> subprocess.CompletedProcess[str]:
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
    if pRequired:
      raise DetectionError(f"No se pudo ejecutar {pCommand[0]}: {vExc}") from vExc
    return subprocess.CompletedProcess(pCommand, 127, "", str(vExc))
  if pRequired and vResult.returncode != 0:
    vDetail = vResult.stderr.strip() or vResult.stdout.strip() or "sin detalles"
    raise DetectionError(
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


def fRequireTools(pNames: list[str]) -> None:
  aMissing = [vName for vName in pNames if shutil.which(vName) is None]
  if aMissing:
    raise DetectionError(
      "Faltan herramientas requeridas: " + ", ".join(sorted(aMissing))
    )


def fPdfPageCount(pPdfPath: Path) -> int:
  vOutput = fRunCommand(["pdfinfo", str(pPdfPath)]).stdout
  vMatch = re.search(r"^Pages:\s+(\d+)\s*$", vOutput, flags=re.MULTILINE)
  if not vMatch:
    raise DetectionError("No se pudo determinar el número de páginas.")
  return int(vMatch.group(1))


def fParsePageSpec(pSpecification: str, pTotalPages: int) -> list[int]:
  aPages: set[int] = set()
  for vRawPiece in pSpecification.split(","):
    vPiece = vRawPiece.strip()
    vRangeMatch = re.fullmatch(r"(\d+)-(\d+)", vPiece)
    vNumberMatch = re.fullmatch(r"\d+", vPiece)
    if vRangeMatch:
      vFirst, vLast = map(int, vRangeMatch.groups())
      if vFirst > vLast:
        raise DetectionError(f"Rango de páginas invertido: {vPiece}")
      aPages.update(range(vFirst, vLast + 1))
    elif vNumberMatch:
      aPages.add(int(vPiece))
    else:
      raise DetectionError(f"Selección de páginas no válida: {vPiece}")
  aInvalid = sorted(vPage for vPage in aPages if vPage < 1 or vPage > pTotalPages)
  if aInvalid:
    raise DetectionError(
      f"Páginas fuera del intervalo 1-{pTotalPages}: "
      + ", ".join(map(str, aInvalid))
    )
  return sorted(aPages)


def fSelectSamplePages(pTotalPages: int, pSampleCount: int) -> list[int]:
  if pTotalPages <= pSampleCount:
    return list(range(1, pTotalPages + 1))
  aPages = {
    max(1, min(pTotalPages, round((vIndex + 1) * pTotalPages / (pSampleCount + 1))))
    for vIndex in range(pSampleCount)
  }
  return sorted(aPages)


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
  return vResult.stdout.replace("\x0c", "").strip()


def fRenderPage(pPdfPath: Path, pPage: int, pDpi: int, pImagePath: Path) -> None:
  pImagePath.parent.mkdir(parents=True, exist_ok=True)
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
      str(pImagePath.with_suffix("")),
    ]
  )
  if not pImagePath.is_file():
    raise DetectionError(f"No se generó la imagen de la página {pPage}.")


def fInstalledTesseractLanguages() -> list[str]:
  if shutil.which("tesseract") is None:
    return []
  vResult = fRunCommand(["tesseract", "--list-langs"], pRequired=False)
  vCombined = vResult.stdout + "\n" + vResult.stderr
  aLanguages = {
    vLine.strip()
    for vLine in vCombined.splitlines()
    if cModelName.fullmatch(vLine.strip())
  }
  return sorted(aLanguages)


def fSelectBootstrapLanguages(
  pInstalled: list[str], pRequested: str | None
) -> str | None:
  aAvailable = [
    vCode
    for vCode in pInstalled
    if vCode not in cSpecialTesseractModels and not vCode.startswith("script")
  ]
  if pRequested:
    aCodes = [vCode.strip() for vCode in pRequested.split("+") if vCode.strip()]
    aMissing = sorted(set(aCodes) - set(pInstalled))
    if aMissing:
      raise DetectionError(
        "Los modelos de arranque solicitados no están instalados: "
        + ", ".join(aMissing)
      )
    return "+".join(aCodes)
  if not aAvailable:
    return None
  vPrioritized = (["eng"] if "eng" in aAvailable else []) + [
    vCode for vCode in aAvailable if vCode != "eng"
  ]
  return "+".join(vPrioritized[:6])


def fRunBootstrapOcr(pImagePath: Path, pLanguages: str | None) -> str:
  if not pLanguages:
    return ""
  vResult = fRunCommand(
    [
      "tesseract",
      str(pImagePath),
      "stdout",
      "-l",
      pLanguages,
      "--psm",
      "3",
    ],
    pRequired=False,
  )
  if vResult.returncode != 0:
    return ""
  return vResult.stdout.strip()


def fDetectScript(pImagePath: Path, pInstalled: list[str]) -> dict[str, Any] | None:
  if "osd" not in pInstalled:
    return None
  vResult = fRunCommand(
    ["tesseract", str(pImagePath), "stdout", "-l", "osd", "--psm", "0"],
    pRequired=False,
  )
  vCombined = vResult.stdout + "\n" + vResult.stderr
  vScriptMatch = re.search(r"^Script:\s*(.+?)\s*$", vCombined, flags=re.MULTILINE)
  vConfidenceMatch = re.search(
    r"^Script confidence:\s*([0-9.]+)\s*$", vCombined, flags=re.MULTILINE
  )
  if not vScriptMatch:
    return None
  return {
    "script": vScriptMatch.group(1).strip(),
    "confidence": float(vConfidenceMatch.group(1)) if vConfidenceMatch else None,
  }


def fLanguageScores(pText: str) -> list[dict[str, Any]]:
  aRawTokens = cTokenPattern.findall(pText)
  aTokens = [fNormalizeWord(vToken) for vToken in aRawTokens]
  dCounts = Counter(vToken for vToken in aTokens if vToken)
  vProfileCount = len(cLanguageProfiles)
  vLowered = pText.casefold()
  aScored: list[dict[str, Any]] = []

  for vCode, vProfile in cLanguageProfiles.items():
    vEvidence = sum(dCounts[vWord] for vWord in vProfile)
    vScore = sum(
      dCounts[vWord]
      * (1.0 + math.log((vProfileCount + 1) / cProfileFrequency[vWord]))
      for vWord in vProfile
    )
    vSignatureHits = sum(
      vLowered.count(vCharacter) for vCharacter in cSignatures.get(vCode, "")
    )
    vScore += vSignatureHits * 2.5
    aScored.append(
      {
        "code": vCode,
        "language": cLanguageNames[vCode],
        "score": round(vScore, 3),
        "evidence_words": vEvidence,
        "signature_hits": vSignatureHits,
      }
    )

  aScored.sort(key=lambda item: (vItem["score"], vItem["evidence_words"]), reverse=True)
  vTopScore = float(aScored[0]["score"]) if aScored else 0.0
  vSecondScore = float(aScored[1]["score"]) if len(aScored) > 1 else 0.0
  vTopEvidence = int(aScored[0]["evidence_words"]) if aScored else 0
  vMargin = (vTopScore - vSecondScore) / vTopScore if vTopScore else 0.0
  vVolume = min(vTopEvidence / 20.0, 1.0)
  vCoverage = min(vTopEvidence / max(len(aTokens), 1) / 0.18, 1.0)
  vOverallConfidence = 0.45 * vMargin + 0.35 * vVolume + 0.20 * vCoverage
  if vTopEvidence < 4 or vTopScore < 5.0:
    vOverallConfidence = min(vOverallConfidence, 0.30)

  for vItem in aScored:
    vRelative = float(vItem["score"]) / vTopScore if vTopScore else 0.0
    vItem["confidence"] = round(vOverallConfidence * vRelative, 3)
  return aScored[:5]


def fAnalyzeLanguages(pSamples: list[dict[str, Any]]) -> dict[str, Any]:
  vCombinedText = "\n\n".join(vSample["text"] for vSample in pSamples if vSample["text"])
  vAggregate = fLanguageScores(vCombinedText)
  dPageWinners: Counter[str] = Counter()
  dPageConfidences: dict[str, list[float]] = {}

  for vSample in pSamples:
    vScores = fLanguageScores(vSample["text"])
    vSample["language_candidates"] = vScores[:3]
    if (
      vScores
      and vScores[0]["confidence"] >= 0.55
      and vScores[0]["evidence_words"] >= 4
    ):
      dPageWinners[vScores[0]["code"]] += 1
      dPageConfidences.setdefault(vScores[0]["code"], []).append(
        float(vScores[0]["confidence"])
      )

  aDetected: list[dict[str, Any]] = []
  if vAggregate:
    vTop = vAggregate[0]
    if vTop["confidence"] >= 0.45 and vTop["evidence_words"] >= 5:
      vTopPageConfidence = max(dPageConfidences.get(vTop["code"], [0.0]))
      aDetected.append(
        {
          "code": vTop["code"],
          "language": vTop["language"],
          "confidence": round(
            max(float(vTop["confidence"]), vTopPageConfidence),
            3,
          ),
          "evidence_pages": dPageWinners[vTop["code"]],
          "basis": "perfil léxico",
        }
      )
      vTopScore = max(float(vTop["score"]), 0.001)
      for vCandidate in vAggregate[1:]:
        vCode = vCandidate["code"]
        if (
          dPageWinners[vCode] > 0
          and float(vCandidate["score"]) / vTopScore >= 0.30
          and vCandidate["confidence"] >= 0.35
        ):
          vCandidatePageConfidence = max(
            dPageConfidences.get(vCode, [0.0])
          )
          aDetected.append(
            {
              "code": vCode,
              "language": vCandidate["language"],
              "confidence": round(
                max(
                  float(vCandidate["confidence"]),
                  vCandidatePageConfidence,
                ),
                3,
              ),
              "evidence_pages": dPageWinners[vCode],
              "basis": "perfil léxico",
            }
          )

  dScriptCounts: Counter[str] = Counter(
    vSample["osd"]["script"].casefold()
    for vSample in pSamples
    if vSample.get("osd")
    and vSample["osd"].get("script")
    and (
      vSample["osd"].get("confidence") is None
      or vSample["osd"]["confidence"] >= 5.0
    )
  )
  aPossible: list[dict[str, Any]] = []
  if not aDetected and dScriptCounts:
    vScript, vOccurrences = dScriptCounts.most_common(1)[0]
    vCandidates = cScriptCandidates.get(vScript, [])
    aPossible = [
      {"code": vCode, "language": cLanguageNames.get(vCode, vCode)}
      for vCode in vCandidates
    ]
    if len(vCandidates) == 1:
      vCode = vCandidates[0]
      aDetected.append(
        {
          "code": vCode,
          "language": cLanguageNames.get(vCode, vCode),
          "confidence": 0.50,
          "evidence_pages": vOccurrences,
          "basis": f"escritura {vScript} detectada por OSD",
        }
      )

  vHighConfidence = bool(aDetected) and all(
    vLanguage["confidence"] >= 0.55 for vLanguage in aDetected
  )
  vStatus = "detected" if vHighConfidence else "needs-review"
  if not aDetected and not aPossible:
    vStatus = "undetermined"

  return {
    "status": vStatus,
    "detected_languages": aDetected,
    "possible_languages": aPossible,
    "aggregate_candidates": vAggregate,
    "detected_scripts": dict(dScriptCounts),
  }


def fOsRelease() -> dict[str, str]:
  vPath = Path("/etc/os-release")
  if not vPath.is_file():
    return {}
  dValues: dict[str, str] = {}
  for vLine in vPath.read_text(encoding="utf-8", errors="replace").splitlines():
    if "=" not in vLine or vLine.lstrip().startswith("#"):
      continue
    aKey, aValue = vLine.split("=", 1)
    dValues[aKey] = aValue.strip().strip('"')
  return dValues


def fSafeModelCode(pCode: str) -> str:
  if not re.fullmatch(r"[a-z0-9_]+", pCode):
    raise DetectionError(f"Código de idioma no válido: {pCode}")
  return pCode


def fAptPackageExists(pPackage: str) -> bool:
  if shutil.which("apt-cache") is None:
    return True
  vResult = fRunCommand(["apt-cache", "show", pPackage], pRequired=False)
  return vResult.returncode == 0 and bool(vResult.stdout.strip())


def fInstallationProposal(
  pMissingCodes: list[str], pTesseractInstalled: bool
) -> dict[str, Any]:
  vRelease = fOsRelease()
  vSystemId = vRelease.get("ID", "")
  dProposal: dict[str, Any] = {
    "system": vRelease.get("PRETTY_NAME") or sys.platform,
    "manager": "manual",
    "packages": [],
    "commands": [],
    "unavailable_packages": [],
    "requires_user_authorization": bool(pMissingCodes or not pTesseractInstalled),
    "automatic_installation_performed": False,
    "manual_models_url": "https://github.com/tesseract-ocr/tessdata",
  }
  aCodes = [fSafeModelCode(vCode) for vCode in pMissingCodes]

  if shutil.which("apt-get"):
    aPackages = []
    if not pTesseractInstalled:
      aPackages.append("tesseract-ocr")
    for vCode in aCodes:
      vPackage = "tesseract-ocr-" + vCode.replace("_", "-")
      if fAptPackageExists(vPackage):
        aPackages.append(vPackage)
      else:
        dProposal["unavailable_packages"].append(vPackage)
    dProposal.update({"manager": "apt", "packages": aPackages})
    if aPackages:
      dProposal["commands"] = [
        "sudo apt-get update",
        "sudo apt-get install " + " ".join(aPackages),
      ]
  elif shutil.which("dnf"):
    aPackages = ([] if pTesseractInstalled else ["tesseract"]) + [
      "tesseract-langpack-" + vCode for vCode in aCodes
    ]
    dProposal.update(
      {
        "manager": "dnf",
        "packages": aPackages,
        "commands": ["sudo dnf install " + " ".join(aPackages)]
        if aPackages
        else [],
      }
    )
  elif shutil.which("pacman"):
    aPackages = ([] if pTesseractInstalled else ["tesseract"]) + [
      "tesseract-data-" + vCode for vCode in aCodes
    ]
    dProposal.update(
      {
        "manager": "pacman",
        "packages": aPackages,
        "commands": ["sudo pacman -S " + " ".join(aPackages)]
        if aPackages
        else [],
      }
    )
  elif shutil.which("apk"):
    aPackages = ([] if pTesseractInstalled else ["tesseract-ocr"]) + [
      "tesseract-ocr-data-" + vCode for vCode in aCodes
    ]
    dProposal.update(
      {
        "manager": "apk",
        "packages": aPackages,
        "commands": ["sudo apk add " + " ".join(aPackages)]
        if aPackages
        else [],
      }
    )
  elif shutil.which("brew") or sys.platform == "darwin":
    aPackages = ([] if pTesseractInstalled else ["tesseract"]) + (
      ["tesseract-lang"] if aCodes else []
    )
    dProposal.update(
      {
        "manager": "brew",
        "packages": aPackages,
        "commands": ["brew install " + " ".join(aPackages)]
        if aPackages
        else [],
      }
    )
  else:
    dProposal["manager"] = "manual"

  dProposal["os_id"] = vSystemId
  return dProposal


def fPrepareWorkdir(pWorkdir: Path) -> None:
  if pWorkdir.exists() and any(pWorkdir.iterdir()):
    raise DetectionError(
      f"El directorio de trabajo no está vacío: {pWorkdir}. Elegir otro."
    )
  pWorkdir.mkdir(parents=True, exist_ok=True)
  (pWorkdir / "samples").mkdir(parents=True, exist_ok=True)


def fRelativePath(pPath: Path, pWorkdir: Path) -> str:
  return pPath.relative_to(pWorkdir).as_posix()


def fParseArguments() -> argparse.Namespace:
  vParser = argparse.ArgumentParser(
    description=(
      "Muestrea un PDF, detecta sus idiomas probables y propone los modelos "
      "de Tesseract ausentes sin instalarlos."
    )
  )
  vParser.add_argument("pdf", type=Path, help="PDF de entrada; nunca se modifica.")
  vParser.add_argument(
    "--workdir",
    required=True,
    type=Path,
    help="Directorio nuevo para muestras e informe JSON.",
  )
  vParser.add_argument(
    "--pages",
    help="Páginas PDF concretas, por ejemplo 20,80,140-142.",
  )
  vParser.add_argument(
    "--sample-count",
    type=int,
    default=8,
    help="Número de muestras interiores distribuidas (por omisión: 8).",
  )
  vParser.add_argument(
    "--dpi",
    type=int,
    default=180,
    help="Resolución de las muestras visuales (por omisión: 180).",
  )
  vParser.add_argument(
    "--bootstrap-lang",
    help="Modelos ya instalados para OCR preliminar, por ejemplo eng+spa.",
  )
  vParser.add_argument(
    "--confirmed-lang",
    help=(
      "Códigos confirmados visualmente, por ejemplo spa+eng. "
      "Usar solo después de revisar las muestras."
    ),
  )
  vParser.add_argument(
    "--min-embedded-words",
    type=int,
    default=30,
    help="Palabras incrustadas mínimas antes de evitar el OCR preliminar.",
  )
  vParser.add_argument(
    "--json",
    action="store_true",
    help="Imprime el informe JSON además de guardarlo.",
  )
  return vParser.parse_args()


def fPrintReport(pReport: dict[str, Any], pReportPath: Path) -> None:
  vAnalysis = pReport["analysis"]
  print("Detección de idiomas del PDF")
  print(f"Páginas muestreadas: {', '.join(map(str, pReport['sampled_pages']))}")
  print(f"Estado: {vAnalysis['status']}")
  if vAnalysis["detected_languages"]:
    for vLanguage in vAnalysis["detected_languages"]:
      print(
        f"- {vLanguage['language']} ({vLanguage['code']}), "
        f"confianza {vLanguage['confidence']:.0%}"
      )
  elif vAnalysis["possible_languages"]:
    vOptions = ", ".join(
      f"{vItem['language']} ({vItem['code']})"
      for vItem in vAnalysis["possible_languages"]
    )
    print(f"Idiomas posibles según la escritura: {vOptions}")
  else:
    print("No se pudo determinar un idioma con confianza.")

  vMissing = pReport["missing_tesseract_languages"]
  if vMissing:
    print("Modelos de Tesseract ausentes: " + ", ".join(vMissing))
    vProposal = pReport["installation_proposal"]
    if vProposal["commands"]:
      print("Propuesta de instalación; no se ha ejecutado:")
      for vCommand in vProposal["commands"]:
        print(f"  {vCommand}")
    else:
      print(
        "No se encontró un paquete local verificable; consultar "
        f"{vProposal['manual_models_url']}."
      )
  elif vAnalysis["status"] == "detected" and vAnalysis["detected_languages"]:
    print("Todos los modelos detectados están instalados.")
  else:
    print("No se evalúan modelos hasta confirmar el idioma.")
  print(f"Informe: {pReportPath}")


def fMain() -> int:
  vArguments = fParseArguments()
  try:
    vPdfPath = vArguments.pdf.expanduser().resolve()
    vWorkdir = vArguments.workdir.expanduser().resolve()
    if not vPdfPath.is_file() or vPdfPath.suffix.lower() != ".pdf":
      raise DetectionError(f"No existe un PDF válido: {vPdfPath}")
    if vArguments.sample_count < 1 or vArguments.sample_count > 30:
      raise DetectionError("--sample-count debe estar entre 1 y 30.")
    if vArguments.dpi < 72 or vArguments.dpi > 600:
      raise DetectionError("--dpi debe estar entre 72 y 600.")
    if vArguments.min_embedded_words < 1:
      raise DetectionError("--min-embedded-words debe ser positivo.")
    if vPdfPath == vWorkdir or vWorkdir in vPdfPath.parents:
      raise DetectionError("El directorio de trabajo no puede contener el PDF.")

    fRequireTools(["pdfinfo", "pdftotext", "pdftoppm"])
    fPrepareWorkdir(vWorkdir)
    vTotalPages = fPdfPageCount(vPdfPath)
    vPages = (
      fParsePageSpec(vArguments.pages, vTotalPages)
      if vArguments.pages
      else fSelectSamplePages(vTotalPages, vArguments.sample_count)
    )
    vInstalled = fInstalledTesseractLanguages()
    vBootstrap = fSelectBootstrapLanguages(vInstalled, vArguments.bootstrap_lang)

    aSamples: list[dict[str, Any]] = []
    for vPage in vPages:
      vLabel = f"page-{vPage:04d}"
      vImagePath = vWorkdir / "samples" / f"{vLabel}.png"
      vTextPath = vWorkdir / "samples" / f"{vLabel}.txt"
      fRenderPage(vPdfPath, vPage, vArguments.dpi, vImagePath)
      vEmbedded = fExtractEmbeddedText(vPdfPath, vPage)
      vEmbeddedWords = len(cTokenPattern.findall(vEmbedded))
      if vEmbeddedWords >= vArguments.min_embedded_words:
        vText = vEmbedded
        vSource = "embedded"
      else:
        vPreliminary = fRunBootstrapOcr(vImagePath, vBootstrap)
        vText = vPreliminary or vEmbedded
        vSource = "bootstrap-ocr" if vPreliminary else "embedded-short"
      fAtomicWriteText(vTextPath, vText + ("\n" if vText else ""))
      vOsd = fDetectScript(vImagePath, vInstalled)
      aSamples.append(
        {
          "page": vPage,
          "source": vSource,
          "characters": len(vText),
          "words": len(cTokenPattern.findall(vText)),
          "image": fRelativePath(vImagePath, vWorkdir),
          "text_file": fRelativePath(vTextPath, vWorkdir),
          "text": vText,
          "osd": vOsd,
        }
      )
      print(f"[muestra] página {vPage}/{vTotalPages}: {vSource}", flush=True)

    vAnalysis = fAnalyzeLanguages(aSamples)
    aConfirmedCodes: list[str] = []
    if vArguments.confirmed_lang:
      aConfirmedCodes = [
        fSafeModelCode(vCode.strip())
        for vCode in vArguments.confirmed_lang.split("+")
        if vCode.strip()
      ]
      if not aConfirmedCodes:
        raise DetectionError("--confirmed-lang no puede estar vacío.")
      vAnalysis["automatic_status"] = vAnalysis["status"]
      vAnalysis["automatic_detected_languages"] = vAnalysis["detected_languages"]
      vAnalysis["status"] = "detected"
      vAnalysis["detected_languages"] = [
        {
          "code": vCode,
          "language": cLanguageNames.get(vCode, vCode),
          "confidence": 1.0,
          "evidence_pages": len(aSamples),
          "basis": "confirmación visual proporcionada",
        }
        for vCode in dict.fromkeys(aConfirmedCodes)
      ]
      vAnalysis["confirmed_by_operator"] = True
    vDetectedCodes = [
      vLanguage["code"] for vLanguage in vAnalysis["detected_languages"]
    ] if vAnalysis["status"] == "detected" else []
    aMissing = sorted(set(vDetectedCodes) - set(vInstalled))
    vProposal = fInstallationProposal(
      aMissing, pTesseractInstalled=shutil.which("tesseract") is not None
    )
    aReportSamples = []
    for vSample in aSamples:
      dReportSample = dict(vSample)
      dReportSample.pop("text", None)
      aReportSamples.append(dReportSample)
    dReport = {
      "schema_version": cSchemaVersion,
      "generated_at": datetime.now(timezone.utc).isoformat(),
      "source_pdf": str(vPdfPath),
      "total_pdf_pages": vTotalPages,
      "sampled_pages": vPages,
      "bootstrap_ocr_languages": vBootstrap,
      "installed_tesseract_languages": vInstalled,
      "analysis": vAnalysis,
      "confirmed_language_override": vArguments.confirmed_lang,
      "recommended_ocr_lang": "+".join(vDetectedCodes) if vDetectedCodes else None,
      "missing_tesseract_languages": aMissing,
      "installation_proposal": vProposal,
      "automatic_installation_performed": False,
      "samples": aReportSamples,
    }
    vReportPath = vWorkdir / "language-report.json"
    fAtomicWriteJson(vReportPath, dReport)
    fPrintReport(dReport, vReportPath)
    if vArguments.json:
      print(json.dumps(dReport, ensure_ascii=False, indent=2, sort_keys=True))

    if vAnalysis["status"] != "detected":
      return 4
    if aMissing:
      return 3
    return 0
  except (DetectionError, OSError, UnicodeError, json.JSONDecodeError) as vExc:
    print(f"Error: {vExc}", file=sys.stderr)
    return 2


if __name__ == "__main__":
  raise SystemExit(fMain())

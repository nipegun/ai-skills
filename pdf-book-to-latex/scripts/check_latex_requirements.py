#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3
"""Comprueba los requisitos de LaTeX de la skill y propone los que faltan."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


cSchemaVersion = 1
cEngines = ("lualatex", "xelatex", "pdflatex")
cUnicodeEngines = frozenset({"lualatex", "xelatex"})
cCompilationTimeout = 120

# Texto con el que se sustituye el listado de ejemplo de la plantilla. Ejercita
# las equivalencias «literate» de listings, que son el motivo más frecuente de
# que una transcripción en español no compile con pdfLaTeX.
cProbeListing = (
  "; Cálculo del índice de la señal — «núm. 3»… 100 °C, 25 €, 1ª, Muñoz\n"
  "MOVE.B  (A0)+,D0   ; carga el byte número N"
)
cProbeProse = "Prueba de compilación con acentos: función, añadir, ¿qué?, 85\\%."
cTemplateListingMark = "REPLACE WITH ORIGINAL SOURCE CODE."
cTemplateProseMark = "Sustituir este texto por la transcripción fiel del libro."

cFallbackTemplate = r"""\documentclass[11pt,oneside]{book}
\usepackage{iftex}
\ifPDFTeX
  \usepackage[T1]{fontenc}
  \usepackage[utf8]{inputenc}
\else
  \usepackage{fontspec}
\fi
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{longtable}
\usepackage{listings}
\usepackage[hidelinks]{hyperref}
\begin{document}
\chapter{Prueba}
""" + cTemplateProseMark + r"""
\begin{lstlisting}
""" + cTemplateListingMark + r"""
\end{lstlisting}
\end{document}
"""


class RequirementError(RuntimeError):
  """Error controlado durante la comprobación."""


@dataclass(frozen=True)
class Requirement:
  """Un archivo que la skill necesita y el paquete que lo aporta."""

  name: str
  probe: str
  purpose: str
  scope: str  # always, pdftex o unicode
  optional: bool
  packages: dict[str, str]


# Los nombres de paquete se agrupan por gestor. Muchos comparten colección, y
# la propuesta final los deduplica conservando el orden de aparición.
cLatexBase = {
  "apt": "texlive-latex-base",
  "dnf": "texlive-collection-latex",
  "pacman": "texlive-latex",
  "apk": "texlive",
  "tlmgr": "latex",
}
cLatexRecommended = {
  "apt": "texlive-latex-recommended",
  "dnf": "texlive-collection-latexrecommended",
  "pacman": "texlive-latexrecommended",
  "apk": "texlive",
  "tlmgr": "collection-latexrecommended",
}
cLatexExtra = {
  "apt": "texlive-latex-extra",
  "dnf": "texlive-collection-latexextra",
  "pacman": "texlive-latexextra",
  "apk": "texmf-dist-latexextra",
  "tlmgr": "collection-latexextra",
}
cLuatex = {
  "apt": "texlive-luatex",
  "dnf": "texlive-luatex",
  "pacman": "texlive-luatex",
  "apk": "texlive-luatex",
  "tlmgr": "luaotfload",
}
cXetex = {
  "apt": "texlive-xetex",
  "dnf": "texlive-xetex",
  "pacman": "texlive-xetex",
  "apk": "texlive-xetex",
  "tlmgr": "xetex",
}
cFonts = {
  "apt": "fonts-dejavu",
  "dnf": "dejavu-fonts-all",
  "pacman": "ttf-dejavu",
  "apk": "font-dejavu",
}

cRequirements: tuple[Requirement, ...] = (
  Requirement(
    "iftex", "iftex.sty", "elige la rama del preámbulo según el motor",
    "always", False, cLatexBase,
  ),
  Requirement(
    "graphicx", "graphicx.sty", "inserta las figuras del libro",
    "always", False, cLatexBase,
  ),
  Requirement(
    "longtable", "longtable.sty", "compone tablas que cruzan páginas",
    "always", False, cLatexBase,
  ),
  Requirement(
    "tools", "tabularx.sty", "compone tablas de ancho fijo",
    "always", True, cLatexBase,
  ),
  Requirement(
    "fontenc", "fontenc.sty", "codificación de fuente con pdfLaTeX",
    "pdftex", False, cLatexBase,
  ),
  Requirement(
    "inputenc", "inputenc.sty", "entrada UTF-8 con pdfLaTeX",
    "pdftex", False, cLatexBase,
  ),
  Requirement(
    "booktabs", "booktabs.sty", "filetes de las tablas",
    "always", False, cLatexRecommended,
  ),
  Requirement(
    "listings", "listings.sty", "reproduce el código del libro literalmente",
    "always", False, cLatexRecommended,
  ),
  Requirement(
    "hyperref", "hyperref.sty", "enlaces internos y referencias cruzadas",
    "always", False, cLatexRecommended,
  ),
  Requirement(
    "babel", "babel.sty", "reglas del idioma confirmado del libro",
    "always", False, cLatexRecommended,
  ),
  Requirement(
    "fontspec", "fontspec.sty", "fuentes OpenType con LuaLaTeX o XeLaTeX",
    "unicode", False, cLatexRecommended,
  ),
  Requirement(
    "polyglossia", "polyglossia.sty", "alternativa a babel con LuaLaTeX o XeLaTeX",
    "unicode", True, cLatexExtra,
  ),
  Requirement(
    "minted", "minted.sty", "resaltado de código como alternativa a listings",
    "always", True, cLatexExtra,
  ),
  Requirement(
    "luaotfload", "luaotfload-main.lua",
    "carga de fuentes de LuaLaTeX; sin él fontspec aborta la compilación",
    "unicode", False, cLuatex,
  ),
)

cEnginePackages = {
  "pdflatex": cLatexBase,
  "lualatex": cLuatex,
  "xelatex": cXetex,
}

# Fuentes que la plantilla declara en su rama Unicode.
cTemplateFonts = ("DejaVu Serif", "DejaVu Sans", "DejaVu Sans Mono")

# Los motores nombran el archivo que no encuentran; sirve para proponer un
# paquete que no figure en la lista fija de requisitos.
cMissingFile = re.compile(
  r"(?:File|Archivo) [`'\"]([\w./+-]+)['\"]? not found|"
  r"can't find file [`'\"]([\w./+-]+)['\"]",
  re.IGNORECASE,
)


def fRunCommand(
  pCommand: list[str],
  *,
  pRequired: bool = True,
  pTimeout: int | None = None,
  pCwd: Path | None = None,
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
      timeout=pTimeout,
      cwd=pCwd,
    )
  except OSError as vExc:
    if pRequired:
      raise RequirementError(f"No se pudo ejecutar {pCommand[0]}: {vExc}") from vExc
    return subprocess.CompletedProcess(pCommand, 127, "", str(vExc))
  except subprocess.TimeoutExpired:
    return subprocess.CompletedProcess(pCommand, 124, "", "tiempo agotado")
  if pRequired and vResult.returncode != 0:
    vDetail = vResult.stderr.strip() or vResult.stdout.strip() or "sin detalles"
    raise RequirementError(
      f"Falló {pCommand[0]} (código {vResult.returncode}): {vDetail}"
    )
  return vResult


def fAtomicWriteJson(pPath: Path, pValue: Any) -> None:
  pPath.parent.mkdir(parents=True, exist_ok=True)
  vDescriptor, vTemporaryName = tempfile.mkstemp(
    prefix=f".{pPath.name}.", dir=pPath.parent
  )
  try:
    with os.fdopen(vDescriptor, "w", encoding="utf-8", newline="\n") as vHandle:
      vHandle.write(
        json.dumps(pValue, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
      )
    os.replace(vTemporaryName, pPath)
  except BaseException:
    try:
      os.unlink(vTemporaryName)
    except FileNotFoundError:
      pass
    raise


def fLocateFiles(pProbes: list[str]) -> dict[str, str | None]:
  """Resuelve cada archivo con kpsewhich en una sola llamada."""
  dLocated: dict[str, str | None] = {vProbe: None for vProbe in pProbes}
  if shutil.which("kpsewhich") is None:
    return dLocated
  vResult = fRunCommand(["kpsewhich", *pProbes], pRequired=False)
  for vLine in vResult.stdout.splitlines():
    vPath = vLine.strip()
    if vPath and Path(vPath).name in dLocated:
      dLocated[Path(vPath).name] = vPath
  return dLocated


def fInstalledFonts() -> set[str] | None:
  """Devuelve las familias instaladas, o None si no se puede consultar."""
  if shutil.which("fc-list") is None:
    return None
  vResult = fRunCommand(["fc-list", ":", "family"], pRequired=False)
  if vResult.returncode != 0:
    return None
  aFamilies: set[str] = set()
  for vLine in vResult.stdout.splitlines():
    for vFamily in vLine.split(","):
      if vFamily.strip():
        aFamilies.add(vFamily.strip())
  return aFamilies


def fBuildProbeDocument(pTemplatePath: Path | None) -> str:
  """Crea el documento de prueba a partir de la plantilla de la skill."""
  if pTemplatePath is not None and pTemplatePath.is_file():
    vText = pTemplatePath.read_text(encoding="utf-8")
  else:
    vText = cFallbackTemplate
  return vText.replace(cTemplateListingMark, cProbeListing).replace(
    cTemplateProseMark, cProbeProse
  )


def fMissingFileFrom(pDetail: str) -> str | None:
  """Extrae del diagnóstico el archivo que el motor no encontró."""
  vMatch = cMissingFile.search(pDetail)
  if vMatch is None:
    return None
  return vMatch.group(1) or vMatch.group(2)


def fCompilationFailure(pOutput: str) -> str:
  """Extrae el primer error del motor, o un resumen de las últimas líneas."""
  vMatch = re.search(r"^(?:.*?:\d+:\s*)?(![^\r\n]*|.*?Error[^\r\n]*)$", pOutput, re.M)
  if vMatch:
    return vMatch.group(1).strip()
  aLines = [vLine for vLine in pOutput.strip().splitlines() if vLine.strip()]
  return aLines[-1].strip() if aLines else "el motor terminó sin diagnóstico"


def fTestEngine(pEngine: str, pDocument: str) -> tuple[bool, str | None]:
  """Compila el documento de prueba y dice si el motor sirve tal cual está."""
  with tempfile.TemporaryDirectory(prefix=f"pdf-book-to-latex-{pEngine}-") as vWork:
    vDirectory = Path(vWork)
    vSource = vDirectory / "prueba.tex"
    vSource.write_text(pDocument, encoding="utf-8")
    vResult = fRunCommand(
      [
        pEngine,
        "-interaction=nonstopmode",
        "-halt-on-error",
        "-file-line-error",
        vSource.name,
      ],
      pRequired=False,
      pTimeout=cCompilationTimeout,
      pCwd=vDirectory,
    )
    if vResult.returncode == 124:
      return False, f"se agotaron los {cCompilationTimeout} segundos de prueba"
    if vResult.returncode != 0:
      return False, fCompilationFailure(vResult.stdout + vResult.stderr)
    if not (vDirectory / "prueba.pdf").is_file():
      return False, "el motor terminó sin generar el PDF de prueba"
  return True, None


def fAptPackageExists(pPackage: str) -> bool:
  if shutil.which("apt-cache") is None:
    return True
  vResult = fRunCommand(["apt-cache", "show", pPackage], pRequired=False)
  return vResult.returncode == 0 and bool(vResult.stdout.strip())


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


def fDetectManager() -> str:
  for vManager, vProgram in (
    ("apt", "apt-get"),
    ("dnf", "dnf"),
    ("pacman", "pacman"),
    ("apk", "apk"),
    ("brew", "brew"),
  ):
    if shutil.which(vProgram):
      return vManager
  return "brew" if sys.platform == "darwin" else "manual"


def fInstallCommand(pManager: str, pPackages: list[str]) -> list[str]:
  if not pPackages:
    return []
  vJoined = " ".join(pPackages)
  return {
    "apt": ["sudo apt-get update", f"sudo apt-get install {vJoined}"],
    "dnf": [f"sudo dnf install {vJoined}"],
    "pacman": [f"sudo pacman -S {vJoined}"],
    "apk": [f"sudo apk add {vJoined}"],
    "brew": [f"brew install {vJoined}"],
  }.get(pManager, [])


def fInstallationProposal(
  pMissing: list[dict[str, Any]], pMissingEngines: list[str]
) -> dict[str, Any]:
  """Reúne los paquetes que faltan sin ejecutar ninguna instalación."""
  vManager = fDetectManager()
  aSources: list[dict[str, str]] = [cEnginePackages[vName] for vName in pMissingEngines]
  aSources.extend(vItem["packages"] for vItem in pMissing)

  aPackages: list[str] = []
  aUnavailable: list[str] = []
  for vMapping in aSources:
    vPackage = vMapping.get(vManager)
    if vPackage is None:
      if vManager == "brew" and "mactex" not in aPackages:
        aPackages.append("mactex")
      continue
    if vPackage in aPackages or vPackage in aUnavailable:
      continue
    if vManager == "apt" and not fAptPackageExists(vPackage):
      aUnavailable.append(vPackage)
      continue
    aPackages.append(vPackage)

  aTlmgrPackages = [
    vMapping["tlmgr"] for vMapping in aSources if "tlmgr" in vMapping
  ]
  aTlmgrUnique: list[str] = []
  for vPackage in aTlmgrPackages:
    if vPackage not in aTlmgrUnique:
      aTlmgrUnique.append(vPackage)

  dProposal: dict[str, Any] = {
    "system": fOsRelease().get("PRETTY_NAME") or sys.platform,
    "manager": vManager,
    "packages": aPackages,
    "commands": fInstallCommand(vManager, aPackages),
    "unavailable_packages": aUnavailable,
    "requires_user_authorization": bool(aPackages or aTlmgrUnique),
    "automatic_installation_performed": False,
    "documentation_url": "https://tug.org/texlive/",
  }
  # tlmgr sirve en cualquier sistema con una instalación propia de TeX Live,
  # también cuando el gestor del sistema no ofrece el paquete.
  if aTlmgrUnique and shutil.which("tlmgr") is not None:
    dProposal["tlmgr_packages"] = aTlmgrUnique
    dProposal["tlmgr_commands"] = ["tlmgr install " + " ".join(aTlmgrUnique)]
  return dProposal


def fScopeOf(pEngine: str) -> str:
  return "unicode" if pEngine in cUnicodeEngines else "pdftex"


def fEvaluateRequirements(pScopes: set[str]) -> list[dict[str, Any]]:
  vLocated = fLocateFiles([vItem.probe for vItem in cRequirements])
  aEvaluated: list[dict[str, Any]] = []
  for vItem in cRequirements:
    vApplies = vItem.scope == "always" or vItem.scope in pScopes
    aEvaluated.append(
      {
        "name": vItem.name,
        "probe": vItem.probe,
        "purpose": vItem.purpose,
        "scope": vItem.scope,
        "optional": vItem.optional,
        "applies": vApplies,
        "found": vLocated[vItem.probe] is not None,
        "path": vLocated[vItem.probe],
        "packages": vItem.packages,
      }
    )
  return aEvaluated


def fParseArguments(pArgv: list[str] | None = None) -> argparse.Namespace:
  vParser = argparse.ArgumentParser(
    description=(
      "Comprueba los motores, paquetes y fuentes de LaTeX que necesita la "
      "skill y propone los que faltan sin instalarlos."
    )
  )
  vParser.add_argument(
    "--engine",
    choices=("auto", *cEngines),
    default="auto",
    help="Motor que se va a usar; auto comprueba los tres.",
  )
  vParser.add_argument(
    "--workdir",
    type=Path,
    help="Directorio donde guardar latex-report.json; se crea si no existe.",
  )
  vParser.add_argument(
    "--template",
    type=Path,
    help="Plantilla que se compila como prueba; por omisión la de la skill.",
  )
  vParser.add_argument(
    "--skip-engine-test",
    action="store_true",
    help="No compila nada; solo comprueba que los archivos existen.",
  )
  vParser.add_argument(
    "--json",
    action="store_true",
    help="Imprime el informe completo en JSON.",
  )
  return vParser.parse_args(pArgv)


def fDefaultTemplate() -> Path:
  return Path(__file__).resolve().parent.parent / "assets" / "plantilla-libro.tex"


def fPrintReport(pReport: dict[str, Any]) -> None:
  print("Requisitos de LaTeX de la skill")

  print("Motores:")
  for vName, vEngine in pReport["engines"].items():
    if not vEngine["present"]:
      print(f"- {vName}: no instalado")
    elif vEngine["usable"] is None:
      print(f"- {vName}: instalado; sin comprobar")
    elif vEngine["usable"]:
      print(f"- {vName}: instalado y funcional")
    else:
      print(f"- {vName}: instalado pero inservible; {vEngine['detail']}")

  vMissingRequired = pReport["missing_required"]
  vMissingOptional = pReport["missing_optional"]
  aBlocking = {vItem["name"] for vItem in pReport["blocking_requirements"]}
  if vMissingRequired:
    print("Paquetes obligatorios ausentes:")
    for vItem in vMissingRequired:
      vMarca = "impide compilar" if vItem["name"] in aBlocking else "otras vías"
      print(f"- {vItem['name']} ({vItem['probe']}, {vMarca}): {vItem['purpose']}")
  else:
    print("Todos los paquetes obligatorios están instalados.")
  if vMissingOptional:
    print(
      "Paquetes opcionales ausentes: "
      + ", ".join(vItem["name"] for vItem in vMissingOptional)
    )
  if pReport["missing_fonts"]:
    print("Fuentes de la plantilla ausentes: " + ", ".join(pReport["missing_fonts"]))

  vProposal = pReport["installation_proposal"]
  if vProposal.get("unlisted_missing_files"):
    print(
      "Archivos que el motor no encontró: "
      + ", ".join(vProposal["unlisted_missing_files"])
    )
  if (
    vProposal["commands"]
    or vProposal.get("tlmgr_commands")
    or vProposal.get("lookup_commands")
  ):
    print("Propuesta de instalación; no se ha ejecutado nada:")
    for vCommand in vProposal["commands"]:
      print(f"  {vCommand}")
    for vCommand in vProposal.get("tlmgr_commands", []):
      print(f"  {vCommand}")
    for vCommand in vProposal.get("lookup_commands", []):
      print(f"  {vCommand}   # localiza el paquete antes de instalarlo")
    if vProposal["unavailable_packages"]:
      print(
        "  Sin paquete verificable para: "
        + ", ".join(vProposal["unavailable_packages"])
      )
  elif pReport["status"] != "ready":
    print(
      "No se encontró un paquete local verificable; consultar "
      f"{vProposal['documentation_url']}."
    )

  if pReport["status"] == "ready":
    print(f"Estado: listo para compilar con {pReport['preferred_engine']}.")
  elif pReport["status"] == "usable":
    print(
      f"Estado: se puede compilar con {pReport['preferred_engine']}, pero este "
      "sistema no ofrece todas las vías. Si el libro necesita una de las que "
      "faltan, presentar la propuesta al usuario y esperar su autorización."
    )
  else:
    print(
      "Estado: incompleto; no hay ninguna vía de compilación disponible. "
      "Presentar la propuesta al usuario y esperar su autorización; no "
      "instalar nada por cuenta propia."
    )


def fMain(pArgv: list[str] | None = None) -> int:
  vArguments = fParseArguments(pArgv)
  try:
    vRequested = vArguments.engine
    vCandidates = list(cEngines) if vRequested == "auto" else [vRequested]

    vTemplatePath = vArguments.template or fDefaultTemplate()
    if vArguments.template is not None and not vTemplatePath.is_file():
      raise RequirementError(f"No existe la plantilla: {vTemplatePath}")
    vDocument = fBuildProbeDocument(vTemplatePath)

    dEngines: dict[str, dict[str, Any]] = {}
    for vName in vCandidates:
      vPresent = shutil.which(vName) is not None
      vUsable: bool | None = None
      vDetail: str | None = None
      if vPresent and not vArguments.skip_engine_test:
        vUsable, vDetail = fTestEngine(vName, vDocument)
      dEngines[vName] = {
        "present": vPresent,
        "usable": vUsable,
        "detail": vDetail,
        "path": shutil.which(vName),
      }

    # Un motor cuenta como utilizable si compiló la prueba; cuando no se
    # compila nada, basta con que esté instalado.
    aUsableEngines = [
      vName
      for vName, vEngine in dEngines.items()
      if vEngine["present"] and vEngine["usable"] is not False
    ]
    aMissingEngines = [vName for vName in vCandidates if not dEngines[vName]["present"]]
    vPreferred = aUsableEngines[0] if aUsableEngines else None

    vEvaluated = fEvaluateRequirements({fScopeOf(vName) for vName in vCandidates})
    aMissingRequired = [
      vItem
      for vItem in vEvaluated
      if vItem["applies"] and not vItem["optional"] and not vItem["found"]
    ]
    aMissingOptional = [
      vItem
      for vItem in vEvaluated
      if vItem["applies"] and vItem["optional"] and not vItem["found"]
    ]

    # Lo que impide trabajar es solo lo que necesita el motor preferido; el
    # resto describe las vías alternativas que este sistema no ofrece. Sin
    # ningún motor utilizable, todo lo solicitado bloquea la conversión.
    vBlockingEngines = [vPreferred] if vPreferred else vCandidates
    vBlockingScope = {"always"} | {fScopeOf(vName) for vName in vBlockingEngines}
    aBlockingRequirements = [
      vItem for vItem in aMissingRequired if vItem["scope"] in vBlockingScope
    ]

    vFamilies = fInstalledFonts()
    aMissingFonts: list[str] = []
    if vFamilies is not None and any(
      fScopeOf(vName) == "unicode" for vName in vCandidates
    ):
      aMissingFonts = [vFont for vFont in cTemplateFonts if vFont not in vFamilies]
    vBlockingFonts = (
      aMissingFonts if vPreferred in cUnicodeEngines else []
    )

    # Solo se propone instalar un motor cuando ninguno sirve: con uno
    # utilizable, la conversión puede continuar.
    vEnginesToPropose = aMissingEngines if not aUsableEngines else []
    vProposal = fInstallationProposal(aMissingRequired, vEnginesToPropose)
    if aMissingFonts and vProposal["manager"] in cFonts:
      vFontPackage = cFonts[vProposal["manager"]]
      if vFontPackage not in vProposal["packages"]:
        vProposal["packages"].append(vFontPackage)
        vProposal["commands"] = fInstallCommand(
          vProposal["manager"], vProposal["packages"]
        )

    aBrokenEngines = [
      vName for vName, vEngine in dEngines.items() if vEngine["usable"] is False
    ]

    # Un motor puede fallar por un archivo que no figura en la lista fija;
    # el propio diagnóstico lo nombra y permite proponerlo igualmente.
    aKnownProbes = {vItem.probe for vItem in cRequirements}
    aUnlistedFiles: list[str] = []
    for vName in aBrokenEngines:
      vArchivo = fMissingFileFrom(dEngines[vName]["detail"] or "")
      if vArchivo and vArchivo not in aKnownProbes and vArchivo not in aUnlistedFiles:
        aUnlistedFiles.append(vArchivo)
    if aUnlistedFiles:
      vProposal["unlisted_missing_files"] = aUnlistedFiles
      vProposal["requires_user_authorization"] = True
      if shutil.which("tlmgr") is not None:
        vProposal.setdefault("tlmgr_commands", []).extend(
          f"tlmgr install {Path(vArchivo).stem}" for vArchivo in aUnlistedFiles
        )
      elif vProposal["manager"] == "apt":
        vProposal["lookup_commands"] = [
          f"apt-file search {vArchivo}" for vArchivo in aUnlistedFiles
        ]
    if not aUsableEngines or aBlockingRequirements or vBlockingFonts:
      vStatus = "incomplete"
    elif aMissingRequired or aMissingFonts or aBrokenEngines or aMissingEngines:
      vStatus = "usable"
    else:
      vStatus = "ready"

    dReport = {
      "schema_version": cSchemaVersion,
      "generated_at": datetime.now(timezone.utc).isoformat(),
      "requested_engine": vRequested,
      "engines": dEngines,
      "usable_engines": aUsableEngines,
      "broken_engines": aBrokenEngines,
      "preferred_engine": vPreferred,
      "engine_test_performed": not vArguments.skip_engine_test,
      "template": str(vTemplatePath) if vTemplatePath.is_file() else None,
      "requirements": vEvaluated,
      "missing_required": aMissingRequired,
      "missing_optional": aMissingOptional,
      "blocking_requirements": aBlockingRequirements,
      "missing_fonts": aMissingFonts,
      "blocking_fonts": vBlockingFonts,
      "font_check_performed": vFamilies is not None,
      "installation_proposal": vProposal,
      "automatic_installation_performed": False,
      "status": vStatus,
    }

    if vArguments.workdir is not None:
      vWorkdir = vArguments.workdir.expanduser().resolve()
      vReportPath = vWorkdir / "latex-report.json"
      fAtomicWriteJson(vReportPath, dReport)
      dReport["report_path"] = str(vReportPath)

    fPrintReport(dReport)
    if vArguments.workdir is not None:
      print(f"Informe: {dReport['report_path']}")
    if vArguments.json:
      print(json.dumps(dReport, ensure_ascii=False, indent=2, sort_keys=True))

    return 0 if vStatus in {"ready", "usable"} else 3
  except (RequirementError, OSError, UnicodeError, json.JSONDecodeError) as vExc:
    print(f"Error: {vExc}", file=sys.stderr)
    return 2


if __name__ == "__main__":
  raise SystemExit(fMain())

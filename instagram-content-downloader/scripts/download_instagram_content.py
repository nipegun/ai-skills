#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3

import argparse
import json
import os
import re
import shlex
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, urlunparse

try:
  from PIL import Image
except ImportError:
  Image = None


cManifestFilename = "instagram-content-downloader.json"

cMediaExtensions = {
  ".avif",
  ".heic",
  ".jpeg",
  ".jpg",
  ".mp4",
  ".png",
  ".webp",
}

cChronologicalFilenamePattern = re.compile(
  r"^a([0-9]{4})m([0-9]{2})d([0-9]{2})h([0-9]{2})m([0-9]{2})s([0-9]{2})(?:-[a-z]+)?(?:~[0-9]+)?\.[^.]+$"
)

cOutputEnvironmentVariable = "INSTAGRAM_CONTENT_DOWNLOADER_OUTPUT"


def fParseArguments():
  vParser = argparse.ArgumentParser(
    description="Descarga fotos o contenido accesible de Instagram usando cookies del navegador."
  )
  vParser.add_argument("pUrl", nargs="?", help="URL de Instagram o nombre de usuario.")
  vParser.add_argument(
    "--output",
    default="./instagram-content",
    help="Carpeta base donde guardar las descargas.",
  )
  vParser.add_argument(
    "--browser",
    default="auto",
    help="Navegador para leer cookies: auto, firefox, chromium, chrome, brave, edge, opera, etc.",
  )
  vParser.add_argument(
    "--profile",
    default="",
    help="Perfil del navegador que contiene la sesión iniciada.",
  )
  vParser.add_argument(
    "--cookies-file",
    default="",
    help="Archivo cookies.txt alternativo. Si se indica, no se leen cookies del navegador.",
  )
  vParser.add_argument(
    "--section",
    default="photos",
    choices=["photos", "posts", "reels", "stories", "tagged", "highlights", "avatar", "profile", "as-provided"],
    help="Sección de Instagram que debe descargar gallery-dl.",
  )
  vParser.add_argument(
    "--include-videos",
    action="store_true",
    help="Incluye vídeos además de fotos.",
  )
  vParser.add_argument(
    "--metadata",
    action="store_true",
    help="Pide a gallery-dl que escriba metadatos JSON durante la descarga. Se borran al final salvo que se use --keep-json.",
  )
  vParser.add_argument(
    "--keep-json",
    action="store_true",
    help="Conserva los archivos JSON de metadatos generados por gallery-dl.",
  )
  vParser.add_argument(
    "--keep-webp",
    action="store_true",
    help="Conserva imágenes WEBP sin convertirlas a PNG.",
  )
  vParser.add_argument(
    "--postprocess-only",
    action="store_true",
    help="Solo borra JSON y convierte WEBP a PNG en la carpeta de salida, sin descargar nada.",
  )
  vParser.add_argument(
    "--rename-existing",
    action="store_true",
    help="Renombra imágenes y vídeos antiguos basados en IDs usando su fecha de subida, sin volver a descargarlos si están archivados.",
  )
  vParser.add_argument(
    "--dry-run",
    action="store_true",
    help="Simula la extracción sin descargar archivos.",
  )
  vParser.add_argument(
    "--verbose",
    action="store_true",
    help="Muestra información detallada de gallery-dl.",
  )
  vParser.add_argument(
    "--sleep-request",
    default="6-12",
    help="Pausa entre peticiones HTTP de extracción.",
  )
  vParser.add_argument(
    "--sleep",
    default="1-3",
    help="Pausa entre descargas de archivos.",
  )
  return vParser.parse_args()


def fNormalizeInputUrl(pUrl):
  vUrl = pUrl.strip()
  if not vUrl:
    raise ValueError("La URL o el nombre de usuario no puede estar vacío.")
  if "://" not in vUrl:
    vUrl = "https://www.instagram.com/" + vUrl.strip("/") + "/"
  return vUrl


def fBuildSectionUrl(pUrl, pSection):
  vUrl = fNormalizeInputUrl(pUrl)
  vParsed = urlparse(vUrl)
  if "instagram.com" not in vParsed.netloc:
    raise ValueError("La URL debe pertenecer a instagram.com.")
  if pSection == "as-provided":
    return vUrl

  aPathParts = [vPart for vPart in vParsed.path.split("/") if vPart]
  if not aPathParts:
    raise ValueError("No se ha encontrado un usuario o una ruta de Instagram en la URL.")

  if aPathParts[0] in ["p", "reel", "tv", "stories", "explore"]:
    return vUrl

  vUsername = aPathParts[0]
  if pSection == "profile":
    aNewPathParts = [vUsername]
  elif pSection == "avatar":
    aNewPathParts = [vUsername, "avatar"]
  elif pSection == "stories":
    aNewPathParts = ["stories", vUsername]
  else:
    aNewPathParts = [vUsername, pSection]

  vNewPath = "/" + "/".join(aNewPathParts) + "/"
  return urlunparse(("https", "www.instagram.com", vNewPath, "", "", ""))


def fDetectBrowser():
  dBrowserPaths = {
    "firefox": [Path.home() / ".mozilla" / "firefox"],
    "chromium": [Path.home() / ".config" / "chromium"],
    "chrome": [Path.home() / ".config" / "google-chrome"],
    "brave": [Path.home() / ".config" / "BraveSoftware" / "Brave-Browser"],
    "edge": [Path.home() / ".config" / "microsoft-edge"],
    "opera": [Path.home() / ".config" / "opera"],
  }
  for vBrowser, aPaths in dBrowserPaths.items():
    for vPath in aPaths:
      if vPath.exists():
        return vBrowser
  return "firefox"


def fBuildCookieSource(pBrowser, pProfile):
  vBrowser = fDetectBrowser() if pBrowser == "auto" else pBrowser
  vCookieSource = vBrowser + "/instagram.com"
  if pProfile:
    vCookieSource = vCookieSource + ":" + pProfile
  return vCookieSource


def fCheckGalleryDl():
  vCommand = [sys.executable, "-m", "gallery_dl", "--version"]
  vResult = subprocess.run(vCommand, capture_output=True, text=True, check=False)
  if vResult.returncode != 0:
    raise RuntimeError(
      "gallery-dl no está instalado. Instálalo con: python3 -m pip install gallery-dl --break-system-packages"
    )


def fCheckPillow():
  if Image is None:
    raise RuntimeError(
      "Pillow no está instalado. Instálalo con: python3 -m pip install Pillow --break-system-packages"
    )


def fBuildFilenameFormat(pFunctionName):
  vModulePath = Path(__file__).resolve().with_name("instagram_filename.py")
  return "\fM " + str(vModulePath) + ":" + pFunctionName


def fBuildCommand(pArguments, pOutputPath, pTargetUrl):
  vArchivePath = pOutputPath / ".gallery-dl-archive.sqlite3"
  aCommand = [
    sys.executable,
    "-m",
    "gallery_dl",
    "--no-input",
    "--destination",
    str(pOutputPath),
    "--download-archive",
    str(vArchivePath),
    "--retries",
    "6",
    "--sleep-request",
    pArguments.sleep_request,
    "--sleep",
    pArguments.sleep,
    "--sleep-429",
    "300",
    "--filename",
    fBuildFilenameFormat("fBuildInstagramFilename"),
  ]

  if pArguments.rename_existing:
    aCommand.extend([
      "--rename",
      fBuildFilenameFormat("fBuildInstagramLegacyPostprocessedFilename"),
      "--rename",
      fBuildFilenameFormat("fBuildInstagramLegacyFilename"),
    ])

  if pArguments.cookies_file:
    aCommand.extend(["--cookies", pArguments.cookies_file])
  else:
    aCommand.extend(["--cookies-from-browser", fBuildCookieSource(pArguments.browser, pArguments.profile)])

  if not pArguments.include_videos:
    aCommand.extend(["--filter", "extension in ('jpg','jpeg','png','webp','avif')"])

  if pArguments.metadata:
    aCommand.append("--write-metadata")

  if pArguments.dry_run:
    aCommand.append("--simulate")

  if pArguments.verbose:
    aCommand.append("--verbose")

  aCommand.append(pTargetUrl)
  return aCommand


def fRunCommand(pCommand):
  vPrintableCommand = " ".join(shlex.quote(vPart) for vPart in pCommand)
  print(vPrintableCommand)
  return subprocess.run(pCommand, check=False)


def fReadArchiveEntries(pArchivePath):
  if not pArchivePath.is_file():
    return []

  vConnection = None
  try:
    vConnection = sqlite3.connect(pArchivePath)
    aRows = vConnection.execute("SELECT entry FROM archive ORDER BY entry").fetchall()
    return [vRow[0] for vRow in aRows]
  finally:
    if vConnection is not None:
      vConnection.close()


def fRestoreArchiveFromManifests(pOutputPath, pArchivePath):
  vEntries = set()
  aManifestPaths = sorted(pOutputPath.rglob(cManifestFilename))
  for vManifestPath in aManifestPaths:
    try:
      dManifest = json.loads(vManifestPath.read_text(encoding="utf-8"))
      dDownloadArchive = dManifest.get("download_archive", {})
      aManifestEntries = dDownloadArchive.get("entries", [])
      if not isinstance(aManifestEntries, list):
        raise TypeError("download_archive.entries debe ser una lista.")
      vEntries.update(vEntry for vEntry in aManifestEntries if isinstance(vEntry, str) and vEntry)
    except (json.JSONDecodeError, OSError, TypeError) as vError:
      print("Aviso: no se pudo leer el manifiesto " + str(vManifestPath) + ": " + str(vError), file=sys.stderr)

  if not vEntries:
    return 0

  vConnection = None
  try:
    vConnection = sqlite3.connect(pArchivePath)
    vConnection.execute("CREATE TABLE IF NOT EXISTS archive (entry TEXT PRIMARY KEY) WITHOUT ROWID")
    vCountBefore = vConnection.execute("SELECT COUNT(*) FROM archive").fetchone()[0]
    vConnection.executemany(
      "INSERT OR IGNORE INTO archive (entry) VALUES (?)",
      [(vEntry,) for vEntry in sorted(vEntries)],
    )
    vConnection.commit()
    vCountAfter = vConnection.execute("SELECT COUNT(*) FROM archive").fetchone()[0]
    return vCountAfter - vCountBefore
  finally:
    if vConnection is not None:
      vConnection.close()


def fGetUploadTimestamp(pFilename):
  vMatch = cChronologicalFilenamePattern.match(pFilename)
  if vMatch is None:
    return None

  try:
    aDateParts = [int(vPart) for vPart in vMatch.groups()]
    vLocalTimezone = datetime.now().astimezone().tzinfo
    vUploadDate = datetime(*aDateParts, tzinfo=vLocalTimezone)
    return vUploadDate.isoformat()
  except ValueError:
    return None


def fBuildMediaInformation(pMediaPath):
  vExtension = pMediaPath.suffix.lower()
  dMediaInformation = {
    "filename": pMediaPath.name,
    "media_type": "video" if vExtension == ".mp4" else "image",
    "extension": vExtension.lstrip("."),
    "size_bytes": pMediaPath.stat().st_size,
  }
  vUploadTimestamp = fGetUploadTimestamp(pMediaPath.name)
  if vUploadTimestamp is not None:
    dMediaInformation["uploaded_at"] = vUploadTimestamp
  return dMediaInformation


def fFindMediaDirectories(pOutputPath):
  aMediaPaths = [
    vPath
    for vPath in pOutputPath.rglob("*")
    if vPath.is_file() and vPath.suffix.lower() in cMediaExtensions
  ]
  return sorted({vPath.parent for vPath in aMediaPaths})


def fWriteManifest(pMediaDirectory, pArchiveEntries):
  aMediaPaths = sorted(
    vPath
    for vPath in pMediaDirectory.iterdir()
    if vPath.is_file() and vPath.suffix.lower() in cMediaExtensions
  )
  ldMediaInformation = [fBuildMediaInformation(vPath) for vPath in aMediaPaths]
  dManifest = {
    "schema_version": 1,
    "account": pMediaDirectory.name,
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "download_archive": {
      "backend": "gallery-dl",
      "entry_count": len(pArchiveEntries),
      "entries": pArchiveEntries,
    },
    "media_count": len(ldMediaInformation),
    "media": ldMediaInformation,
  }
  vManifestPath = pMediaDirectory / cManifestFilename
  vTempPath = vManifestPath.with_name(vManifestPath.name + ".tmp")
  try:
    with vTempPath.open("w", encoding="utf-8") as vFile:
      json.dump(dManifest, vFile, ensure_ascii=False, indent=2)
      vFile.write("\n")
    os.replace(vTempPath, vManifestPath)
  finally:
    if vTempPath.exists():
      vTempPath.unlink()


def fWriteDownloadManifests(pOutputPath, pArchivePath):
  aArchiveEntries = fReadArchiveEntries(pArchivePath)
  aMediaDirectories = fFindMediaDirectories(pOutputPath)
  for vMediaDirectory in aMediaDirectories:
    fWriteManifest(vMediaDirectory, aArchiveEntries)
  return len(aMediaDirectories)


def fDeleteJsonFiles(pOutputPath):
  vDeletedCount = 0
  aJsonPaths = sorted({
    *pOutputPath.rglob("*.json"),
    *pOutputPath.rglob("*.JSON"),
  })
  for vJsonPath in aJsonPaths:
    if vJsonPath.name.lower() == cManifestFilename:
      continue
    try:
      vJsonPath.unlink()
      vDeletedCount += 1
    except FileNotFoundError:
      pass
  return vDeletedCount


def fPreparePngImage(pImage):
  if pImage.mode in ["RGBA", "LA"]:
    return pImage.convert("RGBA")
  if pImage.mode == "P" and "transparency" in pImage.info:
    return pImage.convert("RGBA")
  if pImage.mode != "RGB":
    return pImage.convert("RGB")
  return pImage.copy()


def fConvertWebpFile(pWebpPath):
  vPngPath = pWebpPath.with_suffix(".png")
  vTempPath = vPngPath.with_name(vPngPath.name + ".tmp")
  try:
    with Image.open(pWebpPath) as vImage:
      vPngImage = fPreparePngImage(vImage)
      try:
        vPngImage.save(vTempPath, "PNG")
      finally:
        vPngImage.close()
    os.replace(vTempPath, vPngPath)
    pWebpPath.unlink()
    return True
  finally:
    if vTempPath.exists():
      vTempPath.unlink()


def fConvertWebpFiles(pOutputPath):
  fCheckPillow()
  dResult = {
    "converted": 0,
    "failed": 0,
  }
  aWebpPaths = sorted(list(pOutputPath.rglob("*.webp")) + list(pOutputPath.rglob("*.WEBP")))
  for vWebpPath in aWebpPaths:
    try:
      if fConvertWebpFile(vWebpPath):
        dResult["converted"] += 1
    except Exception as vError:
      dResult["failed"] += 1
      print("Error al convertir WEBP a PNG: " + str(vWebpPath) + " -> " + str(vError), file=sys.stderr)
  return dResult


def fPostprocessDownloads(pOutputPath, pArchivePath, pArguments):
  dResult = {
    "converted_webp": 0,
    "failed_webp": 0,
    "deleted_json": 0,
    "written_manifests": 0,
  }

  if not pArguments.keep_webp:
    dWebpResult = fConvertWebpFiles(pOutputPath)
    dResult["converted_webp"] = dWebpResult["converted"]
    dResult["failed_webp"] = dWebpResult["failed"]

  if not pArguments.keep_json:
    dResult["deleted_json"] = fDeleteJsonFiles(pOutputPath)

  dResult["written_manifests"] = fWriteDownloadManifests(pOutputPath, pArchivePath)

  print("WEBP convertidos a PNG: " + str(dResult["converted_webp"]))
  print("Errores convirtiendo WEBP: " + str(dResult["failed_webp"]))
  print("JSON borrados: " + str(dResult["deleted_json"]))
  print("Manifiestos JSON escritos: " + str(dResult["written_manifests"]))
  return dResult


def fMain():
  vExitCode = 1
  try:
    vArguments = fParseArguments()
    vOutputPath = Path(vArguments.output).expanduser().resolve()
    vArchivePath = vOutputPath / ".gallery-dl-archive.sqlite3"
    vOutputPath.mkdir(parents=True, exist_ok=True)
    os.environ[cOutputEnvironmentVariable] = str(vOutputPath)

    if vArguments.postprocess_only:
      vRestoredCount = fRestoreArchiveFromManifests(vOutputPath, vArchivePath)
      print("Entradas restauradas desde manifiestos: " + str(vRestoredCount))
      dPostprocessResult = fPostprocessDownloads(vOutputPath, vArchivePath, vArguments)
      vExitCode = 1 if dPostprocessResult["failed_webp"] else 0
      return vExitCode

    if not vArguments.pUrl:
      raise ValueError("La URL o el nombre de usuario es obligatorio salvo cuando se usa --postprocess-only.")

    fCheckGalleryDl()
    if not vArguments.dry_run:
      vRestoredCount = fRestoreArchiveFromManifests(vOutputPath, vArchivePath)
      print("Entradas restauradas desde manifiestos: " + str(vRestoredCount))
    vTargetUrl = fBuildSectionUrl(vArguments.pUrl, vArguments.section)
    aCommand = fBuildCommand(vArguments, vOutputPath, vTargetUrl)
    vResult = fRunCommand(aCommand)
    vExitCode = vResult.returncode
    if not vArguments.dry_run:
      dPostprocessResult = fPostprocessDownloads(vOutputPath, vArchivePath, vArguments)
      if dPostprocessResult["failed_webp"] and vExitCode == 0:
        vExitCode = 1
  except KeyboardInterrupt:
    print("Descarga interrumpida por el usuario.", file=sys.stderr)
    vExitCode = 130
  except Exception as vError:
    print("Error: " + str(vError), file=sys.stderr)
    vExitCode = 1
  finally:
    pass
  return vExitCode


if __name__ == "__main__":
  sys.exit(fMain())

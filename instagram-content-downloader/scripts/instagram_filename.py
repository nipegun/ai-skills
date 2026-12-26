import os
import re
from datetime import timezone
from pathlib import Path


cImageExtensions = {
  "avif",
  "heic",
  "jpeg",
  "jpg",
  "png",
  "webp",
}

cChronologicalExtensions = cImageExtensions | {
  "mp4",
}

cNoMatchFilename = ".instagram-content-downloader-no-match"

cOutputEnvironmentVariable = "INSTAGRAM_CONTENT_DOWNLOADER_OUTPUT"

cChronologicalStemPattern = re.compile(
  r"^(a[0-9]{4}m[0-9]{2}d[0-9]{2}h[0-9]{2}m[0-9]{2}s[0-9]{2}(?:-[a-z]+)?(?:~[0-9]+)?)\.[^.]+$"
)

# Estado a nivel de módulo para desempatar nombres cronológicos que coincidan en
# el mismo segundo. gallery-dl importa este módulo una sola vez por proceso, así
# que este estado persiste durante toda la ejecución de la descarga.
aUsedStems = set()
dStemsByKey = {}
vExistingStemsLoaded = False


def fBuildAlphabeticSuffix(pPosition):
  vPosition = int(pPosition)
  aCharacters = []
  while vPosition > 0:
    vPosition -= 1
    aCharacters.append(chr(ord("a") + (vPosition % 26)))
    vPosition //= 26
  return "".join(reversed(aCharacters)) or "a"


def fGetExtension(pMetadata):
  return str(pMetadata.get("extension") or "bin").lower()


def fIsImage(pMetadata):
  return fGetExtension(pMetadata) in cImageExtensions


def fIsChronologicalMedia(pMetadata):
  return fGetExtension(pMetadata) in cChronologicalExtensions


def fGetUploadDate(pMetadata):
  vType = pMetadata.get("type")
  if vType in ["story", "highlight"]:
    vDate = pMetadata.get("date")
  else:
    vDate = pMetadata.get("post_date") or pMetadata.get("date")

  if not vDate:
    return None

  try:
    if vDate.tzinfo is None:
      vDate = vDate.replace(tzinfo=timezone.utc)
    return vDate.astimezone()
  except (AttributeError, OverflowError, ValueError):
    return None


def fBuildOriginalFilename(pMetadata, pMapWebpToPng=False):
  vExtension = fGetExtension(pMetadata)
  if pMapWebpToPng and vExtension == "webp":
    vExtension = "png"

  vMediaId = str(pMetadata.get("media_id") or pMetadata.get("post_id") or "instagram")
  vSidecarMediaId = pMetadata.get("sidecar_media_id")
  if vSidecarMediaId:
    return str(vSidecarMediaId) + "_" + vMediaId + "." + vExtension
  return vMediaId + "." + vExtension


def fGetOutputDirectory():
  vOutput = os.environ.get(cOutputEnvironmentVariable, "")
  if not vOutput:
    return None
  try:
    vPath = Path(vOutput).expanduser()
    if vPath.is_dir():
      return vPath
  except OSError:
    return None
  return None


def fLoadExistingStems():
  global vExistingStemsLoaded
  if vExistingStemsLoaded:
    return
  vExistingStemsLoaded = True

  vOutputDirectory = fGetOutputDirectory()
  if vOutputDirectory is None:
    return

  try:
    aPaths = list(vOutputDirectory.rglob("*"))
  except OSError:
    return

  for vPath in aPaths:
    try:
      if not vPath.is_file():
        continue
    except OSError:
      continue
    vMatch = cChronologicalStemPattern.match(vPath.name)
    if vMatch is not None:
      aUsedStems.add(vMatch.group(1))


def fBuildMediaKey(pMetadata):
  vSidecarMediaId = pMetadata.get("sidecar_media_id")
  vMediaId = pMetadata.get("media_id") or pMetadata.get("post_id")
  vNum = pMetadata.get("num")
  return (str(vSidecarMediaId or ""), str(vMediaId or ""), str(vNum or ""))


def fBuildChronologicalStem(pMetadata, pDate):
  vStem = pDate.strftime("a%Ym%md%dh%Hm%Ms%S")
  if pMetadata.get("sidecar_media_id"):
    vStem += "-" + fBuildAlphabeticSuffix(pMetadata.get("num") or 1)
  return vStem


def fReserveUniqueStem(pBaseStem, pKey):
  if pKey in dStemsByKey:
    return dStemsByKey[pKey]

  fLoadExistingStems()

  vStem = pBaseStem
  vIndex = 2
  while vStem in aUsedStems:
    vStem = pBaseStem + "~" + str(vIndex)
    vIndex += 1

  aUsedStems.add(vStem)
  dStemsByKey[pKey] = vStem
  return vStem


def fBuildInstagramFilename(pMetadata):
  if not fIsChronologicalMedia(pMetadata):
    return fBuildOriginalFilename(pMetadata)

  vDate = fGetUploadDate(pMetadata)
  if vDate is None:
    return fBuildOriginalFilename(pMetadata)

  vBaseStem = fBuildChronologicalStem(pMetadata, vDate)
  vStem = fReserveUniqueStem(vBaseStem, fBuildMediaKey(pMetadata))

  return vStem + "." + fGetExtension(pMetadata)


def fBuildInstagramLegacyFilename(pMetadata):
  if not fIsChronologicalMedia(pMetadata) or fGetUploadDate(pMetadata) is None:
    return cNoMatchFilename
  return fBuildOriginalFilename(pMetadata)


def fBuildInstagramLegacyPostprocessedFilename(pMetadata):
  if not fIsChronologicalMedia(pMetadata) or fGetUploadDate(pMetadata) is None:
    return cNoMatchFilename
  return fBuildOriginalFilename(pMetadata, True)

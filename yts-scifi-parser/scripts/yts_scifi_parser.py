#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3

import argparse
import csv
import datetime
import difflib
import email.utils
import html
import io
import json
import math
import os
import random
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


cDefaultSiteBase = "https://yts.gg"
cDefaultApiBase = "https://movies-api.accel.li/api/v2"
cUserAgent = "yts-scifi-parser/1.0 (+metadata client)"
# Medido el 4 de agosto de 2026 con scripts/yts_rate_probe.py: la API no
# limita por tasa en ningún ritmo alcanzable (ver references/rate-limits.md).
# Lo que sí rompe las ejecuciones largas son cortes de conexión esporádicos,
# así que lo que importa no es el retardo sino reintentar.
cDefaultRequestDelay = 0.2
cDefaultMaxRetries = 4
cDefaultRetryBackoff = 1.5
cMaxRetryBackoff = 60.0
cRetryStatuses = {408, 425, 429, 500, 502, 503, 504}
cDefaultTorrentPriority = (
  "720p:bluray,1080p:bluray,2160p:bluray,"
  "720p:web,1080p:web,2160p:web"
)
cRomanNumbers = {
  "i": "1",
  "ii": "2",
  "iii": "3",
  "iv": "4",
  "v": "5",
  "vi": "6",
  "vii": "7",
  "viii": "8",
  "ix": "9",
  "x": "10",
  "xi": "11",
  "xii": "12",
}
cNumberWords = {
  "one": "1",
  "first": "1",
  "two": "2",
  "second": "2",
  "three": "3",
  "third": "3",
  "four": "4",
  "fourth": "4",
  "five": "5",
  "fifth": "5",
  "six": "6",
  "sixth": "6",
  "seven": "7",
  "seventh": "7",
  "eight": "8",
  "eighth": "8",
  "nine": "9",
  "ninth": "9",
  "ten": "10",
  "tenth": "10",
  "eleven": "11",
  "eleventh": "11",
  "twelve": "12",
  "twelfth": "12",
}
cTitleStopWords = {
  "a",
  "an",
  "at",
  "by",
  "for",
  "from",
  "in",
  "of",
  "on",
  "the",
  "to",
  "with",
}
cSortMap = {
  "latest": "date_added",
  "year": "year",
  "alphabetical": "title",
  "rating": "rating",
  "peers": "peers",
  "seeds": "seeds",
  "download-count": "download_count",
  "like-count": "like_count",
}
cDefaultVideoExtensions = {
  ".3gp",
  ".avi",
  ".flv",
  ".m2ts",
  ".m4v",
  ".mkv",
  ".mov",
  ".mp4",
  ".mpeg",
  ".mpg",
  ".mts",
  ".ogm",
  ".ogv",
  ".rmvb",
  ".ts",
  ".vob",
  ".webm",
  ".wmv",
}
cReleaseTokens = {
  "10bit",
  "1440p",
  "2160p",
  "1080p",
  "720p",
  "540p",
  "480p",
  "3d",
  "aac",
  "ac3",
  "amzn",
  "atmos",
  "av1",
  "bdrip",
  "bluray",
  "blu-ray",
  "brrip",
  "cam",
  "ddp",
  "dsnp",
  "dts",
  "dv",
  "dvdrip",
  "eac3",
  "extended",
  "h264",
  "h265",
  "hdr",
  "hdrip",
  "hdtv",
  "hevc",
  "imax",
  "nf",
  "proper",
  "remastered",
  "remux",
  "repack",
  "sdr",
  "truehd",
  "uhd",
  "unrated",
  "web",
  "web-dl",
  "webrip",
  "x264",
  "x265",
  "xvid",
  "yts",
}
cTrackers = [
  "udp://tracker.opentrackr.org:1337/announce",
  "udp://tracker.torrent.eu.org:451/announce",
  "udp://tracker.dler.org:6969/announce",
  "udp://open.stealth.si:80/announce",
  "udp://open.demonii.com:1337/announce",
  "https://tracker.moeblog.cn:443/announce",
  "udp://open.dstud.io:6969/announce",
  "udp://tracker.srv00.com:6969/announce",
  "https://tracker.zhuqiy.com:443/announce",
  "https://tracker.pmman.tech:443/announce",
]
dApiBaseCache = {}
dRequestStats = {
  "requests": 0,
  "retries": 0,
  "rate_limited": 0,
  "retry_reasons": {},
}


def fBoundedInt(pMinimum, pMaximum):
  def fParse(pValue):
    try:
      vValue = int(pValue)
    except ValueError as vError:
      raise argparse.ArgumentTypeError(f"'{pValue}' is not an integer") from vError
    if not pMinimum <= vValue <= pMaximum:
      raise argparse.ArgumentTypeError(
        f"'{pValue}' is out of range; use {pMinimum}-{pMaximum}"
      )
    return vValue

  return fParse


def fNormalizeBase(pValue):
  vValue = pValue.strip().rstrip("/")
  dParsed = urllib.parse.urlsplit(vValue)
  if dParsed.scheme not in {"http", "https"} or not dParsed.netloc:
    raise ValueError(f"Invalid base URL: {pValue}")
  return vValue


def fBuildUrl(pBase, pEndpoint, pParameters=None):
  vUrl = f"{fNormalizeBase(pBase)}/{pEndpoint.lstrip('/')}"
  if pParameters:
    dParameters = {
      vKey: vValue
      for vKey, vValue in pParameters.items()
      if vValue is not None and vValue != ""
    }
    if dParameters:
      vUrl = f"{vUrl}?{urllib.parse.urlencode(dParameters)}"
  return vUrl


def fParseRetryAfter(pHeaders):
  if pHeaders is None:
    return None
  vValue = pHeaders.get("retry-after")
  if not vValue:
    return None
  try:
    return max(0.0, float(str(vValue).strip()))
  except ValueError:
    pass
  try:
    vDate = email.utils.parsedate_to_datetime(str(vValue))
  except (TypeError, ValueError):
    return None
  if vDate is None:
    return None
  if vDate.tzinfo is None:
    vDate = vDate.replace(tzinfo=datetime.timezone.utc)
  vNow = datetime.datetime.now(datetime.timezone.utc)
  return max(0.0, (vDate - vNow).total_seconds())


def fRetryDelay(pAttempt, pBackoff, pRetryAfter):
  # El servidor manda: si dice cuánto esperar, se espera eso exactamente.
  if pRetryAfter is not None:
    return min(pRetryAfter, cMaxRetryBackoff)
  vDelay = pBackoff * (2 ** (pAttempt - 1))
  # Un poco de ruido evita que varias ejecuciones simultáneas reintenten a la vez.
  return min(vDelay + random.uniform(0, 0.4), cMaxRetryBackoff)


def fNoteRetry(pReason, pRateLimited):
  dRequestStats["retries"] += 1
  if pRateLimited:
    dRequestStats["rate_limited"] += 1
  dRequestStats["retry_reasons"][pReason] = (
    dRequestStats["retry_reasons"].get(pReason, 0) + 1
  )


def fRequestText(pUrl, pArguments):
  dHeaders = {
    "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
    "User-Agent": cUserAgent,
  }
  vAttempt = 0
  while True:
    vAttempt += 1
    dRequestStats["requests"] += 1
    vResponse = None
    vRetryAfter = None
    try:
      vRequest = urllib.request.Request(pUrl, headers=dHeaders)
      vResponse = urllib.request.urlopen(vRequest, timeout=pArguments.timeout)
      vEncoding = vResponse.headers.get_content_charset() or "utf-8"
      return vResponse.read().decode(vEncoding, errors="replace")
    except urllib.error.HTTPError as vError:
      vRetryAfter = fParseRetryAfter(vError.headers)
      vReason = f"HTTP {vError.code}"
      if vError.code not in cRetryStatuses or vAttempt > pArguments.max_retries:
        raise RuntimeError(
          f"YTS returned HTTP {vError.code} for {pUrl}"
        ) from vError
    except urllib.error.URLError as vError:
      vReason = f"connection: {vError.reason}"
      if vAttempt > pArguments.max_retries:
        raise RuntimeError(
          f"Could not reach YTS at {pUrl} after {vAttempt} attempts: {vError.reason}"
        ) from vError
    except OSError as vError:
      vReason = f"connection: {vError}"
      if vAttempt > pArguments.max_retries:
        raise RuntimeError(
          f"Could not reach YTS at {pUrl} after {vAttempt} attempts: {vError}"
        ) from vError
    finally:
      if vResponse is not None:
        vResponse.close()
    fNoteRetry(vReason, vRetryAfter is not None)
    time.sleep(fRetryDelay(vAttempt, pArguments.retry_backoff, vRetryAfter))


def fRequestJson(pUrl, pArguments):
  vText = fRequestText(pUrl, pArguments)
  try:
    dPayload = json.loads(vText)
  except json.JSONDecodeError as vError:
    raise RuntimeError(f"YTS did not return valid JSON for {pUrl}") from vError
  if not isinstance(dPayload, dict):
    raise RuntimeError(f"YTS returned an unexpected response for {pUrl}")
  if dPayload.get("status") != "ok":
    vMessage = dPayload.get("status_message", "Unknown API error")
    raise RuntimeError(f"YTS API error: {vMessage}")
  return dPayload


def fDiscoverApiBase(pSiteBase, pArguments):
  vDocumentationUrl = fBuildUrl(pSiteBase, "api")
  vText = fRequestText(vDocumentationUrl, pArguments)
  vPlainText = html.unescape(re.sub(r"<[^>]+>", " ", vText))
  vMatch = re.search(
    r"Base\s+URL\s*\(v2\)\s*:\s*(https?://[^\s<]+/api/v2/?)",
    vPlainText,
    flags=re.IGNORECASE,
  )
  if not vMatch:
    raise RuntimeError(
      f"Could not discover the API base from {vDocumentationUrl}"
    )
  return fNormalizeBase(vMatch.group(1))


def fGetApiBase(pArguments):
  if pArguments.api_base != "auto":
    return fNormalizeBase(pArguments.api_base)
  # Un mismo comando puede resolver la película y después consultar otro
  # endpoint; sin memoria se descubriría la base una vez por llamada.
  if pArguments.site_base not in dApiBaseCache:
    dApiBaseCache[pArguments.site_base] = fDiscoverApiBase(
      pArguments.site_base,
      pArguments,
    )
  return dApiBaseCache[pArguments.site_base]


def fParseDate(pValue):
  if not pValue:
    return None
  try:
    return datetime.date.fromisoformat(pValue)
  except ValueError as vError:
    raise ValueError(f"Invalid date '{pValue}'; use YYYY-MM-DD") from vError


def fNormalizeTitle(pValue):
  vValue = unicodedata.normalize("NFKD", pValue)
  vValue = "".join(vCharacter for vCharacter in vValue if not unicodedata.combining(vCharacter))
  vValue = vValue.casefold()
  vValue = vValue.replace("'", "").replace("’", "")
  vValue = vValue.replace("&", " and ")
  vValue = re.sub(r"[^a-z0-9]+", " ", vValue)
  lTokens = []
  for vToken in vValue.split():
    if vToken in {"and", "episode", "part"}:
      continue
    vToken = cRomanNumbers.get(vToken, vToken)
    vToken = cNumberWords.get(vToken, vToken)
    if vToken.isdigit():
      vToken = str(int(vToken))
    lTokens.append(vToken)
  return " ".join(lTokens)


def fExtractYear(pValue):
  vLeadingMatch = re.match(
    r"^\s*[\[(]\s*((?:18|19|20)\d{2})\s*[\])]\s*[-–—]",
    pValue,
  )
  if vLeadingMatch:
    return int(vLeadingMatch.group(1))
  lMatches = re.findall(r"(?<!\d)((?:18|19|20)\d{2})(?!\d)", pValue)
  if not lMatches:
    return None
  return int(lMatches[-1])


def fYearOpensTitle(pName, pYear):
  return bool(re.match(rf"^\s*{pYear}(?!\d)\s+\S", pName))


def fTitleFromReleaseName(pValue, pKeepLeadingYear=False):
  vName = Path(pValue).stem
  vName = vName.replace("_", " ").replace(".", " ")
  vYear = fExtractYear(vName)
  if vYear is not None and pKeepLeadingYear and fYearOpensTitle(vName, vYear):
    vYear = None
  if vYear is not None:
    vName = re.sub(
      rf"[\[({{]?\s*(?<!\d){vYear}(?!\d)\s*[\])}}]?",
      " ",
      vName,
      count=1,
    )
    vWithoutRepeatedYear = re.sub(
      rf"\s*(?<!\d){vYear}(?!\d)\s*$",
      " ",
      vName,
      count=1,
    )
    if fNormalizeTitle(vWithoutRepeatedYear):
      vName = vWithoutRepeatedYear
  vName = re.sub(r"^\s*[-–—]+\s*", "", vName)
  lParts = re.split(r"\s+", vName)
  lKeptParts = []
  for vPart in lParts:
    vNormalizedPart = vPart.casefold().strip("[](){}-")
    if vNormalizedPart in cReleaseTokens:
      break
    lKeptParts.append(vPart)
  vName = " ".join(lKeptParts)
  return fNormalizeTitle(vName), vYear


def fTitleCandidatesFromReleaseName(pValue):
  vWithoutParenthetical = re.sub(r"\([^)]*\)", " ", pValue)
  # Un número de cuatro cifras al principio del nombre puede formar parte del
  # título («2001: A Space Odyssey») en lugar de ser el año de estreno. El
  # nombre del archivo no permite distinguir ambos casos, así que se conservan
  # las dos lecturas: descartar cualquiera de ellas da falsos «faltan».
  lReadings = [
    fTitleFromReleaseName(pValue),
    fTitleFromReleaseName(vWithoutParenthetical),
    fTitleFromReleaseName(pValue, True),
  ]
  dTitles = {}
  for vTitle, vYear in lReadings:
    if not vTitle:
      continue
    sYears = dTitles.setdefault(vTitle, set())
    if vYear is not None:
      sYears.add(vYear)
  return dTitles


def fBuildListParameters(pArguments, pPage):
  dParameters = {
    "limit": pArguments.limit,
    "page": pPage,
    "minimum_rating": pArguments.minimum_rating,
    "sort_by": cSortMap[pArguments.sort],
    "order_by": pArguments.order,
  }
  if pArguments.genre.casefold() != "all":
    dParameters["genre"] = pArguments.genre
  if pArguments.quality.casefold() != "all":
    dParameters["quality"] = pArguments.quality
  if pArguments.query:
    dParameters["query_term"] = pArguments.query
  elif pArguments.year:
    dParameters["query_term"] = str(pArguments.year)
  return dParameters


def fMovieMatchesClientFilters(pMovie, pArguments, pSince):
  if pArguments.year and pMovie.get("year") != pArguments.year:
    return False
  if pArguments.language and pArguments.language.casefold() != "all":
    if str(pMovie.get("language", "")).casefold() != pArguments.language.casefold():
      return False
  if pSince:
    vDateUploaded = str(pMovie.get("date_uploaded", ""))[:10]
    try:
      if datetime.date.fromisoformat(vDateUploaded) < pSince:
        return False
    except ValueError:
      return False
  return True


def fFetchMovies(pArguments):
  vApiBase = fGetApiBase(pArguments)
  vSince = fParseDate(pArguments.since)
  lMovies = []
  sMovieIds = set()
  vPage = pArguments.page
  vPagesFetched = 0
  vApiMovieCount = 0
  while True:
    dParameters = fBuildListParameters(pArguments, vPage)
    vUrl = fBuildUrl(vApiBase, "list_movies.json", dParameters)
    dPayload = fRequestJson(vUrl, pArguments)
    dData = dPayload.get("data") or {}
    lPageMovies = dData.get("movies") or []
    vApiMovieCount = int(dData.get("movie_count") or 0)
    for dMovie in lPageMovies:
      vMovieId = dMovie.get("id")
      if vMovieId in sMovieIds:
        continue
      sMovieIds.add(vMovieId)
      if fMovieMatchesClientFilters(dMovie, pArguments, vSince):
        lMovies.append(dMovie)
    vPagesFetched += 1
    vTotalPages = math.ceil(vApiMovieCount / pArguments.limit) if vApiMovieCount else 0
    if not lPageMovies or vPage >= vTotalPages:
      break
    if pArguments.pages > 0 and vPagesFetched >= pArguments.pages:
      break
    vPage += 1
    if pArguments.request_delay > 0:
      time.sleep(pArguments.request_delay)
  dQuery = {
    "site_base": pArguments.site_base,
    "api_base": vApiBase,
    "genre": pArguments.genre,
    "year": pArguments.year,
    "quality": pArguments.quality,
    "minimum_rating": pArguments.minimum_rating,
    "query": pArguments.query,
    "sort": pArguments.sort,
    "order": pArguments.order,
    "language": pArguments.language,
    "since": pArguments.since,
  }
  dPagination = {
    "api_movie_count": vApiMovieCount,
    "start_page": pArguments.page,
    "pages_fetched": vPagesFetched,
    "returned_count": len(lMovies),
  }
  return {
    "query": dQuery,
    "pagination": dPagination,
    "network": fNetworkReport(),
    "movies": lMovies,
  }


def fNetworkReport():
  return {
    "http_requests": dRequestStats["requests"],
    "retries": dRequestStats["retries"],
    "rate_limited_responses": dRequestStats["rate_limited"],
    "retry_reasons": dict(dRequestStats["retry_reasons"]),
  }


def fMovieDetailsByIdentifier(pApiBase, pIdentifierName, pIdentifier, pArguments):
  dParameters = {
    pIdentifierName: pIdentifier,
    "with_images": "true" if pArguments.with_images else "false",
    "with_cast": "true" if pArguments.with_cast else "false",
  }
  vUrl = fBuildUrl(pApiBase, "movie_details.json", dParameters)
  dPayload = fRequestJson(vUrl, pArguments)
  dMovie = (dPayload.get("data") or {}).get("movie") or {}
  if not dMovie or not dMovie.get("id"):
    raise RuntimeError(f"YTS did not return a movie for {pIdentifier}")
  return dMovie


def fLocatorParts(pLocator, pYear):
  vLocator = pLocator.strip()
  vYear = pYear
  if vLocator.isdigit():
    return "movie_id", vLocator, vYear
  if re.fullmatch(r"tt\d+", vLocator, flags=re.IGNORECASE):
    return "imdb_id", vLocator.casefold(), vYear
  dParsed = urllib.parse.urlsplit(vLocator)
  if dParsed.scheme in {"http", "https"}:
    vMatch = re.search(r"/movies/([^/?#]+)", dParsed.path)
    if not vMatch:
      raise ValueError("The URL is not a YTS movie page")
    vSlug = urllib.parse.unquote(vMatch.group(1))
    if vYear is None:
      vYear = fExtractYear(vSlug)
    if vYear is not None:
      vSlug = re.sub(rf"-{vYear}$", "", vSlug)
    return "title", vSlug.replace("-", " "), vYear
  return "title", vLocator, vYear


def fResolveMovie(pArguments):
  vApiBase = fGetApiBase(pArguments)
  vIdentifierName, vIdentifier, vYear = fLocatorParts(
    pArguments.locator,
    pArguments.year,
  )
  if vIdentifierName in {"movie_id", "imdb_id"}:
    return fMovieDetailsByIdentifier(
      vApiBase,
      vIdentifierName,
      vIdentifier,
      pArguments,
    )

  vNormalizedLocator = fNormalizeTitle(vIdentifier)
  lExactMatches = []
  lCandidates = []
  for vPage in range(1, 4):
    dParameters = {
      "query_term": vIdentifier,
      "limit": 50,
      "page": vPage,
      "sort_by": "date_added",
      "order_by": "desc",
    }
    vUrl = fBuildUrl(vApiBase, "list_movies.json", dParameters)
    dPayload = fRequestJson(vUrl, pArguments)
    dData = dPayload.get("data") or {}
    lPageMovies = dData.get("movies") or []
    lCandidates.extend(lPageMovies)
    for dMovie in lPageMovies:
      sTitles = {
        fNormalizeTitle(str(dMovie.get("title", ""))),
        fNormalizeTitle(str(dMovie.get("title_english", ""))),
      }
      if vNormalizedLocator not in sTitles:
        continue
      if vYear is not None and dMovie.get("year") != vYear:
        continue
      lExactMatches.append(dMovie)
    if lExactMatches or len(lPageMovies) < 50:
      break
    if pArguments.request_delay > 0:
      time.sleep(pArguments.request_delay)

  if len(lExactMatches) == 1:
    return fMovieDetailsByIdentifier(
      vApiBase,
      "movie_id",
      lExactMatches[0]["id"],
      pArguments,
    )
  if len(lExactMatches) > 1:
    lChoices = [
      f"{dMovie.get('title')} ({dMovie.get('year')}) [YTS {dMovie.get('id')}]"
      for dMovie in lExactMatches[:10]
    ]
    raise RuntimeError(
      "The title is ambiguous; add --year or use a YTS/IMDb ID. Matches: "
      + "; ".join(lChoices)
    )
  if len(lCandidates) == 1:
    return fMovieDetailsByIdentifier(
      vApiBase,
      "movie_id",
      lCandidates[0]["id"],
      pArguments,
    )
  lChoices = [
    f"{dMovie.get('title')} ({dMovie.get('year')}) [YTS {dMovie.get('id')}]"
    for dMovie in lCandidates[:10]
  ]
  vSuffix = "; ".join(lChoices) if lChoices else "none"
  raise RuntimeError(f"No exact movie match. Candidate results: {vSuffix}")


def fBuildMagnet(pMovie, pTorrent):
  vName = (
    f"{pMovie.get('title_long', pMovie.get('title', 'YTS movie'))} "
    f"[{pTorrent.get('quality', '')}] [{pTorrent.get('type', '')}] [YTS]"
  )
  lParameters = [
    ("xt", f"urn:btih:{pTorrent.get('hash', '')}"),
    ("dn", vName),
  ]
  lParameters.extend(("tr", vTracker) for vTracker in cTrackers)
  return "magnet:?" + urllib.parse.urlencode(lParameters)


def fFilteredTorrents(pMovie, pArguments):
  lTorrents = []
  for dTorrent in pMovie.get("torrents") or []:
    if pArguments.torrent_type != "all":
      if str(dTorrent.get("type", "")).casefold() != pArguments.torrent_type.casefold():
        continue
    if pArguments.torrent_quality != "all":
      if str(dTorrent.get("quality", "")).casefold() != pArguments.torrent_quality.casefold():
        continue
    if pArguments.codec != "all":
      if str(dTorrent.get("video_codec", "")).casefold() != pArguments.codec.casefold():
        continue
    dResult = dict(dTorrent)
    dResult["magnet"] = fBuildMagnet(pMovie, dTorrent)
    lTorrents.append(dResult)
  return lTorrents


def fParseTorrentPriority(pValue):
  lPriority = []
  for vItem in pValue.split(","):
    vItem = vItem.strip()
    if not vItem:
      continue
    lParts = [vPart.strip().casefold() for vPart in vItem.split(":", maxsplit=1)]
    if len(lParts) != 2 or not all(lParts):
      raise ValueError(
        "Invalid torrent priority; use quality:type pairs separated by commas"
      )
    vQuality, vTorrentType = lParts
    if vQuality == "4k":
      vQuality = "2160p"
    if vTorrentType in {"webrip", "web-dl", "webdl"}:
      vTorrentType = "web"
    lPriority.append((vQuality, vTorrentType))
  if not lPriority:
    raise ValueError("Torrent priority cannot be empty")
  return lPriority


def fSelectPreferredTorrent(pMovie, pPriority):
  lTorrents = pMovie.get("torrents") or []
  for vRank, (vQuality, vTorrentType) in enumerate(pPriority, start=1):
    lMatches = [
      dTorrent
      for dTorrent in lTorrents
      if str(dTorrent.get("quality", "")).casefold() == vQuality
      and str(dTorrent.get("type", "")).casefold() == vTorrentType
    ]
    if not lMatches:
      continue
    lMatches.sort(
      key=lambda pTorrent: (
        int(pTorrent.get("seeds") or 0),
        int(pTorrent.get("date_uploaded_unix") or 0),
      ),
      reverse=True,
    )
    dResult = dict(lMatches[0])
    dResult["priority_rank"] = vRank
    dResult["magnet"] = fBuildMagnet(pMovie, lMatches[0])
    return dResult
  return None


def fInventoryDirectory(pDirectory, pExtensions, pRecursive):
  vDirectory = Path(pDirectory).expanduser().resolve()
  if not vDirectory.is_dir():
    raise ValueError(f"Not a directory: {vDirectory}")
  sExtensions = {
    vExtension.casefold() if vExtension.startswith(".") else f".{vExtension.casefold()}"
    for vExtension in pExtensions
  }
  vIterator = vDirectory.rglob("*") if pRecursive else vDirectory.glob("*")
  lEntries = []
  try:
    for vPath in vIterator:
      if not vPath.is_file() or vPath.suffix.casefold() not in sExtensions:
        continue
      dTitles = {}
      for vName in (vPath.name, vPath.parent.name):
        for vTitle, sYears in fTitleCandidatesFromReleaseName(vName).items():
          dTitles.setdefault(vTitle, set()).update(sYears)
      lEntries.append(
        {
          "path": str(vPath),
          "titles": dTitles,
        }
      )
  except OSError as vError:
    raise RuntimeError(f"Could not scan {vDirectory}: {vError}") from vError
  return vDirectory, lEntries


def fBuildLocalIndex(pEntries):
  dIndex = {}
  for dEntry in pEntries:
    for vTitle, sYears in dEntry["titles"].items():
      dIndex.setdefault(vTitle, []).append(
        {
          "path": dEntry["path"],
          "years": sYears,
        }
      )
  return dIndex


def fBuildLocalYearIndex(pEntries):
  dIndex = {}
  for dEntry in pEntries:
    for vTitle, sYears in dEntry["titles"].items():
      for vYear in sYears:
        dIndex.setdefault(vYear, []).append(
          {
            "normalized_title": vTitle,
            "path": dEntry["path"],
          }
        )
  return dIndex


def fMovieNormalizedTitles(pMovie):
  sMovieTitles = {
    fNormalizeTitle(str(pMovie.get("title", ""))),
    fNormalizeTitle(str(pMovie.get("title_english", ""))),
  }
  sMovieTitles.discard("")
  return sMovieTitles


def fEvaluateTitlePair(pMovieTitle, pLocalTitle, pReviewThreshold):
  if not pMovieTitle or not pLocalTitle:
    return None
  vSimilarity = difflib.SequenceMatcher(
    None,
    pMovieTitle,
    pLocalTitle,
  ).ratio()
  if pMovieTitle == pLocalTitle:
    return {
      "classification": "owned",
      "match_method": "exact-normalized",
      "similarity": 1.0,
    }
  if pMovieTitle.replace(" ", "") == pLocalTitle.replace(" ", ""):
    return {
      "classification": "owned",
      "match_method": "exact-compact",
      "similarity": round(vSimilarity, 4),
    }
  sMovieTokens = set(pMovieTitle.split())
  sLocalTokens = set(pLocalTitle.split())
  sMovieNumbers = {vToken for vToken in sMovieTokens if vToken.isdigit()}
  sLocalNumbers = {vToken for vToken in sLocalTokens if vToken.isdigit()}
  vNumbersMatch = sMovieNumbers == sLocalNumbers
  vMovieContained = sMovieTokens.issubset(sLocalTokens)
  vLocalContained = sLocalTokens.issubset(sMovieTokens)
  if vMovieContained or vLocalContained:
    if not vNumbersMatch:
      return {
        "classification": "review",
        "match_method": "same-year-sequence-alias",
        "similarity": round(vSimilarity, 4),
      }
    # La contención sólo declara propiedad cuando lo que sobra son palabras
    # vacías. «Alien» está contenida en «Alien Covenant» y son películas
    # distintas, así que un sobrante con carga semántica va a revisión.
    sExtraTokens = (sMovieTokens ^ sLocalTokens) - cTitleStopWords
    if not sExtraTokens:
      return {
        "classification": "owned",
        "match_method": "same-year-title-containment",
        "similarity": round(vSimilarity, 4),
      }
    return {
      "classification": "review",
      "match_method": "same-year-extra-words",
      "similarity": round(vSimilarity, 4),
    }
  if vSimilarity >= 0.965 and vNumbersMatch:
    return {
      "classification": "owned",
      "match_method": "same-year-very-high-similarity",
      "similarity": round(vSimilarity, 4),
    }
  sMovieCore = sMovieTokens - cTitleStopWords
  sLocalCore = sLocalTokens - cTitleStopWords
  sSharedCore = sMovieCore & sLocalCore
  vCoreCoverage = 0.0
  if sMovieCore and sLocalCore:
    vCoreCoverage = len(sSharedCore) / min(len(sMovieCore), len(sLocalCore))
  if pReviewThreshold > 0 and (
    vSimilarity >= pReviewThreshold
    or (len(sSharedCore) >= 2 and vCoreCoverage >= 0.75)
  ):
    return {
      "classification": "review",
      "match_method": "same-year-possible-alias",
      "similarity": round(vSimilarity, 4),
    }
  return None


def fFindExactLocalMatch(pMovie, pIndex):
  vMovieYear = pMovie.get("year")
  for vMovieTitle in fMovieNormalizedTitles(pMovie):
    for dEntry in pIndex.get(vMovieTitle, []):
      # Una lectura sin año casa con cualquier estreno: el nombre local no
      # aporta año con el que descartar la película.
      if dEntry["years"] and vMovieYear not in dEntry["years"]:
        continue
      return {
        "path": dEntry["path"],
        "match_method": "exact-normalized",
        "similarity": 1.0,
        "normalized_local_title": vMovieTitle,
      }
  return None


def fClassifyLocalCandidates(pMovie, pYearIndex, pReviewThreshold):
  lOwned = []
  lReview = []
  for vMovieTitle in fMovieNormalizedTitles(pMovie):
    for dCandidate in pYearIndex.get(pMovie.get("year"), []):
      dEvaluation = fEvaluateTitlePair(
        vMovieTitle,
        dCandidate["normalized_title"],
        pReviewThreshold,
      )
      if not dEvaluation:
        continue
      dMatch = dict(dEvaluation)
      dMatch["path"] = dCandidate["path"]
      dMatch["normalized_local_title"] = dCandidate["normalized_title"]
      if dEvaluation["classification"] == "owned":
        lOwned.append(dMatch)
      else:
        lReview.append(dMatch)
  lOwned.sort(
    key=lambda pMatch: (
      pMatch["similarity"],
      pMatch["match_method"] == "exact-compact",
    ),
    reverse=True,
  )
  lReview.sort(key=lambda pMatch: pMatch["similarity"], reverse=True)
  dBestOwned = lOwned[0] if lOwned else None
  dBestReview = lReview[0] if lReview and pReviewThreshold > 0 else None
  return dBestOwned, dBestReview


def fMoviesByReleaseDescending(pMovies):
  return sorted(
    pMovies,
    key=lambda pMovie: (
      int(pMovie.get("year") or 0),
      int(pMovie.get("date_uploaded_unix") or 0),
      str(pMovie.get("title", "")).casefold(),
    ),
    reverse=True,
  )


def fFormatMoviesTable(pMovies):
  lLines = [
    "| Title | Year | Rating | Language | Added | YTS |",
    "|---|---:|---:|---|---|---|",
  ]
  for dMovie in pMovies:
    vTitle = str(dMovie.get("title", "")).replace("|", "\\|")
    vUrl = dMovie.get("url", "")
    vLink = f"[Open]({vUrl})" if vUrl else ""
    lLines.append(
      f"| {vTitle} | {dMovie.get('year', '')} | {dMovie.get('rating', '')} | "
      f"{dMovie.get('language', '')} | {dMovie.get('date_uploaded', '')} | {vLink} |"
    )
  return "\n".join(lLines)


def fFormatTorrentsTable(pData):
  lLines = [
    f"# {pData['movie'].get('title_long', pData['movie'].get('title', 'Movie'))}",
    "",
    "| Source | Quality | Codec | Size | Seeds | Torrent | Magnet |",
    "|---|---|---|---:|---:|---|---|",
  ]
  for dTorrent in pData["torrents"]:
    lLines.append(
      f"| {dTorrent.get('type', '')} | {dTorrent.get('quality', '')} | "
      f"{dTorrent.get('video_codec', '')} | {dTorrent.get('size', '')} | "
      f"{dTorrent.get('seeds', '')} | [Torrent]({dTorrent.get('url', '')}) | "
      f"[Magnet]({dTorrent.get('magnet', '')}) |"
    )
  return "\n".join(lLines)


def fFormatMissingMoviesTable(pMovies):
  lLines = [
    "| Title | Year | Added | Preferred release | Seeds | Torrent | YTS |",
    "|---|---:|---|---|---:|---|---|",
  ]
  for dMovie in fMoviesByReleaseDescending(pMovies):
    dTorrent = dMovie.get("preferred_torrent") or {}
    vTitle = str(dMovie.get("title", "")).replace("|", "\\|")
    vRelease = ""
    if dTorrent:
      vRelease = f"{dTorrent.get('quality', '')} {dTorrent.get('type', '')}"
    vTorrentLink = ""
    if dTorrent.get("url"):
      vTorrentLink = f"[Download]({dTorrent['url']})"
    vYtsLink = f"[Open]({dMovie.get('url', '')})" if dMovie.get("url") else ""
    lLines.append(
      f"| {vTitle} | {dMovie.get('year', '')} | {dMovie.get('date_uploaded', '')} | "
      f"{vRelease} | {dTorrent.get('seeds', '')} | {vTorrentLink} | {vYtsLink} |"
    )
  return "\n".join(lLines)


def fFormatReviewMoviesTable(pEntries):
  lLines = [
    "| YTS title | Year | Reason | Similarity | Local candidate | YTS |",
    "|---|---:|---|---:|---|---|",
  ]
  for dEntry in pEntries:
    dMovie = dEntry["movie"]
    dMatch = dEntry["possible_local_match"]
    vTitle = str(dMovie.get("title", "")).replace("|", "\\|")
    vPath = str(dMatch.get("path", "")).replace("|", "\\|")
    vYtsLink = f"[Open]({dMovie.get('url', '')})" if dMovie.get("url") else ""
    lLines.append(
      f"| {vTitle} | {dMovie.get('year', '')} | {dMatch.get('match_method', '')} | "
      f"{dMatch.get('similarity', '')} | `{vPath}` | {vYtsLink} |"
    )
  return "\n".join(lLines)


def fToMarkdown(pCommand, pData):
  if pCommand == "torrents":
    return fFormatTorrentsTable(pData)
  if pCommand in {"compare", "recompare"}:
    lLines = [
      f"Scanned **{pData['local']['video_file_count']}** local video files.",
      "",
      f"YTS catalog movies checked: **{pData['catalog_count']}**",
      "",
      f"Matched locally: **{pData['owned_count']}**",
      "",
      f"Require manual review: **{pData.get('review_count', 0)}**",
      "",
      f"Missing from the local directories: **{len(pData['missing_movies'])}**",
      "",
      fFormatMissingMoviesTable(pData["missing_movies"]),
    ]
    if pData.get("review_movies"):
      lLines.extend(
        [
          "",
          "## Possible local matches requiring review",
          "",
          fFormatReviewMoviesTable(pData["review_movies"]),
        ]
      )
    return "\n".join(lLines)
  if "movies" in pData:
    return fFormatMoviesTable(pData["movies"])
  if "movie" in pData:
    return "```json\n" + json.dumps(pData, indent=2, ensure_ascii=False) + "\n```"
  return "```json\n" + json.dumps(pData, indent=2, ensure_ascii=False) + "\n```"


def fHtmlValue(pValue):
  vValue = "" if pValue is None else str(pValue)
  return html.escape(vValue, quote=True)


def fHtmlLink(pUrl, pLabel, pClass=""):
  if not pUrl:
    return ""
  vClass = f' class="{fHtmlValue(pClass)}"' if pClass else ""
  return (
    f'<a{vClass} href="{fHtmlValue(pUrl)}" target="_blank" '
    f'rel="noopener noreferrer">{fHtmlValue(pLabel)}</a>'
  )


def fHtmlDocument(pTitle, pBody):
  return "\n".join(
    [
      "<!doctype html>",
      '<html lang="es">',
      "<head>",
      '  <meta charset="utf-8">',
      '  <meta name="viewport" content="width=device-width, initial-scale=1">',
      f"  <title>{fHtmlValue(pTitle)}</title>",
      "  <style>",
      "    :root { color-scheme: light dark; font-family: system-ui, sans-serif; }",
      "    body { margin: 0 auto; max-width: 1500px; padding: 2rem; line-height: 1.45; }",
      "    h1, h2 { line-height: 1.15; }",
      "    .summary { display: flex; flex-wrap: wrap; gap: 1rem; margin: 1.5rem 0; }",
      "    .card { border: 1px solid #8886; border-radius: .65rem; padding: .8rem 1rem; min-width: 0; }",
      "    .card strong { display: block; font-size: 1.5rem; overflow-wrap: anywhere; }",
      "    .facts { display: flex; flex-wrap: wrap; gap: .6rem 1.75rem; list-style: none; padding: 0; }",
      "    .facts li { min-width: 0; overflow-wrap: anywhere; }",
      "    .facts b { display: block; color: GrayText; font-size: .8rem; font-weight: 600; }",
      "    .table-wrap { overflow-x: auto; }",
      "    table { border-collapse: collapse; width: 100%; }",
      "    th, td { border-bottom: 1px solid #8885; padding: .65rem; text-align: left; }",
      "    th { position: sticky; top: 0; background: Canvas; }",
      "    td.number, th.number { text-align: right; white-space: nowrap; }",
      "    tr:hover { background: #8882; }",
      "    a.download { display: inline-block; font-weight: 700; white-space: nowrap; }",
      "    code { overflow-wrap: anywhere; }",
      "    pre { overflow-x: auto; }",
      "    p { overflow-wrap: anywhere; }",
      "    .muted { color: GrayText; }",
      "    @media (max-width: 640px) {",
      "      body { padding: 1rem .75rem; }",
      "      pre, code { font-size: .8rem; }",
      "    }",
      "  </style>",
      "</head>",
      "<body>",
      pBody,
      "</body>",
      "</html>",
    ]
  )


def fHtmlTable(pHeaders, pRows):
  lHeadCells = []
  for vLabel, vClass in pHeaders:
    vAttribute = f' class="{fHtmlValue(vClass)}"' if vClass else ""
    lHeadCells.append(f"<th{vAttribute}>{fHtmlValue(vLabel)}</th>")
  lBodyRows = []
  for lRow in pRows:
    lCells = []
    for vCell, vClass in lRow:
      vAttribute = f' class="{fHtmlValue(vClass)}"' if vClass else ""
      lCells.append(f"<td{vAttribute}>{vCell}</td>")
    lBodyRows.append("<tr>" + "".join(lCells) + "</tr>")
  return "".join(
    [
      '<div class="table-wrap"><table>',
      f"<thead><tr>{''.join(lHeadCells)}</tr></thead>",
      f"<tbody>{''.join(lBodyRows)}</tbody>",
      "</table></div>",
    ]
  )


def fHtmlFacts(pFacts):
  lItems = []
  for vLabel, vValue in pFacts:
    if vValue in (None, "", []):
      continue
    lItems.append(
      f"<li><b>{fHtmlValue(vLabel)}</b>{fHtmlValue(vValue)}</li>"
    )
  if not lItems:
    return ""
  return '<ul class="facts">' + "".join(lItems) + "</ul>"


def fMoviesToHtml(pHeading, pMovies):
  lRows = []
  for dMovie in pMovies:
    lRows.append(
      [
        (fHtmlValue(dMovie.get("title")), ""),
        (fHtmlValue(dMovie.get("year")), "number"),
        (fHtmlValue(dMovie.get("rating")), "number"),
        (fHtmlValue(dMovie.get("language")), ""),
        (fHtmlValue(dMovie.get("date_uploaded")), ""),
        (fHtmlLink(dMovie.get("url"), "Abrir YTS"), ""),
      ]
    )
  return "\n".join(
    [
      f"<h2>{fHtmlValue(pHeading)}</h2>",
      fHtmlTable(
        [
          ("Película", ""),
          ("Estreno", "number"),
          ("Valoración", "number"),
          ("Idioma", ""),
          ("Añadida a YTS", ""),
          ("YTS", ""),
        ],
        lRows,
      ),
    ]
  )


def fTorrentsTableToHtml(pTorrents):
  lRows = []
  for dTorrent in pTorrents:
    lRows.append(
      [
        (fHtmlValue(dTorrent.get("type")), ""),
        (fHtmlValue(dTorrent.get("quality")), ""),
        (fHtmlValue(dTorrent.get("video_codec")), ""),
        (fHtmlValue(dTorrent.get("size")), "number"),
        (fHtmlValue(dTorrent.get("seeds")), "number"),
        (fHtmlLink(dTorrent.get("url"), "Descargar torrent", "download"), ""),
        (fHtmlLink(dTorrent.get("magnet"), "Magnet", "download"), ""),
      ]
    )
  return fHtmlTable(
    [
      ("Fuente", ""),
      ("Calidad", ""),
      ("Códec", ""),
      ("Tamaño", "number"),
      ("Seeds", "number"),
      ("Torrent", ""),
      ("Magnet", ""),
    ],
    lRows,
  )


def fMovieHeaderToHtml(pMovie):
  vTitle = pMovie.get("title_long") or pMovie.get("title") or "Película"
  lLines = [f"<h1>{fHtmlValue(vTitle)}</h1>"]
  vFacts = fHtmlFacts(
    [
      ("Estreno", pMovie.get("year")),
      ("Valoración", pMovie.get("rating")),
      ("Duración", pMovie.get("runtime")),
      ("Idioma", pMovie.get("language")),
      ("Géneros", ", ".join(pMovie.get("genres") or [])),
      ("IMDb", pMovie.get("imdb_code")),
      ("Añadida a YTS", pMovie.get("date_uploaded")),
    ]
  )
  if vFacts:
    lLines.append(vFacts)
  vLink = fHtmlLink(pMovie.get("url"), "Abrir en YTS")
  if vLink:
    lLines.append(f"<p>{vLink}</p>")
  return "\n".join(lLines)


def fRecordsToHtml(pHeading, pRecords):
  lRecords = [dRecord for dRecord in pRecords or [] if isinstance(dRecord, dict)]
  if not lRecords:
    return (
      f"<h2>{fHtmlValue(pHeading)}</h2>"
      '<p class="muted">YTS no devolvió datos para esta película.</p>'
    )
  lKeys = []
  for dRecord in lRecords:
    for vKey in dRecord:
      if vKey not in lKeys:
        lKeys.append(vKey)
  lRows = [
    [(fHtmlValue(dRecord.get(vKey, "")), "") for vKey in lKeys]
    for dRecord in lRecords
  ]
  return "\n".join(
    [
      f"<h2>{fHtmlValue(pHeading)}</h2>",
      fHtmlTable([(vKey, "") for vKey in lKeys], lRows),
    ]
  )


def fJsonToHtml(pHeading, pData):
  return "\n".join(
    [
      f"<h2>{fHtmlValue(pHeading)}</h2>",
      "<pre><code>"
      + fHtmlValue(json.dumps(pData, indent=2, ensure_ascii=False))
      + "</code></pre>",
    ]
  )


def fCompareToHtml(pData):
  lMissingRows = []
  for dMovie in fMoviesByReleaseDescending(pData["missing_movies"]):
    dTorrent = dMovie.get("preferred_torrent") or {}
    vRelease = "No disponible"
    if dTorrent:
      vRelease = f"{dTorrent.get('quality', '')} {dTorrent.get('type', '')}"
    vTorrentLink = fHtmlLink(dTorrent.get("url"), "Descargar torrent", "download")
    if not vTorrentLink:
      vTorrentLink = '<span class="muted">Sin release compatible</span>'
    lMissingRows.append(
      [
        (fHtmlValue(dMovie.get("title")), ""),
        (fHtmlValue(dMovie.get("year")), "number"),
        (fHtmlValue(dMovie.get("date_uploaded")), ""),
        (fHtmlValue(vRelease), ""),
        (fHtmlValue(dTorrent.get("seeds")), "number"),
        (vTorrentLink, ""),
        (fHtmlLink(dMovie.get("url"), "Abrir YTS"), ""),
      ]
    )

  lReviewRows = []
  lReviewEntries = sorted(
    pData.get("review_movies") or [],
    key=lambda pEntry: (
      int(pEntry["movie"].get("year") or 0),
      int(pEntry["movie"].get("date_uploaded_unix") or 0),
    ),
    reverse=True,
  )
  for dEntry in lReviewEntries:
    dMovie = dEntry["movie"]
    dMatch = dEntry["possible_local_match"]
    lReviewRows.append(
      [
        (fHtmlValue(dMovie.get("title")), ""),
        (fHtmlValue(dMovie.get("year")), "number"),
        (fHtmlValue(dMatch.get("match_method")), ""),
        (fHtmlValue(dMatch.get("similarity")), "number"),
        (f"<code>{fHtmlValue(dMatch.get('path'))}</code>", ""),
        (fHtmlLink(dMovie.get("url"), "Abrir YTS"), ""),
      ]
    )

  vGeneratedAt = datetime.datetime.now(datetime.timezone.utc).isoformat()
  vBody = "\n".join(
    [
      "<h1>Películas de ciencia ficción pendientes</h1>",
      '<p class="muted">Ordenadas por año de estreno y fecha de alta en YTS, de forma descendente.</p>',
      '<div class="summary">',
      f'<div class="card"><span>Archivos locales</span><strong>{pData["local"]["video_file_count"]}</strong></div>',
      f'<div class="card"><span>Catálogo YTS</span><strong>{pData["catalog_count"]}</strong></div>',
      f'<div class="card"><span>Coincidencias</span><strong>{pData["owned_count"]}</strong></div>',
      f'<div class="card"><span>Revisión manual</span><strong>{pData.get("review_count", 0)}</strong></div>',
      f'<div class="card"><span>Por descargar</span><strong>{len(pData["missing_movies"])}</strong></div>',
      "</div>",
      "<h2>Descargas propuestas</h2>",
      fHtmlTable(
        [
          ("Película", ""),
          ("Estreno", "number"),
          ("Añadida a YTS", ""),
          ("Release", ""),
          ("Seeds", "number"),
          ("Torrent", ""),
          ("YTS", ""),
        ],
        lMissingRows,
      ),
      "<h2>Posibles coincidencias: no descargar sin revisar</h2>",
      fHtmlTable(
        [
          ("Película YTS", ""),
          ("Estreno", "number"),
          ("Motivo", ""),
          ("Similitud", "number"),
          ("Archivo local", ""),
          ("YTS", ""),
        ],
        lReviewRows,
      ),
      f'<p class="muted">Generado: {fHtmlValue(vGeneratedAt)}</p>',
    ]
  )
  return fHtmlDocument("Películas de ciencia ficción pendientes", vBody)


def fToHtml(pCommand, pData):
  if pCommand in {"compare", "recompare"}:
    return fCompareToHtml(pData)

  vTitle = "YTS Sci-Fi Parser"
  lBody = []
  if pCommand == "torrents":
    dMovie = pData["movie"]
    vTitle = dMovie.get("title_long") or dMovie.get("title") or vTitle
    lBody.append(fMovieHeaderToHtml(dMovie))
    dFilters = pData.get("filters") or {}
    lBody.append(
      fHtmlFacts(
        [
          ("Fuente", dFilters.get("type")),
          ("Calidad", dFilters.get("quality")),
          ("Códec", dFilters.get("codec")),
          ("Releases", pData.get("torrent_count")),
        ]
      )
    )
    if pData.get("torrent_count"):
      lBody.append(fTorrentsTableToHtml(pData["torrents"]))
    else:
      lBody.append(
        '<p class="muted">Ningún release cumple los filtros indicados.</p>'
      )
  elif pCommand == "details":
    dMovie = pData["movie"]
    vTitle = dMovie.get("title_long") or dMovie.get("title") or vTitle
    lBody.append(fMovieHeaderToHtml(dMovie))
    if dMovie.get("description_full"):
      lBody.append(f"<p>{fHtmlValue(dMovie['description_full'])}</p>")
    if dMovie.get("torrents"):
      lBody.append("<h2>Releases</h2>")
      lBody.append(fTorrentsTableToHtml(dMovie["torrents"]))
  elif pCommand == "suggestions":
    vTitle = "Sugerencias de YTS"
    lBody.append(f"<h1>{fHtmlValue(vTitle)}</h1>")
    lBody.append(f"<p>{fHtmlLink(pData['movie'].get('url'), pData['movie'].get('title_long') or 'Película de partida')}</p>")
    lBody.append(fMoviesToHtml("Películas relacionadas", pData.get("movies") or []))
  elif pCommand == "parental-guides":
    vTitle = "Guías parentales de YTS"
    lBody.append(f"<h1>{fHtmlValue(vTitle)}</h1>")
    lBody.append(f"<p>{fHtmlLink(pData['movie'].get('url'), pData['movie'].get('title_long') or 'Película consultada')}</p>")
    lBody.append(fRecordsToHtml("Guías parentales", pData.get("parental_guides")))
  elif pCommand == "browse-url":
    vTitle = "URL de browse-movies"
    lBody.append(f"<h1>{fHtmlValue(vTitle)}</h1>")
    lBody.append(f"<p>{fHtmlLink(pData['url'], pData['url'])}</p>")
  elif pCommand == "discover":
    vTitle = "Bases de YTS"
    lBody.append(f"<h1>{fHtmlValue(vTitle)}</h1>")
    lBody.append(
      fHtmlFacts(
        [
          ("Sitio", pData.get("site_base")),
          ("API v2", pData.get("api_base")),
          ("Consultado", pData.get("discovered_at")),
        ]
      )
    )
    lBody.append(
      f"<p>{fHtmlLink(pData.get('api_documentation_url'), 'Documentación de la API')}</p>"
    )
  elif "movies" in pData:
    vTitle = "Películas de YTS"
    lBody.append(f"<h1>{fHtmlValue(vTitle)}</h1>")
    dPagination = pData.get("pagination") or {}
    lBody.append(
      fHtmlFacts(
        [
          ("Género", (pData.get("query") or {}).get("genre")),
          ("Resultados mostrados", dPagination.get("returned_count")),
          ("Catálogo YTS", dPagination.get("api_movie_count")),
          ("Páginas consultadas", dPagination.get("pages_fetched")),
        ]
      )
    )
    lBody.append(fMoviesToHtml("Resultados", pData["movies"]))
  else:
    lBody.append("<h1>Datos de YTS</h1>")
    lBody.append(fJsonToHtml("Respuesta", pData))

  vGeneratedAt = datetime.datetime.now(datetime.timezone.utc).isoformat()
  lBody.append(f'<p class="muted">Generado: {fHtmlValue(vGeneratedAt)}</p>')
  return fHtmlDocument(vTitle, "\n".join(vPart for vPart in lBody if vPart))


def fMovieCsvRow(
  pMovie,
  pStatus,
  pMatchedPath="",
  pSimilarity="",
  pMatchMethod="",
):
  dTorrent = pMovie.get("preferred_torrent") or {}
  return {
    "status": pStatus,
    "title": pMovie.get("title", ""),
    "year": pMovie.get("year", ""),
    "imdb_code": pMovie.get("imdb_code", ""),
    "rating": pMovie.get("rating", ""),
    "language": pMovie.get("language", ""),
    "date_uploaded": pMovie.get("date_uploaded", ""),
    "yts_url": pMovie.get("url", ""),
    "matched_path": pMatchedPath,
    "match_method": pMatchMethod,
    "similarity": pSimilarity,
    "preferred_quality": dTorrent.get("quality", ""),
    "preferred_type": dTorrent.get("type", ""),
    "preferred_codec": dTorrent.get("video_codec", ""),
    "preferred_size": dTorrent.get("size", ""),
    "preferred_seeds": dTorrent.get("seeds", ""),
    "torrent_url": dTorrent.get("url", ""),
    "magnet": dTorrent.get("magnet", ""),
  }


def fToCsv(pCommand, pData):
  lFieldNames = [
    "status",
    "title",
    "year",
    "imdb_code",
    "rating",
    "language",
    "date_uploaded",
    "yts_url",
    "matched_path",
    "match_method",
    "similarity",
    "preferred_quality",
    "preferred_type",
    "preferred_codec",
    "preferred_size",
    "preferred_seeds",
    "torrent_url",
    "magnet",
  ]
  lRows = []
  if pCommand in {"compare", "recompare"}:
    for dEntry in pData.get("owned_movies") or []:
      lRows.append(
        fMovieCsvRow(
          dEntry["movie"],
          "owned",
          dEntry.get("matched_path", ""),
          dEntry.get("similarity", ""),
          dEntry.get("match_method", ""),
        )
      )
    for dEntry in pData.get("review_movies") or []:
      dMatch = dEntry["possible_local_match"]
      lRows.append(
        fMovieCsvRow(
          dEntry["movie"],
          "review",
          dMatch.get("path", ""),
          dMatch.get("similarity", ""),
          dMatch.get("match_method", ""),
        )
      )
    for dMovie in pData.get("missing_movies") or []:
      lRows.append(fMovieCsvRow(dMovie, "missing"))
  elif "movies" in pData:
    lRows = [fMovieCsvRow(dMovie, "") for dMovie in pData["movies"]]
  else:
    raise ValueError(f"CSV output is not supported for command '{pCommand}'")
  vBuffer = io.StringIO(newline="")
  vWriter = csv.DictWriter(vBuffer, fieldnames=lFieldNames)
  vWriter.writeheader()
  vWriter.writerows(lRows)
  return vBuffer.getvalue()


def fWriteOutput(pCommand, pData, pFormat, pOutput):
  if pFormat == "html":
    vText = fToHtml(pCommand, pData)
  elif pFormat == "markdown":
    vText = fToMarkdown(pCommand, pData)
  elif pFormat == "csv":
    vText = fToCsv(pCommand, pData)
  else:
    vText = json.dumps(pData, indent=2, ensure_ascii=False)
  if not pOutput:
    print(vText)
    return
  vOutputPath = Path(pOutput).expanduser().resolve()
  try:
    vOutputPath.parent.mkdir(parents=True, exist_ok=True)
    vOutputPath.write_text(vText + "\n", encoding="utf-8")
    print(
      json.dumps(
        {
          "output": str(vOutputPath),
          "format": pFormat,
        },
        ensure_ascii=False,
      )
    )
  except OSError as vError:
    raise RuntimeError(f"Could not write {vOutputPath}: {vError}") from vError


def fHandleDiscover(pArguments):
  vApiBase = fDiscoverApiBase(pArguments.site_base, pArguments)
  return {
    "site_base": pArguments.site_base,
    "api_documentation_url": fBuildUrl(pArguments.site_base, "api"),
    "api_base": vApiBase,
    "discovered_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
  }


def fHandleBrowseUrl(pArguments):
  lSegments = [
    "browse-movies",
    pArguments.query or "0",
    pArguments.quality,
    pArguments.genre,
    str(pArguments.minimum_rating),
    pArguments.sort,
    str(pArguments.year or 0),
    pArguments.language,
  ]
  vPath = "/".join(urllib.parse.quote(vSegment, safe="-") for vSegment in lSegments)
  vUrl = fBuildUrl(pArguments.site_base, vPath)
  if pArguments.page > 1:
    vUrl = f"{vUrl}?{urllib.parse.urlencode({'page': pArguments.page})}"
  return {"url": vUrl}


def fHandleList(pArguments):
  return fFetchMovies(pArguments)


def fHandleDetails(pArguments):
  return {"movie": fResolveMovie(pArguments)}


def fHandleTorrents(pArguments):
  dMovie = fResolveMovie(pArguments)
  lTorrents = fFilteredTorrents(dMovie, pArguments)
  return {
    "movie": {
      "id": dMovie.get("id"),
      "imdb_code": dMovie.get("imdb_code"),
      "title": dMovie.get("title"),
      "title_long": dMovie.get("title_long"),
      "year": dMovie.get("year"),
      "url": dMovie.get("url"),
    },
    "filters": {
      "type": pArguments.torrent_type,
      "quality": pArguments.torrent_quality,
      "codec": pArguments.codec,
    },
    "torrent_count": len(lTorrents),
    "torrents": lTorrents,
  }


def fHandleRelatedEndpoint(pArguments, pEndpoint, pDataKey):
  dMovie = fResolveMovie(pArguments)
  vApiBase = fGetApiBase(pArguments)
  vUrl = fBuildUrl(vApiBase, pEndpoint, {"movie_id": dMovie["id"]})
  dPayload = fRequestJson(vUrl, pArguments)
  return {
    "movie": {
      "id": dMovie.get("id"),
      "title_long": dMovie.get("title_long"),
      "url": dMovie.get("url"),
    },
    pDataKey: (dPayload.get("data") or {}).get(pDataKey),
  }


def fHandleSuggestions(pArguments):
  return fHandleRelatedEndpoint(
    pArguments,
    "movie_suggestions.json",
    "movies",
  )


def fHandleParentalGuides(pArguments):
  return fHandleRelatedEndpoint(
    pArguments,
    "movie_parental_guides.json",
    "parental_guides",
  )


def fCompareMoviesWithDirectories(pArguments, pRemote):
  sExtensions = cDefaultVideoExtensions
  if pArguments.extensions:
    sExtensions = {
      vExtension.strip()
      for vExtension in pArguments.extensions.split(",")
      if vExtension.strip()
    }
  lDirectories = []
  lEntries = []
  for vDirectoryValue in pArguments.directories:
    vDirectory, lDirectoryEntries = fInventoryDirectory(
      vDirectoryValue,
      sExtensions,
      not pArguments.no_recursive,
    )
    lDirectories.append(
      {
        "directory": str(vDirectory),
        "video_file_count": len(lDirectoryEntries),
      }
    )
    lEntries.extend(lDirectoryEntries)
  dLocalIndex = fBuildLocalIndex(lEntries)
  dLocalYearIndex = fBuildLocalYearIndex(lEntries)
  lTorrentPriority = fParseTorrentPriority(pArguments.torrent_priority)
  lMissingMovies = []
  lOwnedMovies = []
  lReviewMovies = []
  for dMovie in pRemote["movies"]:
    dPossibleMatch = None
    dLocalMatch = fFindExactLocalMatch(dMovie, dLocalIndex)
    if not dLocalMatch:
      dLocalMatch, dPossibleMatch = fClassifyLocalCandidates(
        dMovie,
        dLocalYearIndex,
        pArguments.fuzzy_review_threshold,
      )
    if dLocalMatch:
      lOwnedMovies.append(
        {
          "movie": dMovie,
          "matched_path": dLocalMatch["path"],
          "match_method": dLocalMatch["match_method"],
          "similarity": dLocalMatch["similarity"],
          "normalized_local_title": dLocalMatch["normalized_local_title"],
        }
      )
    elif dPossibleMatch:
      lReviewMovies.append(
        {
          "movie": dMovie,
          "possible_local_match": dPossibleMatch,
        }
      )
    else:
      dMissingMovie = dict(dMovie)
      if pArguments.recommend_torrents:
        dMissingMovie["preferred_torrent"] = fSelectPreferredTorrent(
          dMovie,
          lTorrentPriority,
        )
      lMissingMovies.append(dMissingMovie)
  dResult = {
    "local": {
      "directories": lDirectories,
      "video_file_count": len(lEntries),
      "matching_method": (
        "normalized exact, compact, safe same-year containment, and very-high-similarity; "
        "ambiguous same-year aliases are held for review"
      ),
    },
    "remote": {
      "query": pRemote["query"],
      "pagination": pRemote["pagination"],
      "network": fNetworkReport(),
    },
    "catalog_count": len(pRemote["movies"]),
    "missing_movies": lMissingMovies,
    "owned_count": len(lOwnedMovies),
    "review_count": len(lReviewMovies),
    "review_movies": lReviewMovies,
  }
  if pArguments.recommend_torrents:
    dResult["torrent_priority"] = [
      {
        "rank": vRank,
        "quality": vQuality,
        "type": vTorrentType,
      }
      for vRank, (vQuality, vTorrentType) in enumerate(lTorrentPriority, start=1)
    ]
  # El CSV documenta todo el catálogo con estado owned/review/missing, así que
  # necesita las coincidencias aunque no se hayan pedido para el informe JSON.
  if pArguments.show_owned or pArguments.format == "csv":
    dResult["owned_movies"] = lOwnedMovies
  return dResult


def fHandleCompare(pArguments):
  return fCompareMoviesWithDirectories(pArguments, fFetchMovies(pArguments))


def fHandleRecompare(pArguments):
  vReportPath = Path(pArguments.report).expanduser().resolve()
  try:
    dSaved = json.loads(vReportPath.read_text(encoding="utf-8"))
  except OSError as vError:
    raise RuntimeError(f"Could not read {vReportPath}: {vError}") from vError
  except json.JSONDecodeError as vError:
    raise RuntimeError(f"Saved report is not valid JSON: {vReportPath}") from vError
  lMovies = []
  sMovieIds = set()
  lSources = []
  if isinstance(dSaved.get("movies"), list):
    lSources.extend(dSaved["movies"])
  for dEntry in dSaved.get("owned_movies") or []:
    if isinstance(dEntry, dict) and isinstance(dEntry.get("movie"), dict):
      lSources.append(dEntry["movie"])
  for dEntry in dSaved.get("review_movies") or []:
    if isinstance(dEntry, dict) and isinstance(dEntry.get("movie"), dict):
      lSources.append(dEntry["movie"])
  lSources.extend(dSaved.get("missing_movies") or [])
  for dSourceMovie in lSources:
    if not isinstance(dSourceMovie, dict):
      continue
    vMovieId = dSourceMovie.get("id")
    if vMovieId in sMovieIds:
      continue
    sMovieIds.add(vMovieId)
    dMovie = dict(dSourceMovie)
    dMovie.pop("preferred_torrent", None)
    lMovies.append(dMovie)
  if not lMovies:
    raise RuntimeError(f"No movies found in saved report: {vReportPath}")
  lMovies.sort(
    key=lambda pMovie: int(pMovie.get("date_uploaded_unix") or 0),
    reverse=True,
  )
  dSavedRemote = dSaved.get("remote") or {}
  dRemote = {
    "query": dSavedRemote.get("query") or dSaved.get("query") or {},
    "pagination": dSavedRemote.get("pagination")
    or dSaved.get("pagination")
    or {
      "api_movie_count": len(lMovies),
      "pages_fetched": 0,
      "returned_count": len(lMovies),
    },
    "movies": lMovies,
  }
  return fCompareMoviesWithDirectories(pArguments, dRemote)


def fAddConnectionArguments(pParser):
  pParser.add_argument(
    "--site-base",
    default=os.environ.get("YTS_SITE_BASE", cDefaultSiteBase),
    help="YTS website base URL (default: %(default)s)",
  )
  pParser.add_argument(
    "--api-base",
    default=os.environ.get("YTS_API_BASE", cDefaultApiBase),
    help="YTS API v2 base URL, or 'auto' to discover it (default: %(default)s)",
  )
  pParser.add_argument(
    "--timeout",
    type=float,
    default=30.0,
    help="Network timeout in seconds (default: %(default)s)",
  )
  pParser.add_argument(
    "--request-delay",
    type=float,
    default=cDefaultRequestDelay,
    help="Delay between paginated API requests (default: %(default)s)",
  )
  pParser.add_argument(
    "--max-retries",
    type=int,
    default=cDefaultMaxRetries,
    help="Retries per request on 429, 5xx or connection errors (default: %(default)s)",
  )
  pParser.add_argument(
    "--retry-backoff",
    type=float,
    default=cDefaultRetryBackoff,
    help="Base seconds for the exponential backoff (default: %(default)s)",
  )
  pParser.add_argument(
    "--format",
    choices=["csv", "html", "json", "markdown"],
    default="json",
    help="Output format (default: %(default)s)",
  )
  pParser.add_argument(
    "--output",
    help="Write the selected output format to this file",
  )


def fAddListArguments(pParser, pDefaultGenre="sci-fi", pDefaultPages=1):
  pParser.add_argument("--genre", default=pDefaultGenre)
  pParser.add_argument("--year", type=int)
  pParser.add_argument("--quality", default="all")
  pParser.add_argument(
    "--minimum-rating",
    type=fBoundedInt(0, 9),
    metavar="0-9",
    default=0,
  )
  pParser.add_argument("--query")
  pParser.add_argument("--sort", choices=sorted(cSortMap), default="latest")
  pParser.add_argument("--order", choices=["asc", "desc"], default="desc")
  pParser.add_argument("--language", default="all")
  pParser.add_argument("--since", help="Only include uploads on or after YYYY-MM-DD")
  pParser.add_argument("--limit", type=fBoundedInt(1, 50), metavar="1-50", default=50)
  pParser.add_argument("--page", type=int, default=1)
  pParser.add_argument(
    "--pages",
    type=int,
    default=pDefaultPages,
    help="Number of API pages; use 0 for all matching pages (default: %(default)s)",
  )


def fAddLocatorArguments(pParser):
  pParser.add_argument("locator", help="Title, YTS ID, IMDb ID, or YTS movie URL")
  pParser.add_argument("--year", type=int, help="Disambiguate remakes with the same title")
  pParser.add_argument("--with-images", action="store_true")
  pParser.add_argument("--with-cast", action="store_true")


def fAddCollectionArguments(pParser):
  pParser.add_argument("directories", nargs="+")
  pParser.add_argument(
    "--extensions",
    help="Comma-separated video extensions; defaults to common video formats",
  )
  pParser.add_argument("--no-recursive", action="store_true")
  pParser.add_argument("--show-owned", action="store_true")
  pParser.add_argument("--recommend-torrents", action="store_true")
  pParser.add_argument(
    "--torrent-priority",
    default=cDefaultTorrentPriority,
    help="Comma-separated quality:type preference (default: %(default)s)",
  )
  pParser.add_argument(
    "--fuzzy-review-threshold",
    type=float,
    default=0.72,
    help="Hold same-year local aliases at or above this similarity for review (default: %(default)s)",
  )


def fBuildParser():
  vParser = argparse.ArgumentParser(
    description="Query YTS science-fiction metadata and compare it with local movie files.",
  )
  fAddConnectionArguments(vParser)
  vSubparsers = vParser.add_subparsers(dest="command", required=True)

  vDiscoverParser = vSubparsers.add_parser(
    "discover",
    help="Discover the current API v2 base from the YTS documentation page",
  )
  vDiscoverParser.set_defaults(handler=fHandleDiscover)

  vBrowseParser = vSubparsers.add_parser(
    "browse-url",
    help="Build a YTS browse-movies URL",
  )
  vBrowseParser.add_argument("--query")
  vBrowseParser.add_argument("--quality", default="all")
  vBrowseParser.add_argument("--genre", default="sci-fi")
  vBrowseParser.add_argument(
    "--minimum-rating",
    type=fBoundedInt(0, 9),
    metavar="0-9",
    default=0,
  )
  vBrowseParser.add_argument(
    "--sort",
    choices=["latest", "year", "alphabetical"],
    default="latest",
  )
  vBrowseParser.add_argument("--year", type=int)
  vBrowseParser.add_argument("--language", default="all")
  vBrowseParser.add_argument("--page", type=int, default=1)
  vBrowseParser.set_defaults(handler=fHandleBrowseUrl)

  vListParser = vSubparsers.add_parser("list", help="List and filter YTS movies")
  fAddListArguments(vListParser)
  vListParser.set_defaults(handler=fHandleList)

  vDetailsParser = vSubparsers.add_parser("details", help="Get one movie's details")
  fAddLocatorArguments(vDetailsParser)
  vDetailsParser.set_defaults(handler=fHandleDetails)

  vTorrentsParser = vSubparsers.add_parser(
    "torrents",
    help="Get direct torrent and magnet links for one movie",
  )
  fAddLocatorArguments(vTorrentsParser)
  vTorrentsParser.add_argument(
    "--type",
    dest="torrent_type",
    choices=["all", "bluray", "web"],
    default="all",
  )
  vTorrentsParser.add_argument(
    "--quality",
    dest="torrent_quality",
    default="all",
  )
  vTorrentsParser.add_argument("--codec", default="all")
  vTorrentsParser.set_defaults(handler=fHandleTorrents)

  vSuggestionsParser = vSubparsers.add_parser(
    "suggestions",
    help="Get YTS suggestions related to one movie",
  )
  fAddLocatorArguments(vSuggestionsParser)
  vSuggestionsParser.set_defaults(handler=fHandleSuggestions)

  vParentalParser = vSubparsers.add_parser(
    "parental-guides",
    help="Get parental guides for one movie",
  )
  fAddLocatorArguments(vParentalParser)
  vParentalParser.set_defaults(handler=fHandleParentalGuides)

  vCompareParser = vSubparsers.add_parser(
    "compare",
    help="Compare YTS results with video files in one or more local directories",
  )
  fAddCollectionArguments(vCompareParser)
  fAddListArguments(vCompareParser)
  vCompareParser.set_defaults(handler=fHandleCompare)

  vRecompareParser = vSubparsers.add_parser(
    "recompare",
    help="Recompare local directories using movies from a saved JSON report",
  )
  vRecompareParser.add_argument("report")
  fAddCollectionArguments(vRecompareParser)
  vRecompareParser.set_defaults(handler=fHandleRecompare)
  return vParser


def fValidateArguments(pArguments):
  pArguments.site_base = fNormalizeBase(pArguments.site_base)
  if pArguments.api_base != "auto":
    pArguments.api_base = fNormalizeBase(pArguments.api_base)
  if pArguments.request_delay < 0:
    raise ValueError("--request-delay cannot be negative")
  if pArguments.timeout <= 0:
    raise ValueError("--timeout must be greater than zero")
  if pArguments.max_retries < 0:
    raise ValueError("--max-retries cannot be negative")
  if pArguments.retry_backoff <= 0:
    raise ValueError("--retry-backoff must be greater than zero")
  if hasattr(pArguments, "page") and pArguments.page < 1:
    raise ValueError("--page must be at least 1")
  if hasattr(pArguments, "pages") and pArguments.pages < 0:
    raise ValueError("--pages cannot be negative")
  if hasattr(pArguments, "since"):
    fParseDate(pArguments.since)
  if hasattr(pArguments, "fuzzy_review_threshold"):
    if not 0 <= pArguments.fuzzy_review_threshold <= 1:
      raise ValueError("--fuzzy-review-threshold must be between 0 and 1")
  # Se valida antes de tocar la red: con --pages 0 el catálogo de ciencia
  # ficción son más de cien peticiones que no sirven de nada si luego falla
  # una ruta mal escrita o una prioridad de torrents inválida.
  if hasattr(pArguments, "torrent_priority"):
    fParseTorrentPriority(pArguments.torrent_priority)
  if hasattr(pArguments, "directories"):
    for vDirectoryValue in pArguments.directories:
      vDirectory = Path(vDirectoryValue).expanduser().resolve()
      if not vDirectory.is_dir():
        raise ValueError(f"Not a directory: {vDirectory}")


def fMain():
  vParser = fBuildParser()
  vArguments = vParser.parse_args()
  try:
    fValidateArguments(vArguments)
    dResult = vArguments.handler(vArguments)
    fWriteOutput(
      vArguments.command,
      dResult,
      vArguments.format,
      vArguments.output,
    )
    return 0
  except (RuntimeError, ValueError, OSError) as vError:
    print(f"error: {vError}", file=sys.stderr)
    return 1


if __name__ == "__main__":
  sys.exit(fMain())

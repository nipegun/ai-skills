#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3

import argparse
import concurrent.futures
import datetime
import json
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


cDefaultApiBase = "https://movies-api.accel.li/api/v2"
cDefaultSiteBase = "https://yts.gg"
cUserAgent = "yts-scifi-parser/1.0 (+metadata client)"
cRateLimitHeaders = [
  "retry-after",
  "x-ratelimit-limit",
  "x-ratelimit-remaining",
  "x-ratelimit-reset",
  "ratelimit-limit",
  "ratelimit-remaining",
  "ratelimit-reset",
  "cf-ray",
  "server",
]
cThrottleStatuses = {403, 429, 503, 502, 504}
cTransientRatioLimit = 0.3


def fBuildProbeUrl(pApiBase):
  dParameters = {
    "limit": 1,
    "page": 1,
    "sort_by": "date_added",
  }
  vBase = pApiBase.rstrip("/")
  return f"{vBase}/list_movies.json?{urllib.parse.urlencode(dParameters)}"


def fProbeOnce(pUrl, pTimeout):
  dHeaders = {
    "Accept": "application/json",
    "User-Agent": cUserAgent,
  }
  vRequest = urllib.request.Request(pUrl, headers=dHeaders)
  vStarted = time.monotonic()
  dResult = {
    "status": None,
    "elapsed": None,
    "headers": {},
    "error": None,
    "throttled": False,
    "transient": False,
  }
  vResponse = None
  try:
    vResponse = urllib.request.urlopen(vRequest, timeout=pTimeout)
    vResponse.read()
    dResult["status"] = vResponse.status
    dResult["headers"] = fPickHeaders(vResponse.headers)
  except urllib.error.HTTPError as vError:
    dResult["status"] = vError.code
    dResult["headers"] = fPickHeaders(vError.headers)
    # Sólo un código explícito del servidor demuestra limitación de tasa.
    dResult["throttled"] = vError.code in cThrottleStatuses
    try:
      vError.read()
    except OSError:
      pass
  except urllib.error.URLError as vError:
    # Un corte de conexión aislado es ruido de red, no un bloqueo: se cuenta
    # aparte y sólo pesa si se repite en la misma ráfaga.
    dResult["error"] = str(vError.reason)
    dResult["transient"] = True
  except OSError as vError:
    dResult["error"] = str(vError)
    dResult["transient"] = True
  finally:
    if vResponse is not None:
      vResponse.close()
    dResult["elapsed"] = round(time.monotonic() - vStarted, 4)
  return dResult


def fPickHeaders(pHeaders):
  dPicked = {}
  if pHeaders is None:
    return dPicked
  for vName in cRateLimitHeaders:
    vValue = pHeaders.get(vName)
    if vValue is not None:
      dPicked[vName] = vValue
  return dPicked


def fRunLevel(pUrl, pRate, pRequests, pTimeout):
  vInterval = 1.0 / pRate
  # El despachador marca el ritmo de salida y los hilos absorben la latencia;
  # de forma secuencial el rate real quedaría limitado a 1/latencia.
  vWorkers = max(2, min(pRequests, int(pRate * 4) + 2))
  lFutures = []
  vStarted = time.monotonic()
  with concurrent.futures.ThreadPoolExecutor(max_workers=vWorkers) as vPool:
    for vIndex in range(pRequests):
      vDue = vStarted + vIndex * vInterval
      vSleep = vDue - time.monotonic()
      if vSleep > 0:
        time.sleep(vSleep)
      lFutures.append(vPool.submit(fProbeOnce, pUrl, pTimeout))
    vDispatchElapsed = time.monotonic() - vStarted
    lResults = [vFuture.result() for vFuture in lFutures]
  return lResults, vDispatchElapsed, time.monotonic() - vStarted


def fSummarizeLevel(pTarget, pResults, pDispatchElapsed, pTotalElapsed):
  lLatencies = [
    dResult["elapsed"]
    for dResult in pResults
    if dResult["elapsed"] is not None and dResult["status"] == 200
  ]
  dStatusCounts = {}
  for dResult in pResults:
    vKey = str(dResult["status"]) if dResult["status"] else f"error:{dResult['error']}"
    dStatusCounts[vKey] = dStatusCounts.get(vKey, 0) + 1
  lThrottled = [dResult for dResult in pResults if dResult["throttled"]]
  lTransient = [dResult for dResult in pResults if dResult["transient"]]
  dHeaders = {}
  for dResult in pResults:
    dHeaders.update(dResult["headers"])
  vTransientRatio = len(lTransient) / len(pResults) if pResults else 0
  return {
    "target_rate": pTarget,
    "requests": len(pResults),
    "dispatch_rate": (
      round(len(pResults) / pDispatchElapsed, 2) if pDispatchElapsed > 0 else None
    ),
    "total_elapsed": round(pTotalElapsed, 3),
    "status_counts": dStatusCounts,
    "throttled_count": len(lThrottled),
    "transient_count": len(lTransient),
    "transient_ratio": round(vTransientRatio, 3),
    "suspect": bool(lThrottled) or vTransientRatio >= cTransientRatioLimit,
    "median_latency": round(statistics.median(lLatencies), 4) if lLatencies else None,
    "p90_latency": fPercentile(lLatencies, 0.90),
    "p99_latency": fPercentile(lLatencies, 0.99),
    "max_latency": round(max(lLatencies), 4) if lLatencies else None,
    "stalled_count": len([vValue for vValue in lLatencies if vValue >= 5.0]),
    "latencies": sorted(round(vValue, 4) for vValue in lLatencies),
    "headers_seen": dHeaders,
  }


def fPercentile(pValues, pFraction):
  if not pValues:
    return None
  lSorted = sorted(pValues)
  vIndex = min(len(lSorted) - 1, int(round(pFraction * (len(lSorted) - 1))))
  return round(lSorted[vIndex], 4)


def fConfirmBlock(pUrl, pTimeout, pAttempts, pPause):
  # Un nivel sospechoso se confirma en reposo: si el servicio responde con el
  # tráfico ya parado, lo que se vio era ruido y no una limitación de tasa.
  lConfirmations = []
  for vIndex in range(pAttempts):
    time.sleep(pPause)
    dResult = fProbeOnce(pUrl, pTimeout)
    lConfirmations.append(
      {
        "status": dResult["status"],
        "error": dResult["error"],
        "throttled": dResult["throttled"],
        "transient": dResult["transient"],
      }
    )
    if dResult["status"] == 200:
      return False, lConfirmations
  return True, lConfirmations


def fMeasureRecovery(pUrl, pTimeout, pMaxWait, pStep):
  vStarted = time.monotonic()
  while True:
    dResult = fProbeOnce(pUrl, pTimeout)
    vWaited = round(time.monotonic() - vStarted, 2)
    if dResult["status"] == 200:
      return {
        "recovered": True,
        "seconds_until_recovery": vWaited,
        "status": dResult["status"],
      }
    if time.monotonic() - vStarted >= pMaxWait:
      return {
        "recovered": False,
        "seconds_waited": vWaited,
        "status": dResult["status"],
        "error": dResult["error"],
      }
    time.sleep(pStep)


def fParseLevels(pValue):
  lLevels = []
  for vItem in pValue.split(","):
    vItem = vItem.strip()
    if not vItem:
      continue
    try:
      vLevel = float(vItem)
    except ValueError as vError:
      raise ValueError(f"Invalid rate '{vItem}'") from vError
    if vLevel <= 0:
      raise ValueError("Rates must be greater than zero")
    lLevels.append(vLevel)
  if not lLevels:
    raise ValueError("The rate ladder cannot be empty")
  return sorted(lLevels)


def fRunProbe(pArguments):
  vUrl = fBuildProbeUrl(pArguments.api_base)
  lLevels = fParseLevels(pArguments.levels)
  lLevelSummaries = []
  dRecovery = None
  vBlockedRate = None
  vHighestCleanRate = None

  for vRate in lLevels:
    lResults, vDispatchElapsed, vTotalElapsed = fRunLevel(
      vUrl,
      vRate,
      pArguments.burst,
      pArguments.timeout,
    )
    dSummary = fSummarizeLevel(vRate, lResults, vDispatchElapsed, vTotalElapsed)
    print(
      f"  {vRate:>5.1f} req/s -> {dSummary['status_counts']} "
      f"(salida real {dSummary['dispatch_rate']} req/s, "
      f"mediana {dSummary['median_latency']}s, máx {dSummary['max_latency']}s)",
      file=sys.stderr,
    )
    if dSummary["suspect"]:
      vConfirmed, lConfirmations = fConfirmBlock(
        vUrl,
        pArguments.timeout,
        pArguments.confirm_attempts,
        pArguments.confirm_pause,
      )
      dSummary["confirmations"] = lConfirmations
      dSummary["confirmed_block"] = vConfirmed
      print(
        f"        sospecha -> {'BLOQUEO CONFIRMADO' if vConfirmed else 'ruido de red, se continúa'}",
        file=sys.stderr,
      )
      lLevelSummaries.append(dSummary)
      if vConfirmed:
        vBlockedRate = vRate
        break
    else:
      lLevelSummaries.append(dSummary)
    if not dSummary.get("confirmed_block"):
      vHighestCleanRate = vRate
    time.sleep(pArguments.cooldown)

  if vBlockedRate is not None:
    print("  midiendo la recuperación...", file=sys.stderr)
    dRecovery = fMeasureRecovery(
      vUrl,
      pArguments.timeout,
      pArguments.max_recovery_wait,
      pArguments.recovery_step,
    )

  return {
    "probe_url": vUrl,
    "probed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "burst_size": pArguments.burst,
    "levels": lLevelSummaries,
    "highest_clean_rate": vHighestCleanRate,
    "blocked_rate": vBlockedRate,
    "recovery": dRecovery,
  }


def fBuildParser():
  vParser = argparse.ArgumentParser(
    description="Measure the request rate at which YTS starts throttling or blocking.",
  )
  vParser.add_argument("--api-base", default=cDefaultApiBase)
  vParser.add_argument("--site-base", default=cDefaultSiteBase)
  vParser.add_argument("--timeout", type=float, default=30.0)
  vParser.add_argument(
    "--levels",
    default="1,2,4,8,16",
    help="Comma-separated request rates to try, ascending (default: %(default)s)",
  )
  vParser.add_argument(
    "--burst",
    type=int,
    default=10,
    help="Requests sent at each rate (default: %(default)s)",
  )
  vParser.add_argument(
    "--cooldown",
    type=float,
    default=5.0,
    help="Idle seconds between levels (default: %(default)s)",
  )
  vParser.add_argument("--confirm-attempts", type=int, default=3)
  vParser.add_argument("--confirm-pause", type=float, default=3.0)
  vParser.add_argument("--recovery-step", type=float, default=5.0)
  vParser.add_argument("--max-recovery-wait", type=float, default=300.0)
  vParser.add_argument("--output")
  return vParser


def fMain():
  vParser = fBuildParser()
  vArguments = vParser.parse_args()
  try:
    dResult = fRunProbe(vArguments)
    vText = json.dumps(dResult, indent=2, ensure_ascii=False)
    if vArguments.output:
      with open(vArguments.output, "w", encoding="utf-8") as vFile:
        vFile.write(vText + "\n")
      print(vArguments.output)
    else:
      print(vText)
    return 0
  except (RuntimeError, ValueError, OSError) as vError:
    print(f"error: {vError}", file=sys.stderr)
    return 1


if __name__ == "__main__":
  sys.exit(fMain())

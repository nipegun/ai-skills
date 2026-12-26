"""CSS tokens from product palettes or theme material.

Color math adapted to Python from Impeccable, crates/foundation/src/color.rs
(Copyright 2025 Paul Bakaus, Apache-2.0) and Hallmark's theme.mjs (MIT).
Changes: opaque colors only, linear sRGB clipping, semantic pair selection.
See ../NOTICE.md for source revisions and terms.
"""

import math
import re
from functools import lru_cache

from catalog import fById

cNumber = r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
cOklch = re.compile(
  rf"oklch\(\s*({cNumber})(%?)\s+({cNumber})\s+([+-]?{cNumber})(?:deg)?\s*\)",
  re.IGNORECASE,
)


def fLinear(pByte):
  vChannel = pByte / 255
  return vChannel / 12.92 if vChannel <= 0.04045 else ((vChannel + 0.055) / 1.055) ** 2.4


def fLinearRgb(pColor):
  vColor = pColor.strip()
  if re.fullmatch(r"#[a-fA-F0-9]{3}(?:[a-fA-F0-9]{3})?", vColor):
    vHex = vColor[1:]
    if len(vHex) == 3:
      vHex = "".join(vDigit * 2 for vDigit in vHex)
    return tuple(fLinear(vByte) for vByte in bytes.fromhex(vHex))
  vMatch = cOklch.fullmatch(vColor)
  if not vMatch:
    raise ValueError("Use #RGB, #RRGGBB or opaque oklch(60% 0.12 240) colors.")
  vLight = float(vMatch[1]) / (100 if vMatch[2] else 1)
  vChroma = float(vMatch[3])
  vHue = float(vMatch[4])
  if not (0 <= vLight <= 1 and 0 <= vChroma <= 1 and math.isfinite(vHue)):
    raise ValueError("Expected lightness 0..1 or 0..100%, chroma 0..1 and a finite hue.")
  vRadians = math.radians(vHue % 360)
  vA, vB = vChroma * math.cos(vRadians), vChroma * math.sin(vRadians)
  vL = (vLight + 0.3963377774 * vA + 0.2158037573 * vB) ** 3
  vM = (vLight - 0.1055613458 * vA - 0.0638541728 * vB) ** 3
  vS = (vLight - 0.0894841775 * vA - 1.2914855480 * vB) ** 3
  return (
    4.0767416621 * vL - 3.3077115913 * vM + 0.2309699292 * vS,
    -1.2684380046 * vL + 2.6097574011 * vM - 0.3413193965 * vS,
    -0.0041960863 * vL - 0.7034186147 * vM + 1.7076147010 * vS,
  )


@lru_cache(maxsize=256)
def fLuminance(pColor):
  aChannels = fLinearRgb(pColor)
  return sum(vWeight * max(0, min(1, vChannel))
             for vWeight, vChannel in zip((0.2126, 0.7152, 0.0722), aChannels))


def fRatio(pFirst, pSecond):
  vDim, vBright = sorted((fLuminance(pFirst), fLuminance(pSecond)))
  return (vBright + 0.05) / (vDim + 0.05)


def fContrast(pFirst, pSecond):
  vRatio = fRatio(pFirst, pSecond)
  vClipped = any(vValue < -0.000001 or vValue > 1.000001
                 for vColor in (pFirst, pSecond) for vValue in fLinearRgb(vColor))
  return {
    "ratio": math.floor(vRatio * 100) / 100,
    "normalTextAA": vRatio >= 4.5,
    "largeTextAA": vRatio >= 3,
    "nonText3to1": vRatio >= 3,
    "clippedToSRGB": vClipped,
  }


def fReadable(pCandidates, pBackgrounds, pMinimum=4.5):
  for vCandidate in (*pCandidates, "#000000", "#FFFFFF"):
    if all(fRatio(vCandidate, vBackground) >= pMinimum for vBackground in pBackgrounds):
      return vCandidate
  raise ValueError("These backgrounds require separate foregrounds.")


def fSeed(pSource):
  if pSource.isdecimal():
    dRow = fById("color", pSource)
    return {
      "canvas": dRow["Background"], "surface": dRow["Card"], "ink": dRow["Foreground"],
      "muted": dRow["Muted Foreground"], "divider": dRow["Border"],
      "action": dRow["Primary"], "on-action": dRow["On Primary"], "focus": dRow["Ring"],
      "font-body": "system-ui, sans-serif", "font-display": "var(--wf-font-body)",
      "display-weight": "700", "display-tracking": "-0.02em", "radius": "0.5rem",
    }
  dTheme = fById("theme", pSource)["tokens"]
  return {
    "canvas": dTheme["color-paper"], "surface": dTheme["color-paper-2"],
    "ink": dTheme["color-ink"], "muted": dTheme["color-muted"], "divider": dTheme["color-rule"],
    "action": dTheme["color-accent"], "on-action": dTheme["color-accent-ink"],
    "focus": dTheme["color-focus"], "font-display": dTheme["font-display"],
    "font-body": dTheme["font-body"].replace("var(--font-display)", "var(--wf-font-display)"),
    "display-weight": dTheme["display-weight"], "display-tracking": dTheme["tracking-display"],
    "radius": dTheme["radius-card"],
  }


def fTokens(pSource, pMode, pBrand):
  dTokens = fSeed(pSource)
  if pBrand:
    dTokens["action"] = pBrand.strip()
  aSurfaces = (dTokens["canvas"], dTokens["surface"])
  vInk = fReadable([dTokens["ink"]], aSurfaces)
  vAction = dTokens["action"]
  dTokens.update({
    "ink": vInk,
    "muted": fReadable([dTokens["muted"], vInk], aSurfaces),
    "on-action": fReadable([dTokens["on-action"], vInk, dTokens["canvas"]], (vAction,)),
    "action-edge": fReadable([vAction, vInk], aSurfaces, 3),
    "focus": fReadable([dTokens["focus"], vAction, vInk], aSurfaces, 3),
    "link": fReadable([vAction, vInk], aSurfaces),
    "space-1": "0.25rem", "space-2": "0.5rem", "space-3": "0.75rem",
    "space-4": "1rem", "space-6": "1.5rem", "space-8": "2rem",
    "text-body": "1.125rem" if pMode == "read" else "1rem",
    "text-display": {
      "operate": "clamp(1.375rem, 1.2rem + 0.8vw, 2rem)",
      "read": "clamp(2rem, 1.55rem + 2vw, 3.25rem)",
      "persuade": "clamp(2.25rem, 1.5rem + 4vw, 5.5rem)",
      "experience": "clamp(2.5rem, 1.5rem + 6vw, 7.5rem)",
    }[pMode],
    "leading-body": "1.6" if pMode == "read" else "1.45",
    "gutter": "clamp(1rem, 3vw, 2rem)" if pMode == "operate" else "clamp(1rem, 5vw, 5rem)",
    "duration": "160ms" if pMode in ("operate", "read") else "240ms",
    "ease-out": "cubic-bezier(0.16, 1, 0.3, 1)",
  })
  return dTokens


def fCss(pTokens):
  vScheme = "dark" if fLuminance(pTokens["canvas"]) < fLuminance(pTokens["ink"]) else "light"
  lLines = [":root {", f"  color-scheme: {vScheme};"]
  lLines.extend(f"  --wf-{vKey}: {vValue};" for vKey, vValue in pTokens.items())
  lLines.extend(["}", "", "@media (prefers-reduced-motion: reduce) {",
                 "  :root {", "    --wf-duration: 0ms;", "  }", "}"])
  return "\n".join(lLines)

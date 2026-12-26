#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3

"""Read-only design catalog and token generator. Python standard library only."""

import argparse
import json
import sys

sys.dont_write_bytecode = True

from catalog import dFields, fProfile, fSearch, fThemes
from palette import fContrast, fCss, fTokens

dModes = {
  "operate": {
    "start": "Expose the working data, current selection and next action together.",
    "constraint": "Keep controls stable when filters, permissions or results change.",
  },
  "read": {
    "start": "Lead with the reader's question and a navigable reading column.",
    "constraint": "Keep the reading position and anchor links usable on a narrow screen.",
  },
  "persuade": {
    "start": "Pair a specific promise with real evidence and a working first step.",
    "constraint": "Keep the offer and the cost or commitment understandable before the action.",
  },
  "experience": {
    "start": "Let the subject or interaction occupy the opening view.",
    "constraint": "Provide a direct path to content with a keyboard and reduced motion.",
  },
}


def fBrief(pArgs):
  ldProducts = fSearch("product", pArgs.query, 2)
  ldThemes = fThemes(pArgs.query, pArgs.genre, pArgs.paper)
  dResult = {
    "mode": pArgs.mode, **dModes[pArgs.mode],
    "productOptions": [fProfile(dRow, pArgs.mode) for dRow in ldProducts],
    "themeOptions": ldThemes,
  }
  if not ldProducts or not ldThemes:
    dResult["hint"] = "For missing options, try English subject keywords or relax theme filters."
  return dResult


def fExport(pArgs):
  dTokens = fTokens(pArgs.source, pArgs.mode, pArgs.brand)
  if not pArgs.json:
    return fCss(dTokens)
  aPairs = [
    (vForeground, vBackground)
    for vBackground in ("canvas", "surface")
    for vForeground in ("ink", "muted", "link", "action-edge", "focus")
  ]
  aPairs.append(("on-action", "action"))
  return {
    "source": pArgs.source, "mode": pArgs.mode, "tokens": dTokens,
    "pairs": {f"{vFg}/{vBg}": fContrast(dTokens[vFg], dTokens[vBg]) for vFg, vBg in aPairs},
  }


def fMain():
  vParser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
  vActions = vParser.add_subparsers(dest="action", required=True)
  vBrief = vActions.add_parser("brief", help="Find relevant products and different visual directions.")
  vBrief.add_argument("query", help="Subject, user task and tone. English has the widest coverage.")
  vBrief.add_argument("--genre", choices=("editorial", "modern-minimal", "atmospheric", "playful"))
  vBrief.add_argument("--paper", choices=("light", "mid", "dark"), help="Filter theme backgrounds only.")
  vSearch = vActions.add_parser("search", help="Look up individual catalog rows, including code examples.")
  vSearch.add_argument("domain", choices=sorted(dFields))
  vSearch.add_argument("query", help="Keywords, exact name or record number.")
  vSearch.add_argument("-n", type=int, default=3, choices=range(1, 11), metavar="1..10")
  vTokens = vActions.add_parser("tokens", help="Print semantic CSS custom properties.")
  vTokens.add_argument("source", help="Theme slug or product number.")
  vTokens.add_argument("--brand", help="Override the action fill with an opaque hex or OKLCH color.")
  vTokens.add_argument("--json", action="store_true", help="Return tokens and pair ratios as JSON.")
  for vCommand in (vBrief, vTokens):
    vCommand.add_argument("--mode", required=True, choices=tuple(dModes))
  vContrast = vActions.add_parser("contrast", help="Estimate contrast for two opaque colors in sRGB.")
  vContrast.add_argument("foreground")
  vContrast.add_argument("background")
  vArgs = vParser.parse_args()
  try:
    match vArgs.action:
      case "search":
        vResult = fSearch(vArgs.domain, vArgs.query, vArgs.n)
      case "brief":
        vResult = fBrief(vArgs)
      case "tokens":
        vResult = fExport(vArgs)
      case "contrast":
        vResult = fContrast(vArgs.foreground, vArgs.background)
    print(vResult if isinstance(vResult, str) else json.dumps(vResult, ensure_ascii=False, indent=2))
  except (ValueError, KeyError, OSError) as vError:
    vParser.error(str(vError))


if __name__ == "__main__":
  fMain()

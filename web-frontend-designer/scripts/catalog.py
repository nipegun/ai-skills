"""Local catalog. Adapted from UI UX Pro Max's BM25 and Hallmark's theme selection.

Changes: selected web domains, Spanish search aliases, deterministic ranking,
diversity within matching results, and read-only lookups. See ../NOTICE.md.
"""

import csv
import json
import math
import re
import unicodedata
from collections import Counter
from functools import cache
from pathlib import Path

cData = Path(__file__).resolve().parents[1] / "data"
dFields = {
  "product": ("products", "Product Type", "Keywords"),
  "color": ("colors", "Product Type", "Notes"),
  "style": ("styles", "Style Category", "Style ID", "Aliases", "Keywords", "Best For", "Type"),
  "typography": ("typography", "Font Pairing Name", "Category", "Heading Font", "Body Font",
                 "Mood/Style Keywords", "Best For"),
  "landing": ("landing", "Pattern Name", "Pattern ID", "Keywords", "Aliases", "Section Order"),
  "chart": ("charts", "Data Type", "Keywords", "Best Chart Type", "When to Use", "A11y Fallback"),
  "ux": ("ux-guidelines", "Issue", "Category", "Description", "Do"),
  "motion": ("motion", "Category", "Keywords", "Trigger", "Intensity Tier"),
  "icon": ("icons", "Icon Name", "Keywords", "Category", "Best For"),
  "react-performance": ("react-performance", "Issue", "Category", "Keywords", "Description"),
  "theme": ("themes", "slug", "keywords", "genre", "material", "display", "paper"),
}
aStacks = (
  "angular", "astro", "html-tailwind", "laravel", "nextjs", "nuxt-ui", "nuxtjs",
  "react", "shadcn", "svelte", "threejs", "vue",
)
for vStack in aStacks:
  dFields[vStack] = (f"stacks/{vStack}", "Guideline", "Category", "Description", "Do")

sStop = set("""
  a an and are as at by for from in is of on or the to with this our your
  make create build design website please
  al con de del el en es la las lo los o para por que se un una unos unas y
  crea crear disena disenar hacer necesito quiero sitio
""".split())
dAliases = {
  "accesibilidad": "accessibility", "accesible": "accessible", "agenda": "calendar",
  "agencia": "agency", "almacen": "inventory", "analitica": "analytics",
  "animaciones": "animation", "animacion": "animation", "aplicacion": "app",
  "archivo": "archive", "articulo": "article", "banca": "banking", "banco": "bank",
  "barra": "bar", "boton": "button", "botones": "button", "buscador": "search",
  "busqueda": "search", "cafeteria": "cafe", "carrito": "cart", "catalogo": "catalogue",
  "citas": "appointment", "claro": "light", "clinica": "clinic", "coleccion": "collection",
  "colores": "color", "comercio": "commerce", "compras": "shopping", "contraste": "contrast",
  "cursos": "course", "datos": "data", "dialogo": "dialog", "directorio": "directory",
  "documentacion": "documentation", "educacion": "education", "elegante": "elegant",
  "empresa": "business", "enfoque": "focus", "errores": "error", "facturas": "invoice",
  "filtros": "filters", "finanzas": "finance", "financiero": "financial",
  "foco": "focus", "formulario": "form", "formularios": "forms", "fotografia": "photography",
  "fuentes": "fonts", "galeria": "gallery", "grafico": "chart", "graficos": "chart",
  "inicio": "home", "inventario": "inventory", "juegos": "game", "lectura": "reading",
  "libros": "books", "lineas": "line", "lujo": "luxury", "mapa": "map",
  "minimalista": "minimal", "moderno": "modern", "movil": "mobile", "museo": "museum",
  "musica": "music", "navegacion": "navigation", "noticias": "news", "oscuro": "dark",
  "pagos": "payment", "panel": "dashboard", "pedidos": "orders",
  "portafolio": "portfolio", "producto": "product", "reservas": "booking",
  "restaurante": "restaurant", "revista": "magazine", "salud": "healthcare",
  "tabla": "table", "tablas": "tables", "teclado": "keyboard", "tendencia": "trend",
  "tienda": "e commerce", "tipografia": "typography", "turismo": "tourism",
  "validacion": "validation", "ventas": "sales", "viajes": "travel", "vivienda": "housing",
  "ecommerce": "e commerce", "a11y": "accessibility", "dataviz": "data visualization",
}


def fWords(pText):
  vNormalized = unicodedata.normalize("NFKD", pText.casefold()).encode("ascii", "ignore").decode()
  lWords = []
  for vWord in re.findall(r"[a-z0-9]+", vNormalized):
    if vWord not in sStop:
      lWords.extend(dAliases.get(vWord, vWord).split())
  return lWords


@cache
def fRows(pDomain):
  if pDomain == "theme":
    return json.loads((cData / "themes.json").read_text(encoding="utf-8"))
  vBase = "ui-reasoning" if pDomain == "reasoning" else dFields[pDomain][0]
  with (cData / f"{vBase}.csv").open(encoding="utf-8-sig", newline="") as vStream:
    return [
      dRow for dRow in csv.DictReader(vStream)
      if dRow.get("Status") != "deprecated" and dRow.get("Platform") != "VisionOS"
    ]


def fById(pDomain, pKey):
  vField = "slug" if pDomain == "theme" else "No"
  for dRow in fRows(pDomain):
    if dRow[vField] == pKey:
      return dRow
  raise ValueError(f"Unknown {pDomain} identifier {pKey!r}")


def fRank(pDomain, pQuery, pRows):
  """BM25 with an exact-name preference and no unrelated zero-score fallback."""
  cK1, cB = 1.5, 0.75
  aFields = dFields[pDomain][1:]
  sTerms = set(fWords(pQuery))
  vKey = pQuery.casefold().strip()
  lCounts = []
  dFrequency = Counter()
  for dRow in pRows:
    vText = " ".join(dRow.get(vField) or "" for vField in aFields)
    dCount = Counter(fWords(vText))
    lCounts.append(dCount)
    dFrequency.update(dCount.keys())
  vSize = len(lCounts)
  vAverage = sum(dCount.total() for dCount in lCounts) / max(vSize, 1) or 1
  lHits = []
  for dRow, dCount in zip(pRows, lCounts):
    vExact = dRow[aFields[0]].casefold() == vKey or dRow.get("No") == vKey
    sShared = sTerms.intersection(dCount)
    if not sShared and not vExact:
      continue
    vLength = cK1 * (1 - cB + cB * dCount.total() / vAverage)
    vScore = 0.0
    for vTerm in sorted(sShared):
      vDf = dFrequency[vTerm]
      vIdf = math.log1p((vSize - vDf + 0.5) / (vDf + 0.5))
      vTf = dCount[vTerm]
      vScore += vIdf * (vTf * (cK1 + 1)) / (vTf + vLength)
    lHits.append((vExact, vScore, sorted(sShared), dRow))
  return sorted(lHits, key=lambda pHit: pHit[:2], reverse=True)


def fSearch(pDomain, pQuery, pLimit):
  lHits = fRank(pDomain, pQuery, fRows(pDomain))
  return [{"matched": lTerms, **dRow} for _, _, lTerms, dRow in lHits[:pLimit]]


def fThemes(pQuery, pGenre, pScheme, pLimit=3):
  """Keep the closest match, then vary paper, type and accent among peers."""
  ldPool = [
    dRow for dRow in fRows("theme")
    if (not pGenre or dRow["genre"] == pGenre)
    and (not pScheme or dRow["paper"] == pScheme)
  ]
  lRanked = fRank("theme", pQuery, ldPool)
  ldChoices = []
  sAxes = set()
  while lRanked and len(ldChoices) < pLimit:
    vMinimum = 0.6 * lRanked[0][1]
    vPick = 0
    for vIndex, (_, vScore, _, dRow) in enumerate(lRanked):
      if vScore < vMinimum:
        break
      if (dRow["paper"], dRow["display"], dRow["accent"]) not in sAxes:
        vPick = vIndex
        break
    _, _, lTerms, dRow = lRanked.pop(vPick)
    sAxes.add((dRow["paper"], dRow["display"], dRow["accent"]))
    ldChoices.append({
      "slug": dRow["slug"], "matched": lTerms, "genre": dRow["genre"],
      "paper": dRow["paper"], "material": dRow["material"],
    })
  return ldChoices


def fProfile(pProduct, pMode):
  vId = pProduct["No"]
  dPalette = fById("color", vId)
  dReason = fById("reasoning", vId)
  dResult = {
    "id": vId, "category": pProduct["Product Type"], "matched": pProduct["matched"],
    "consider": pProduct["Key Considerations"], "watchFor": dReason["Anti_Patterns"],
    "type": dReason["Typography_Mood"],
    "palette": {vKey: dPalette[vKey] for vKey in ("Background", "Foreground", "Primary", "On Primary")},
  }
  if pMode == "persuade":
    dResult["possibleFlow"] = pProduct["Landing Page Pattern"]
  if pMode == "operate":
    dResult["workspace"] = pProduct["Dashboard Style (if applicable)"]
  return dResult

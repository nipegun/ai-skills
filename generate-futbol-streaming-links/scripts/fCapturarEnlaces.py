#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3

# Captura los enlaces de emisión de la web futbol-libres.su y genera, para cada
# emisión, un lanzador que abre VLC y empieza a reproducir en la carpeta indicada.
#
# Flujo (rápido, por defecto sin navegador):
#   1. Descarga la agenda (HTML plano servido por el servidor).
#   2. Parsea eventos y proveedores; cada proveedor lleva la URL del reproductor
#      codificada en base64 dentro del parámetro "?r=".
#   3. Resuelve cada reproductor con una simple petición (curl/urllib): la mayoría
#      de reproductores (vidzenvivo.cc) traen el enlace .m3u8 firmado en el propio
#      HTML, así que no hace falta abrir navegador.
#   4. Escribe un lanzador ".sh" ejecutable por emisión que, al ejecutarse, vuelve
#      a firmar el enlace en el momento (token fresco, válido para la IP actual) y
#      lanza VLC. Así el enlace nunca caduca ni queda ligado a una IP fija.
#
# Modo profundo (--profundo): para los reproductores que ocultan el enlace tras
# JavaScript (esvidzypro.sbs, en su mayoría DRM), abre Chromium headless con
# Playwright e intercepta el stream. Los DRM se guardan como lanzadores .sh para el
# reproductor web; los demás, como .m3u estáticos ligados a la IP y con caducidad.

import argparse
import base64
import html
import os
import re
import shlex
import sys
import urllib.parse
import urllib.request

cUrlBase        = "https://futbol-libres.su"
cUrlAgenda      = "https://futbol-libres.su/agenda/"
cReferer        = "https://futbol-libres.su/"
cUserAgent      = "Mozilla/5.0 (X11; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0"
cTimeoutRed     = 30
cEsperaMaxMs    = 14000
cEsperaPasoMs   = 500
cRutaResolver   = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fReproducir.sh")
cRutaResolverDrm = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fReproducirDrm.sh")

def fDescargarAgenda(pUrl):
  # Descarga el HTML de la agenda usando urllib (no hace falta navegador aquí).
  try:
    vPeticion = urllib.request.Request(pUrl, headers={"User-Agent": cUserAgent, "Referer": cReferer})
    with urllib.request.urlopen(vPeticion, timeout=cTimeoutRed) as vRespuesta:
      vBytes = vRespuesta.read()
    return vBytes.decode("utf-8", errors="replace")
  except Exception as vError:
    print("Error al descargar la agenda:", type(vError).__name__, vError, file=sys.stderr)
    return None

def fDecodificarEmbed(pHref):
  # Extrae y decodifica el parámetro base64 "?r=" de un enlace de proveedor.
  try:
    vCoincidencia = re.search(r"[?&]r=([A-Za-z0-9+/=_-]+)", pHref)
    if not vCoincidencia:
      return None
    vB64 = vCoincidencia.group(1)
    vFaltan = len(vB64) % 4
    if vFaltan:
      vB64 = vB64 + ("=" * (4 - vFaltan))
    vDecodificado = base64.b64decode(vB64).decode("utf-8", errors="replace")
    return vDecodificado
  except Exception as vError:
    print("Aviso: no se pudo decodificar un embed:", vError, file=sys.stderr)
    return None

def fParsearAgenda(pHtml):
  # Devuelve una lista de diccionarios con los eventos y sus proveedores.
  ldEventos = []
  try:
    # Cada evento es un <li class="CAT"><a href="#">TITULO<span class="t">HORA</span></a><ul>...</ul></li>
    cPatronEvento = re.compile(
      r'<li\s+class="([^"]*)"><a\s+href="#">\s*(.*?)<span\s+class="t">(.*?)</span></a>\s*<ul>(.*?)</ul>',
      re.DOTALL,
    )
    cPatronProveedor = re.compile(
      r'<a\s+href="([^"]*eventos\.html\?r=[^"]+)"[^>]*>(.*?)(?:<span>(.*?)</span>)?</a>',
      re.DOTALL,
    )
    for vCoincidencia in cPatronEvento.finditer(pHtml):
      vCategoria = vCoincidencia.group(1).strip()
      vTitulo    = html.unescape(re.sub(r"\s+", " ", vCoincidencia.group(2)).strip())
      vHora      = html.unescape(vCoincidencia.group(3).strip())
      vBloqueUl  = vCoincidencia.group(4)
      ldProveedores = []
      for vProv in cPatronProveedor.finditer(vBloqueUl):
        vHref    = html.unescape(vProv.group(1).strip())
        vNombre  = html.unescape(re.sub(r"\s+", " ", vProv.group(2)).strip())
        vCalidad = html.unescape((vProv.group(3) or "").strip())
        vUrlEmbed = fDecodificarEmbed(vHref)
        if not vUrlEmbed:
          continue
        ldProveedores.append({
          "nombre": vNombre,
          "calidad": vCalidad,
          "urlEmbed": vUrlEmbed,
          "urlPagina": urllib.parse.urljoin(cUrlBase + "/", vHref),
        })
      if ldProveedores:
        ldEventos.append({
          "categoria": vCategoria,
          "titulo": vTitulo,
          "hora": vHora,
          "proveedores": ldProveedores,
        })
    return ldEventos
  except Exception as vError:
    print("Error al parsear la agenda:", type(vError).__name__, vError, file=sys.stderr)
    return ldEventos

def fResolverPorCurl(pUrlEmbed):
  # Intenta obtener el .m3u8 directamente del HTML del reproductor, sin navegador.
  # Devuelve un diccionario con el stream o None si el enlace está oculto tras JS.
  try:
    vPeticion = urllib.request.Request(pUrlEmbed, headers={"User-Agent": cUserAgent, "Referer": cReferer})
    with urllib.request.urlopen(vPeticion, timeout=cTimeoutRed) as vRespuesta:
      vHtml = vRespuesta.read().decode("utf-8", errors="replace")
    vCoincidencia = re.search(r'https?://[^ "\']+\.m3u8[^ "\']*', vHtml)
    if not vCoincidencia:
      return None
    return {
      "url": vCoincidencia.group(0),
      "referer": fOrigenDeUrl(pUrlEmbed),
      "tipo": "hls",
      "drm": False,
    }
  except Exception:
    return None

def fClasificarStream(pUrl):
  # Determina el tipo de stream y si está protegido con DRM (no reproducible en VLC).
  vUrlMinus = pUrl.lower()
  vSinQuery = vUrlMinus.split("?", 1)[0]
  vTipo = "desconocido"
  if vSinQuery.endswith(".m3u8") or ".m3u8" in vUrlMinus:
    vTipo = "hls"
  elif vSinQuery.endswith(".mpd") or ".mpd" in vUrlMinus:
    vTipo = "dash"
  vDrm = False
  if vTipo == "dash" and ("cenc" in vUrlMinus or "/enc/" in vUrlMinus):
    vDrm = True
  return vTipo, vDrm

def fEsManifiestoMaestro(pUrl):
  # Prioriza el manifiesto maestro frente a las sub-pistas (variantes de calidad).
  vUrlMinus = pUrl.lower()
  for vFragmento in ["tracks-", "mono.m3u8", "chunklist", "chunks", "/tracks", "audio="]:
    if vFragmento in vUrlMinus:
      return False
  return True

def fExtraerStream(pNavegador, pUrlEmbed, pTimeoutMs):
  # Abre el reproductor en una pestaña headless y captura la URL del stream real.
  lCapturadas = []
  vContexto = None
  vPagina = None
  try:
    vContexto = pNavegador.new_context(user_agent=cUserAgent, viewport={"width": 1280, "height": 720})
    def fCapturarPeticion(pPeticion):
      try:
        vU = pPeticion.url
        if ".m3u8" in vU or ".mpd" in vU:
          lCapturadas.append(vU)
      except Exception:
        pass
    vContexto.on("request", fCapturarPeticion)
    vPagina = vContexto.new_page()
    def fCerrarPopup(pPaginaNueva):
      # Los reproductores lanzan popups de publicidad: se cierran salvo la principal.
      try:
        if pPaginaNueva is not vPagina:
          pPaginaNueva.close()
      except Exception:
        pass
    # Se registra después de crear la página principal para no cerrarla a ella misma.
    vContexto.on("page", fCerrarPopup)
    try:
      vPagina.goto(pUrlEmbed, referer=cReferer, wait_until="domcontentloaded", timeout=cTimeoutRed * 1000)
    except Exception as vError:
      print("    Aviso al cargar el embed:", type(vError).__name__, vError, file=sys.stderr)
    vTranscurrido = 0
    vClicHecho = False
    while vTranscurrido < pTimeoutMs:
      if lCapturadas:
        # Espera breve extra para que llegue el manifiesto maestro y no solo una variante.
        try:
          vPagina.wait_for_timeout(1200)
        except Exception:
          pass
        break
      # A los ~5s sin stream, un clic en el centro por si el player exige interacción.
      if not vClicHecho and vTranscurrido >= 5000:
        try:
          vPagina.mouse.click(640, 360)
        except Exception:
          pass
        vClicHecho = True
      try:
        vPagina.wait_for_timeout(cEsperaPasoMs)
      except Exception:
        break
      vTranscurrido += cEsperaPasoMs
    dStream = fElegirStream(lCapturadas)
    if dStream:
      # El referer correcto es el origen de la página del reproductor (lo que envía un navegador).
      dStream["referer"] = fOrigenDeUrl(pUrlEmbed)
    return dStream
  except Exception as vError:
    print("    Error extrayendo stream:", type(vError).__name__, vError, file=sys.stderr)
    return None
  finally:
    try:
      if vContexto is not None:
        vContexto.close()
    except Exception:
      pass

def fElegirStream(pCapturadas):
  # De todas las URLs interceptadas, elige el mejor manifiesto (maestro > variante).
  if not pCapturadas:
    return None
  # Sin duplicados, conservando el orden de aparición.
  lUnicas = []
  for vU in pCapturadas:
    if vU not in lUnicas:
      lUnicas.append(vU)
  for vU in lUnicas:
    if fEsManifiestoMaestro(vU):
      vTipo, vDrm = fClasificarStream(vU)
      return {"url": vU, "tipo": vTipo, "drm": vDrm}
  vU = lUnicas[0]
  vTipo, vDrm = fClasificarStream(vU)
  return {"url": vU, "tipo": vTipo, "drm": vDrm}

def fSanearNombre(pTexto):
  # Convierte texto en un nombre de archivo legible y válido (conserva tildes).
  vTexto = pTexto.strip()
  vTexto = vTexto.replace("|", "-").replace("/", "-").replace("\\", "-")
  vTexto = re.sub(r'[:*?"<>]', "", vTexto)
  vTexto = re.sub(r"\s+", " ", vTexto).strip()
  vTexto = vTexto.replace(" ", "-")
  vTexto = re.sub(r"-{2,}", "-", vTexto)
  vTexto = vTexto.strip("-.")
  return vTexto or "sin-nombre"

def fOrigenDeUrl(pUrl):
  # Devuelve el esquema://host de una URL para usarlo como referer del stream.
  try:
    vCoincidencia = re.match(r"^(https?://[^/]+)", pUrl)
    if vCoincidencia:
      return vCoincidencia.group(1) + "/"
  except Exception:
    pass
  return cReferer

def fEscribirLanzador(pRuta, pTitulo, pUrlEmbed):
  # Escribe un lanzador Bash ejecutable que regenera el enlace y abre VLC.
  try:
    lLineas = []
    lLineas.append("#!/bin/bash")
    lLineas.append("")
    lLineas.append("set -euo pipefail")
    lLineas.append("")
    lLineas.append("cRutaResolver=" + shlex.quote(cRutaResolver))
    lLineas.append("cUrlEmbed=" + shlex.quote(pUrlEmbed))
    lLineas.append("")
    lLineas.append("fCleanup() {")
    lLineas.append("  :")
    lLineas.append("}")
    lLineas.append("")
    lLineas.append("trap fCleanup EXIT")
    lLineas.append("")
    lLineas.append("fMain() {")
    lLineas.append('  "${cRutaResolver}" "${cUrlEmbed}"')
    lLineas.append("}")
    lLineas.append("")
    lLineas.append("if ! fMain; then")
    lLineas.append("  echo " + shlex.quote("No se pudo iniciar la reproducción de " + pTitulo + ".") + " >&2")
    lLineas.append("  exit 1")
    lLineas.append("fi")
    vContenido = "\n".join(lLineas) + "\n"
    with open(pRuta, "w", encoding="utf-8") as vArchivo:
      vArchivo.write(vContenido)
    os.chmod(pRuta, 0o755)
    return True
  except Exception as vError:
    print("    Error al escribir", pRuta, ":", vError, file=sys.stderr)
    return False

def fEscribirLanzadorDrm(pRuta, pTitulo, pUrlPagina):
  # Escribe un lanzador Bash que abre el reproductor web para gestionar el DRM.
  try:
    lLineas = []
    lLineas.append("#!/bin/bash")
    lLineas.append("")
    lLineas.append("set -euo pipefail")
    lLineas.append("")
    lLineas.append("cRutaResolverDrm=" + shlex.quote(cRutaResolverDrm))
    lLineas.append("cUrlPagina=" + shlex.quote(pUrlPagina))
    lLineas.append("")
    lLineas.append("fCleanup() {")
    lLineas.append("  :")
    lLineas.append("}")
    lLineas.append("")
    lLineas.append("trap fCleanup EXIT")
    lLineas.append("")
    lLineas.append("fMain() {")
    lLineas.append('  "${cRutaResolverDrm}" "${cUrlPagina}"')
    lLineas.append("}")
    lLineas.append("")
    lLineas.append("if ! fMain; then")
    lLineas.append("  echo " + shlex.quote("No se pudo abrir el reproductor web de " + pTitulo + ".") + " >&2")
    lLineas.append("  exit 1")
    lLineas.append("fi")
    vContenido = "\n".join(lLineas) + "\n"
    with open(pRuta, "w", encoding="utf-8") as vArchivo:
      vArchivo.write(vContenido)
    os.chmod(pRuta, 0o755)
    return True
  except Exception as vError:
    print("    Error al escribir", pRuta, ":", vError, file=sys.stderr)
    return False

def fEscribirM3u(pRuta, pTitulo, pStream):
  # Escribe un archivo .m3u estático que VLC abre y reproduce (con referer y user-agent).
  try:
    vOrigen = pStream.get("referer") or fOrigenDeUrl(pStream["url"])
    lLineas = []
    lLineas.append("#EXTM3U")
    lLineas.append("#EXTINF:-1," + pTitulo)
    lLineas.append("#EXTVLCOPT:http-user-agent=" + cUserAgent)
    lLineas.append("#EXTVLCOPT:http-referrer=" + vOrigen)
    lLineas.append(pStream["url"])
    vContenido = "\n".join(lLineas) + "\n"
    with open(pRuta, "w", encoding="utf-8") as vArchivo:
      vArchivo.write(vContenido)
    return True
  except Exception as vError:
    print("    Error al escribir", pRuta, ":", vError, file=sys.stderr)
    return False

def fFiltraTexto(pTexto, pFiltros):
  # True si pTexto contiene (sin distinguir mayúsculas) alguno de los filtros.
  if not pFiltros:
    return True
  vMinus = pTexto.lower()
  for vFiltro in pFiltros:
    if vFiltro.lower() in vMinus:
      return True
  return False

def fListar(pEventos):
  # Imprime la agenda numerada (eventos y proveedores) sin capturar nada.
  vNumEvento = 0
  for dEvento in pEventos:
    vNumEvento += 1
    print("")
    print("[{}] {}  ({})  -  {}".format(vNumEvento, dEvento["titulo"], dEvento["categoria"], dEvento["hora"]))
    vNumProv = 0
    for dProv in dEvento["proveedores"]:
      vNumProv += 1
      vCalidad = " [" + dProv["calidad"] + "]" if dProv["calidad"] else ""
      print("     {}.{}  {}{}".format(vNumEvento, vNumProv, dProv["nombre"], vCalidad))
      print("           embed: " + dProv["urlEmbed"])

def fNombreUnico(pNombreBase, pExtension, pUsados):
  # Devuelve un nombre de archivo único añadiendo un índice si ya existe.
  vNombreArchivo = pNombreBase + pExtension
  vIndice = 2
  while vNombreArchivo.lower() in pUsados:
    vNombreArchivo = "{}-{}{}".format(pNombreBase, vIndice, pExtension)
    vIndice += 1
  pUsados.add(vNombreArchivo.lower())
  return vNombreArchivo

def fMain():
  vAnalizador = argparse.ArgumentParser(
    description="Captura los enlaces de emisión de futbol-libres.su y genera lanzadores para VLC o navegador web.",
  )
  vAnalizador.add_argument("--carpeta", default=os.getcwd(), help="Carpeta de salida (por defecto, la carpeta actual).")
  vAnalizador.add_argument("--evento", action="append", default=[], help="Filtra eventos que contengan este texto (repetible).")
  vAnalizador.add_argument("--proveedor", action="append", default=[], help="Filtra proveedores que contengan este texto (repetible).")
  vAnalizador.add_argument("--formato", choices=["lanzador", "m3u"], default="lanzador", help="lanzador: .sh ejecutable que regenera el enlace (por defecto). m3u: enlace estático (caduca y depende de la IP).")
  vAnalizador.add_argument("--profundo", action="store_true", help="Abre navegador (Playwright) para los reproductores que ocultan el enlace tras JavaScript. Más lento.")
  vAnalizador.add_argument("--incluir-drm", action="store_true", help="En modo profundo, también genera lanzadores web .sh para streams con DRM.")
  vAnalizador.add_argument("--solo-listar", action="store_true", help="Solo muestra la agenda; no resuelve ni escribe archivos.")
  vAnalizador.add_argument("--timeout", type=int, default=cEsperaMaxMs // 1000, help="Segundos máximos de espera por proveedor en modo profundo.")
  vAnalizador.add_argument("--url-agenda", default=cUrlAgenda, help="URL de la agenda (por si cambia el dominio).")
  vArgumentos = vAnalizador.parse_args()

  vHtml = fDescargarAgenda(vArgumentos.url_agenda)
  if not vHtml:
    return False
  ldEventos = fParsearAgenda(vHtml)
  if not ldEventos:
    print("No se han encontrado eventos en la agenda.", file=sys.stderr)
    return False

  # Aplica los filtros de evento/proveedor.
  ldFiltrados = []
  for dEvento in ldEventos:
    if not fFiltraTexto(dEvento["titulo"], vArgumentos.evento):
      continue
    lProvs = [p for p in dEvento["proveedores"] if fFiltraTexto(p["nombre"], vArgumentos.proveedor)]
    if lProvs:
      dCopia = dict(dEvento)
      dCopia["proveedores"] = lProvs
      ldFiltrados.append(dCopia)

  if not ldFiltrados:
    print("Ningún evento/proveedor coincide con los filtros indicados.", file=sys.stderr)
    return False

  vTotalProv = sum(len(d["proveedores"]) for d in ldFiltrados)
  print("Agenda descargada: {} evento(s), {} proveedor(es) tras filtros.".format(len(ldFiltrados), vTotalProv))

  if vArgumentos.solo_listar:
    fListar(ldFiltrados)
    return True

  try:
    os.makedirs(vArgumentos.carpeta, exist_ok=True)
  except Exception as vError:
    print("No se puede crear la carpeta de salida:", vError, file=sys.stderr)
    return False

  # Abre el navegador solo si se pide modo profundo.
  vPw = None
  vNavegador = None
  if vArgumentos.profundo:
    try:
      from playwright.sync_api import sync_playwright
    except Exception:
      print("El modo --profundo necesita Playwright. Instálalo con:", file=sys.stderr)
      print("  python3 -m pip install playwright --break-system-packages", file=sys.stderr)
      print("  python3 -m playwright install chromium", file=sys.stderr)
      return False
    try:
      vPw = sync_playwright().start()
      vNavegador = vPw.chromium.launch(headless=True, args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])
    except Exception as vError:
      print("No se pudo iniciar el navegador:", type(vError).__name__, vError, file=sys.stderr)
      if vPw is not None:
        try:
          vPw.stop()
        except Exception:
          pass
      return False

  vTimeoutMs = max(4000, vArgumentos.timeout * 1000)
  vGenerados = 0
  vDrmOmitidos = 0
  vRequierenProfundo = 0
  vSinStream = 0
  lNombresUsados = set()

  try:
    for dEvento in ldFiltrados:
      print("")
      print("== {} ({}) ==".format(dEvento["titulo"], dEvento["hora"]))
      for dProv in dEvento["proveedores"]:
        vEtiqueta = dProv["nombre"] + (" [" + dProv["calidad"] + "]" if dProv["calidad"] else "")
        print("  - {} ...".format(vEtiqueta))
        vNombreBase = fSanearNombre(dEvento["titulo"]) + "__" + fSanearNombre(vEtiqueta)
        vTituloLegible = dEvento["titulo"] + " - " + vEtiqueta

        # 1) Intento rápido por curl (sin navegador). Sirve para lanzador y para m3u.
        dCurl = fResolverPorCurl(dProv["urlEmbed"])
        if dCurl:
          vNombreClasificado = "SinDRM-" + vNombreBase
          if vArgumentos.formato == "lanzador":
            vNombreArchivo = fNombreUnico(vNombreClasificado, ".sh", lNombresUsados)
            vRuta = os.path.join(vArgumentos.carpeta, vNombreArchivo)
            if fEscribirLanzador(vRuta, vTituloLegible, dProv["urlEmbed"]):
              vGenerados += 1
              print("      OK -> {}  (script ejecutable que regenera el enlace)".format(vNombreArchivo))
          else:
            vNombreArchivo = fNombreUnico(vNombreClasificado, ".m3u", lNombresUsados)
            vRuta = os.path.join(vArgumentos.carpeta, vNombreArchivo)
            if fEscribirM3u(vRuta, vTituloLegible, dCurl):
              vGenerados += 1
              print("      OK -> {}  (enlace estático, caduca ~15h)".format(vNombreArchivo))
          continue

        # 2) El enlace está oculto tras JS. Solo se resuelve con navegador (--profundo).
        if not vArgumentos.profundo:
          print("      Enlace oculto tras JavaScript (probable DRM); omitido. Usa --profundo para intentarlo.")
          vRequierenProfundo += 1
          continue

        dNav = fExtraerStream(vNavegador, dProv["urlEmbed"], vTimeoutMs)
        if not dNav:
          print("      Sin stream capturado.")
          vSinStream += 1
          continue
        if dNav["drm"] and not vArgumentos.incluir_drm:
          print("      Stream con DRM ({}); omitido. Usa --incluir-drm para generar un lanzador web.".format(dNav["tipo"]))
          vDrmOmitidos += 1
          continue
        if dNav["drm"]:
          vNombreClasificado = "DRM-" + vNombreBase
          vNombreArchivo = fNombreUnico(vNombreClasificado, ".sh", lNombresUsados)
          vRuta = os.path.join(vArgumentos.carpeta, vNombreArchivo)
          if fEscribirLanzadorDrm(vRuta, vTituloLegible, dProv["urlPagina"]):
            vGenerados += 1
            print("      OK -> {}  (abre el reproductor web e intenta iniciar la emisión)".format(vNombreArchivo))
          continue
        # Los streams sin DRM del modo profundo no se pueden regenerar por curl: se guardan como .m3u estático.
        vNombreClasificado = "SinDRM-" + vNombreBase
        vNombreArchivo = fNombreUnico(vNombreClasificado, ".m3u", lNombresUsados)
        vRuta = os.path.join(vArgumentos.carpeta, vNombreArchivo)
        if fEscribirM3u(vRuta, vTituloLegible, dNav):
          vGenerados += 1
          print("      OK -> {}  (enlace estático, caduca ~15h)".format(vNombreArchivo))
  finally:
    if vNavegador is not None:
      try:
        vNavegador.close()
      except Exception:
        pass
    if vPw is not None:
      try:
        vPw.stop()
      except Exception:
        pass

  print("")
  print("Resumen: {} archivo(s) generado(s) en {}.".format(vGenerados, os.path.abspath(vArgumentos.carpeta)))
  if vRequierenProfundo:
    print("         {} proveedor(es) con enlace oculto tras JS (omitidos; prueba --profundo).".format(vRequierenProfundo))
  if vDrmOmitidos:
    print("         {} emisión(es) con DRM omitida(s) (usa --incluir-drm para generar lanzadores web).".format(vDrmOmitidos))
  if vSinStream:
    print("         {} proveedor(es) sin stream capturado.".format(vSinStream))
  return vGenerados > 0 or vArgumentos.solo_listar

if __name__ == "__main__":
  try:
    if not fMain():
      sys.exit(1)
  except KeyboardInterrupt:
    print("\nInterrumpido por el usuario.", file=sys.stderr)
    sys.exit(130)

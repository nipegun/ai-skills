#!/usr/bin/env -S PYTHONDONTWRITEBYTECODE=1 python3

import argparse
import importlib.util
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
from urllib.parse import urlparse


cDefaultOutputDir = "flickr-album-downloads"
cFlickrAlbumRegex = re.compile(
  r"^https?://([^/]+\.)?flickr\.com/photos/(?P<vUsuario>[^/]+)/albums/(?P<vAlbumId>[0-9]+)/?",
  re.IGNORECASE,
)
cInstallCommand = "python3 -m pip install gallery-dl --break-system-packages"


def fCrearParser():
  vParser = argparse.ArgumentParser(
    description="Descarga todas las fotos de un álbum de Flickr usando gallery-dl."
  )
  vParser.add_argument(
    "pUrl",
    nargs="?",
    metavar="URL",
    help="URL del álbum de Flickr. Si se omite, se pedirá por /dev/tty.",
  )
  vParser.add_argument(
    "-o",
    "--output-dir",
    dest="pOutputDir",
    metavar="CARPETA",
    help=f"Carpeta de destino. Si se omite, se usará {cDefaultOutputDir}/USUARIO/ALBUM_ID.",
  )
  vParser.add_argument(
    "--cookies",
    dest="pCookies",
    metavar="COOKIES",
    help="Ruta a un archivo cookies.txt para acceder a álbumes que requieren sesión.",
  )
  vParser.add_argument(
    "--browser-cookies",
    dest="pBrowserCookies",
    metavar="NAVEGADOR",
    help="Navegador del que gallery-dl debe leer cookies, por ejemplo: firefox o chromium.",
  )
  vParser.add_argument(
    "--tamano-maximo",
    dest="pTamanoMaximo",
    metavar="TAMANO",
    default="Original",
    help="Tamaño máximo solicitado a Flickr. Valor por defecto: Original.",
  )
  vParser.add_argument(
    "--limite-tasa",
    dest="pLimiteTasa",
    metavar="VELOCIDAD",
    help="Límite de velocidad para gallery-dl, por ejemplo: 500k o 2.5M.",
  )
  vParser.add_argument(
    "--reintentos",
    dest="pReintentos",
    metavar="NUMERO",
    default="4",
    help="Número de reintentos de gallery-dl. Valor por defecto: 4.",
  )
  vParser.add_argument(
    "--simular",
    dest="pSimular",
    action="store_true",
    help="Validar la extracción sin descargar archivos.",
  )
  vParser.add_argument(
    "--rango",
    dest="pRango",
    metavar="RANGO",
    help="Rango de fotos para pruebas o descargas parciales, por ejemplo: 1 o 5-10.",
  )
  return vParser


def fPedirUrl():
  try:
    with open("/dev/tty", "r", encoding="utf-8") as vTtyEntrada:
      with open("/dev/tty", "w", encoding="utf-8") as vTtySalida:
        vTtySalida.write("URL del álbum de Flickr: ")
        vTtySalida.flush()
        return vTtyEntrada.readline().strip()
  except OSError as vError:
    raise RuntimeError("No se recibió URL y no hay /dev/tty disponible para pedirla.") from vError


def fValidarUrl(pUrl):
  vUrl = pUrl.strip()
  vPartes = urlparse(vUrl)
  if vPartes.scheme not in ("http", "https"):
    raise ValueError("La URL debe empezar por http:// o https://.")
  if not vPartes.netloc.lower().endswith("flickr.com"):
    raise ValueError("La URL debe pertenecer a flickr.com.")
  if not cFlickrAlbumRegex.match(vUrl):
    raise ValueError("La URL debe tener formato de álbum de Flickr con /photos/.../albums/ID/.")
  return vUrl


def fExtraerDatosAlbum(pUrl):
  vCoincidencia = cFlickrAlbumRegex.match(pUrl)
  if not vCoincidencia:
    raise ValueError("No se pudo extraer el usuario y el ID del álbum.")
  dAlbum = {
    "vUsuario": vCoincidencia.group("vUsuario"),
    "vAlbumId": vCoincidencia.group("vAlbumId"),
  }
  return dAlbum


def fResolverGalleryDl():
  vBinario = shutil.which("gallery-dl")
  if vBinario:
    return [vBinario]
  if importlib.util.find_spec("gallery_dl"):
    return [sys.executable, "-m", "gallery_dl"]
  raise RuntimeError(f"No se encontró gallery-dl. Instálalo con: {cInstallCommand}")


def fResolverOutputDir(pOutputDir, pAlbum):
  if pOutputDir:
    return Path(pOutputDir).expanduser().resolve()
  return Path(cDefaultOutputDir, pAlbum["vUsuario"], pAlbum["vAlbumId"]).expanduser().resolve()


def fCrearComando(pArgumentos, pUrl, pOutputDir, pAlbum):
  vOutputDir = fResolverOutputDir(pOutputDir, pAlbum)
  if not pArgumentos.pSimular:
    vOutputDir.mkdir(parents=True, exist_ok=True)

  aComando = fResolverGalleryDl()
  aComando.extend([
    "--no-input",
    "--retries",
    str(pArgumentos.pReintentos),
    "--sleep-request",
    "1.0-2.0",
    "--sleep",
    "0.5-1.5",
    "-D",
    str(vOutputDir),
    "-o",
    f"extractor.flickr.size-max={pArgumentos.pTamanoMaximo}",
  ])

  if pArgumentos.pCookies:
    aComando.extend(["--cookies", pArgumentos.pCookies])
  if pArgumentos.pBrowserCookies:
    aComando.extend(["--cookies-from-browser", pArgumentos.pBrowserCookies])
  if pArgumentos.pLimiteTasa:
    aComando.extend(["--limit-rate", pArgumentos.pLimiteTasa])
  if pArgumentos.pSimular:
    aComando.append("--simulate")
  if pArgumentos.pRango:
    aComando.extend(["--range", pArgumentos.pRango])

  aComando.append(pUrl)
  return aComando


def fEjecutar(pComando):
  print("Ejecutando:", flush=True)
  print(shlex.join(pComando), flush=True)
  vProceso = subprocess.run(pComando, check=False)
  return vProceso.returncode


def fMain():
  vParser = fCrearParser()
  vArgumentos = vParser.parse_args()
  vUrl = vArgumentos.pUrl if vArgumentos.pUrl else fPedirUrl()
  vUrl = fValidarUrl(vUrl)
  dAlbum = fExtraerDatosAlbum(vUrl)
  aComando = fCrearComando(vArgumentos, vUrl, vArgumentos.pOutputDir, dAlbum)
  return fEjecutar(aComando)


if __name__ == "__main__":
  vCodigoSalida = 1
  try:
    vCodigoSalida = fMain()
  except KeyboardInterrupt:
    print("Cancelado por el usuario.", file=sys.stderr)
    vCodigoSalida = 130
  except Exception as vError:
    print(f"Error: {vError}", file=sys.stderr)
    vCodigoSalida = 1
  finally:
    pass
  sys.exit(vCodigoSalida)

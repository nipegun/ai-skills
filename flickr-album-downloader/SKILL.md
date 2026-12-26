---
name: flickr-album-downloader
description: Download only photo files from a specific Flickr or Flicker album/photoset URL using a bundled gallery-dl wrapper. Use when Codex needs to ask for or infer a Flickr album URL, extract the Flickr user and album ID from URLs like /photos/euskalhack/albums/72177720334368372/, install or check gallery-dl, download every album photo at the maximum available resolution from each photo page/API size list, avoid JSON/log/archive sidecar files, or troubleshoot Flickr album downloads.
---

# Flickr Album Downloader

## Flujo Principal

1. Localizar la URL del álbum en la petición del usuario o en el contexto reciente. Aceptar URLs como `https://www.flickr.com/photos/usuario/albums/72177720334368372/`.
2. Si no hay una URL clara, pedirla al usuario con esta pregunta: `Pásame la URL del álbum de Flickr que quieres descargar.`
3. Confirmar que la URL pertenece a `flickr.com` y contiene `/photos/<usuario>/albums/<album_id>/` antes de descargar. En `https://www.flickr.com/photos/euskalhack/albums/72177720334368372/`, el usuario es `euskalhack` y el `album_id` es `72177720334368372`.
4. Usar `scripts/download_flickr_album.py` para ejecutar la descarga. El script no descarga miniaturas del listado del álbum: para cada foto delega en `gallery-dl`, que consulta la información de tamaños de Flickr y elige la máxima resolución accesible con `extractor.flickr.size-max=Original`.
5. Si `gallery-dl` no está instalado, instalarlo con:

```bash
python3 -m pip install gallery-dl --break-system-packages
```

6. Guardar solo los archivos de fotos en una carpeta explícita cuando el usuario indique destino. Si no lo indica, dejar que el script use `flickr-album-downloads/<usuario>/<album_id>`.
7. Si el álbum es privado, requiere sesión o falla por permisos, leer `references/flickr_album_downloads.md`.

## Uso Rápido

Desde la carpeta de la skill:

```bash
python3 scripts/download_flickr_album.py "https://www.flickr.com/photos/euskalhack/albums/72177720334368372/" -o "./album-euskalhack"
```

Prueba rápida descargando solo la primera foto, sin cambiar el comportamiento por defecto de descargar todo el álbum:

```bash
python3 scripts/download_flickr_album.py "https://www.flickr.com/photos/euskalhack/albums/72177720334368372/" -o "/tmp/album-euskalhack-prueba" --rango 1
```

Con cookies exportadas de un navegador:

```bash
python3 scripts/download_flickr_album.py "https://www.flickr.com/photos/usuario/albums/72177720334368372/" -o "./album-privado" --cookies "/ruta/cookies.txt"
```

Con cookies leídas directamente del perfil local del navegador:

```bash
python3 scripts/download_flickr_album.py "https://www.flickr.com/photos/usuario/albums/72177720334368372/" --browser-cookies firefox
```

## Criterios De Ejecución

- No inventar URLs de álbum. Si falta la URL, pedirla.
- No pedir credenciales de Flickr directamente. Para contenido no público, preferir `--cookies`, `--browser-cookies` u OAuth de `gallery-dl`.
- Mantener `--tamano-maximo Original` salvo que el usuario pida limitar tamaño. Esta opción significa máxima resolución disponible, no miniatura ni vista del listado del álbum.
- No generar archivos auxiliares. No usar `--write-metadata`, `--write-info-json`, `--write-log`, `--download-archive` ni opciones que produzcan `info.json`, `gallery-dl.log` o `.gallery-dl-archive.txt`.
- Usar `--rango` solo para pruebas o descargas parciales pedidas por el usuario. Sin `--rango`, descargar todas las fotos.

## Comprobaciones

Después de descargar, revisar el código de salida del script. Si falla:

- Confirmar que `gallery-dl` está instalado y actualizado.
- Ejecutar con `--simular` para validar que el extractor reconoce el álbum sin descargar archivos.
- Ejecutar `--rango 1` para verificar una descarga real de máxima resolución sin bajar las 127 fotos del álbum de ejemplo.
- Después de una descarga real de prueba, comprobar que el destino solo contiene archivos de foto.
- Probar `--cookies` o `--browser-cookies` si el álbum no es público.
- Consultar `references/flickr_album_downloads.md` para opciones de autenticación y diagnóstico.

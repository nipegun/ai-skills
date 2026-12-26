# Descargas De Álbumes De Flickr

## Dependencia

Esta skill delega la extracción en `gallery-dl`, que mantiene soporte para Flickr y evita depender de parsers frágiles del HTML de Flickr.

Instalación recomendada:

```bash
python3 -m pip install gallery-dl --break-system-packages
```

Comprobación:

```bash
python3 -m gallery_dl --version
```

## Autenticación

Para álbumes públicos no suele hacer falta autenticación.

Para álbumes privados, con contenido restringido o visibles solo desde una sesión concreta, usar una de estas opciones:

```bash
python3 scripts/download_flickr_album.py "URL" --cookies "/ruta/cookies.txt"
```

```bash
python3 scripts/download_flickr_album.py "URL" --browser-cookies firefox
```

También se puede configurar OAuth de Flickr con `gallery-dl oauth:flickr` si el entorno permite abrir el flujo de autorización.

## Tamaños

El script pasa `extractor.flickr.size-max=Original` por defecto. Esto fuerza a `gallery-dl` a resolver los tamaños disponibles de cada foto y elegir la máxima resolución accesible, no la miniatura visible en el listado del álbum.

En el álbum de prueba `https://www.flickr.com/photos/euskalhack/albums/72177720334368372/`, la primera foto se resuelve como una variante `6k` cuando se pide `Original`, lo que confirma que no se está usando la miniatura del álbum.

Para limitar manualmente el tamaño:

```bash
python3 scripts/download_flickr_album.py "URL" --tamano-maximo Large
```

También se aceptan especificadores de Flickr como `Original`, `Large`, `Medium`, `o`, `k`, `h` o `l`, según lo que Flickr exponga para cada foto.

## Usuario Y Álbum

El script extrae el usuario y el ID del álbum desde la URL.

Ejemplo:

```text
https://www.flickr.com/photos/euskalhack/albums/72177720334368372/
```

Valores extraídos:

```text
usuario: euskalhack
album_id: 72177720334368372
```

Si no se indica `-o`, el destino por defecto será:

```text
flickr-album-downloads/euskalhack/72177720334368372
```

## Archivos De Salida

El script debe guardar únicamente archivos de fotos. No debe crear JSON laterales, `info.json`, `gallery-dl.log` ni `.gallery-dl-archive.txt`.

## Diagnóstico

Usar `--simular` para comprobar el extractor sin descargar:

```bash
python3 scripts/download_flickr_album.py "URL" --simular
```

Usar `--rango 1` para probar una descarga real de una sola foto:

```bash
python3 scripts/download_flickr_album.py "URL" --rango 1
```

Si aparecen errores de permisos, probar cookies del navegador o OAuth.

# Notas operativas para Instagram

## Enfoque

Usar `gallery-dl` como extractor principal. Evitar automatizar el navegador, capturar contraseñas o crear scraping manual contra endpoints internos de Instagram si `gallery-dl` puede resolver la tarea.

## Cookies y sesión

`--cookies-from-browser` lee cookies locales del navegador. Si el navegador está cerrado o el perfil está cifrado por el llavero del sistema, puede hacer falta desbloquear la sesión gráfica o especificar el perfil correcto.

Patrones útiles:

```bash
python3 scripts/download_instagram_content.py "https://www.instagram.com/usuario/" --browser firefox
python3 scripts/download_instagram_content.py "https://www.instagram.com/usuario/" --browser chrome --profile Default
python3 scripts/download_instagram_content.py "https://www.instagram.com/usuario/" --cookies-file ./cookies.txt
```

## Diagnóstico rápido

- Si aparece un error de autenticación, confirmar que la cuenta está iniciada en ese navegador y que puede ver el perfil manualmente.
- Si el perfil es privado, solo se descargará si la sesión tiene permiso para verlo.
- Si Instagram fuerza verificación, resolverla en el navegador y repetir.
- Si hay límites temporales o errores 429, aumentar `--sleep-request` y esperar antes de reintentar.
- Si se descargan pocos archivos, ejecutar con `--verbose --dry-run` para ver el extractor elegido.

## Postproceso

El wrapper borra al final los JSON individuales de metadatos y convierte todos los archivos `webp` encontrados dentro de la carpeta de salida a `png`. Conserva siempre `instagram-content-downloader.json`, que contiene el inventario de medios y las claves usadas para evitar descargas duplicadas. Solo conservar los demás JSON con `--keep-json` cuando el usuario lo pida explícitamente. Solo conservar WEBP con `--keep-webp` cuando el usuario lo pida explícitamente.

Para aplicar el postproceso sobre una descarga ya existente sin volver a descargar:

```bash
python3 scripts/download_instagram_content.py --postprocess-only --output ./instagram-content
```

## Descargas incrementales

`instagram-content-downloader.json` se escribe dentro de cada carpeta con fotos o vídeos. El manifiesto contiene datos básicos de cada archivo y una copia de las entradas de `.gallery-dl-archive.sqlite3`.

Antes de cada descarga, restaurar en SQLite las entradas de todos los manifiestos encontrados. `gallery-dl` usa ese archivo para omitir los medios ya registrados, pero sigue consultando la cuenta para detectar y descargar publicaciones nuevas.

## Nombres cronológicos

El wrapper usa `scripts/instagram_filename.py` como formateador de nombres de `gallery-dl`. Las imágenes y los vídeos con fecha disponible usan la hora local del sistema:

```text
a2026m12d02h15m56s57.png
a2026m12d02h15m56s57-a.png
a2026m12d02h15m56s57-b.mp4
a2026m12d02h15m56s57.mp4
```

Usar `post_date` para publicaciones y reels, de forma que todos los elementos del mismo carrusel compartan la fecha base. Usar `date` para historias y destacados. Los sufijos alfabéticos corresponden al orden del elemento dentro del carrusel.

Cuando dos elementos distintos coinciden en el mismo segundo de subida (dos publicaciones individuales o el mismo índice de dos carruseles), el nombre base colisionaría. Para evitar que un archivo sobrescriba a otro, el formateador `scripts/instagram_filename.py` mantiene un registro de los nombres ya asignados y añade un sufijo `~2`, `~3`, etc., al segundo y sucesivos. El registro se siembra al inicio con los archivos cronológicos ya presentes en la carpeta de salida, por lo que el desempate también evita colisiones con descargas de ejecuciones anteriores. El desempate se aplica sobre el nombre sin extensión, de modo que un WEBP y un PNG del mismo segundo tampoco chocan tras la conversión a PNG.

El wrapper comunica la carpeta de salida al formateador mediante la variable de entorno `INSTAGRAM_CONTENT_DOWNLOADER_OUTPUT`. gallery-dl importa el módulo formateador una sola vez por proceso, así que el registro de nombres persiste durante toda la ejecución.

Para migrar imágenes y vídeos antiguos nombrados mediante IDs, repetir la extracción con `--rename-existing`. El archivo de descargas impide volver a descargar los archivos ya registrados.

## Alcance

La skill debe limitarse a contenido accesible por la sesión del usuario. No debe intentar saltar controles de acceso, recopilar credenciales ni evadir bloqueos de seguridad de Instagram.

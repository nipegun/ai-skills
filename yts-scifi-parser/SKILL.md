---
name: yts-scifi-parser
description: Consultar el catálogo y la API de YTS para listar, buscar y ordenar películas de ciencia ficción u otros géneros; filtrar por año, calidad, valoración, idioma o fecha de alta; obtener detalles, enlaces directos a torrents y magnets —incluidas versiones Blu-ray—; construir URL de browse-movies; consultar sugerencias o guías parentales; y comparar resultados recientes o completos con películas almacenadas en una o varias carpetas locales, separando coincidencias dudosas y priorizando releases. Usar también cuando cambien el dominio web o la base de la API de YTS, o cuando haya que determinar qué títulos de YTS faltan en una colección local.
---

# YTS Sci-Fi Parser

## Preparar la consulta

Usar `scripts/yts_scifi_parser.py` como fuente estructurada. Ejecutar sus comandos desde la raíz de esta skill y mantener las opciones globales antes del subcomando.

Usar por defecto:

- Sitio: `https://yts.gg`.
- API v2: `https://movies-api.accel.li/api/v2`.
- Género: `sci-fi`.
- Salida: JSON.

Sobrescribir el dominio con `--site-base` o `YTS_SITE_BASE`. Sobrescribir la API con `--api-base` o `YTS_API_BASE`. Si la API cambia o falla, descubrir la publicada por el sitio:

```bash
python3 scripts/yts_scifi_parser.py --site-base https://yts.gg discover
```

Leer [references/api.md](references/api.md) cuando se necesiten los parámetros exactos, el esquema de torrents, las diferencias entre la web y la API o el procedimiento para un cambio de dominio.

## Respetar el ritmo de consulta

Mantener el `--request-delay` predeterminado de `0.2` segundos. Está medido: YTS no limita por tasa en ningún ritmo alcanzable, y el parser es secuencial, así que su techo real son 3–4 peticiones por segundo aunque se ponga a `0`. No hace falta bajarlo y no conviene subirlo.

El riesgo real de una consulta larga no es el bloqueo sino un corte de conexión suelto, que antes tumbaba la ejecución entera. El parser reintenta hasta 4 veces con retroceso exponencial y respeta `Retry-After`; ajustar con `--max-retries` y `--retry-backoff` sólo si hay un motivo concreto.

Toda salida que consulte la API incluye un bloque `network`. Si `rate_limited_responses` no es `0`, YTS ha empezado a limitar: decirlo al usuario y volver a medir con `scripts/yts_rate_probe.py`. Leer [references/rate-limits.md](references/rate-limits.md) para las cifras medidas, el método y cómo repetir la medición.

## Elegir la operación

### Listar o buscar

Listar la primera página de ciencia ficción por fecha de alta descendente:

```bash
python3 scripts/yts_scifi_parser.py list
```

Listar todas las películas de ciencia ficción del año 2025, conservando el orden de alta más reciente:

```bash
python3 scripts/yts_scifi_parser.py list --year 2025 --sort latest --pages 0
```

Usar `--genre all` para reproducir una consulta sin filtro de género. Interpretar `--year` como año de estreno y `--since YYYY-MM-DD` como fecha mínima de alta en YTS; no confundirlos. Usar `--pages 0` solo cuando se necesite enumerar todos los resultados. El valor predeterminado consulta una página de hasta 50 películas.

Generar la URL web equivalente cuando el usuario la pida:

```bash
python3 scripts/yts_scifi_parser.py browse-url --genre sci-fi --sort alphabetical --page 2
```

### Obtener una película y sus torrents

Resolver una película por título, título y año, ID de YTS, ID de IMDb o URL de YTS:

```bash
python3 scripts/yts_scifi_parser.py details "Alien" --year 1979 --with-images --with-cast
```

Obtener únicamente versiones Blu-ray:

```bash
python3 scripts/yts_scifi_parser.py torrents "Alien" --year 1979 --type bluray
```

Añadir `--quality 1080p` o `--codec x265` cuando corresponda. Entregar tanto `url` como `magnet` salvo que el usuario pida un tipo concreto de enlace. Si un título es ambiguo, usar el año, el ID de YTS o el ID de IMDb; no elegir una versión arbitrariamente. Informar con claridad cuando `torrent_count` sea cero.

### Comparar con una colección local

Comparar las últimas 50 películas de ciencia ficción con vídeos de una o más carpetas:

```bash
python3 scripts/yts_scifi_parser.py compare /ruta/uno /ruta/dos
```

Acotar qué significa «nueva» con páginas recientes o con fecha:

```bash
python3 scripts/yts_scifi_parser.py compare /ruta/a/peliculas --pages 2 --since 2026-07-01
```

Seleccionar un torrent recomendado por cada ausencia y separar títulos parecidos para revisión manual:

```bash
python3 scripts/yts_scifi_parser.py compare /ruta/uno /ruta/dos \
  --pages 0 \
  --recommend-torrents \
  --show-owned
```

La prioridad predeterminada es `720p:bluray,1080p:bluray,2160p:bluray,720p:web,1080p:web,2160p:web`. Sobrescribirla con `--torrent-priority`. Entre releases del mismo nivel, preferir más seeds y después la más reciente.

Usar `--show-owned` si también se necesitan las coincidencias en el JSON. La comparación reconoce años al principio o al final, títulos alternativos entre paréntesis, numerales romanos y escritos con palabras, puntuación, tildes y etiquetas habituales de releases. Un número de cuatro cifras al principio del nombre se interpreta a la vez como año y como parte del título, de modo que `2001 A Space Odyssey.mkv` casa con la película de 1968. Declara propiedad con título normalizado exacto, forma compacta equivalente, contención del título en el mismo año cuando lo que sobra son palabras vacías y la numeración es compatible, o similitud casi exacta. Aparta como `review` los alias ambiguos del mismo año, incluidos los que sólo se distinguen por una palabra con carga semántica —`Alien` frente a `Alien: Covenant`—; nunca recomendar un torrent para `review`. `--fuzzy-review-threshold` ajusta esa separación, su valor predeterminado es `0.72` y con `0` se desactiva la revisión y esos títulos pasan a faltantes.

Reutilizar un informe JSON para repetir únicamente el cruce local, sin consultar de nuevo todas las páginas:

```bash
python3 scripts/yts_scifi_parser.py recompare informe.json /ruta/uno /ruta/dos \
  --recommend-torrents
```

Indicar siempre el alcance consultado: filtros, fecha o páginas, cantidad de resultados remotos y cantidad de archivos locales inspeccionados.

### Consultar datos relacionados

Usar `suggestions` y `parental-guides` con los mismos localizadores aceptados por `details`:

```bash
python3 scripts/yts_scifi_parser.py suggestions tt0078748
python3 scripts/yts_scifi_parser.py parental-guides 12345
```

## Presentar los resultados

Usar `--format html` antes del subcomando para entregar un informe navegable con enlaces clicables. Todos los subcomandos generan tablas HTML reales: las listas y sugerencias enlazan cada ficha de YTS, `torrents` y `details` enlazan cada `.torrent` y su magnet, y `browse-url` y `discover` devuelven el enlace ya pulsable. En las comparaciones, el HTML ordena las descargas por año de estreno y fecha de alta en YTS de forma descendente, y mantiene los alias dudosos en una tabla separada sin torrents. Usar `--format markdown` para una tabla de texto y `--format csv` para revisar todo el catálogo en una hoja de cálculo: el CSV siempre incluye las filas `owned`, `review` y `missing` aunque no se pase `--show-owned`. Conservar JSON cuando haya que aplicar lógica posterior o no perder metadatos. Añadir `--output ruta` antes del subcomando para guardar el resultado sin volcarlo en la conversación.

Incluir el enlace de la página de cada película y la fecha de consulta cuando se responda sobre el catálogo actual. Distinguir el año de estreno de `date_uploaded`. No descargar torrents ni películas: consultar y presentar únicamente metadatos y enlaces solicitados.

Preferir la API estructurada. Las páginas `browse-movies` pueden activar un desafío de Cloudflare; no interpretar esa respuesta HTML como un catálogo vacío.

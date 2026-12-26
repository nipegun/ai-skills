# Referencia de YTS

## Índice

1. [Bases y cambio de dominio](#bases-y-cambio-de-dominio)
2. [Rutas web](#rutas-web)
3. [API v2](#api-v2)
4. [Torrents y magnets](#torrents-y-magnets)
5. [Diferencias y límites](#diferencias-y-límites)
6. [Comparación local](#comparación-local)

## Bases y cambio de dominio

Valores verificados el 3 de agosto de 2026:

- Sitio web: `https://yts.gg`.
- Documentación oficial: `https://yts.gg/api`.
- Base recomendada de la API v2: `https://movies-api.accel.li/api/v2/`.
- Base antigua aún observable: `https://yts.gg/api/v2/`.

La documentación indica que la base antigua puede retirarse. Mantener separadas la base del sitio y la base de la API. El script admite:

- `--site-base URL` o `YTS_SITE_BASE`.
- `--api-base URL` o `YTS_API_BASE`.
- `--api-base auto` para descubrir la base desde `/api` antes de una operación. El descubrimiento se hace una sola vez por ejecución aunque el comando consulte varios endpoints.
- `discover` para mostrar la base publicada sin ejecutar otra consulta.

Ante un cambio de dominio:

1. Establecer la nueva base del sitio.
2. Ejecutar `discover`.
3. Usar la base de API descubierta, aunque pertenezca a otro dominio.
4. No reescribir a ciegas las URL devueltas por la API; son los enlaces canónicos que YTS publica en ese momento.

## Rutas web

Forma observada:

```text
{site}/browse-movies/{query}/{quality}/{genre}/{minimum_rating}/{sort}/{year}/{language}
```

Valores usados cuando no hay filtro: `0` para búsqueda, valoración y año; `all` para calidad, género e idioma.

Órdenes web principales:

- `latest`: fecha de alta descendente.
- `year`: año descendente.
- `alphabetical`: título ascendente.

La página siguiente añade `?page=N`. Ejemplos:

```text
https://yts.gg/browse-movies/0/all/sci-fi/0/latest/0/all
https://yts.gg/browse-movies/0/all/sci-fi/0/latest/0/all?page=2
https://yts.gg/browse-movies/0/all/sci-fi/0/year/0/all
https://yts.gg/browse-movies/0/all/sci-fi/0/alphabetical/0/all
https://yts.gg/browse-movies/0/all/all/0/latest/2025/all
```

Usar `browse-url` para construir estas URL. No depender del raspado del HTML: Cloudflare puede devolver `403` y una página «Just a moment...» aunque el catálogo y la API sigan disponibles.

## API v2

La API es REST, no exige clave y pide mantener una tasa razonable y reutilizar las respuestas cuando sea posible. Todas las respuestas incluyen `status`, `status_message` y `data`.

No aplica ningún límite de tasa observable: medido hasta 132 peticiones por segundo sin una sola respuesta `429` ni cabeceras de cuota. El ritmo predeterminado de `--request-delay 0.2` es cortesía, no una restricción. Los detalles, el método y el procedimiento para repetir la medición están en [rate-limits.md](rate-limits.md).

### List Movies

```text
GET {api}/list_movies.json
```

Parámetros documentados:

| Parámetro | Valores | Predeterminado | Finalidad |
|---|---|---|---|
| `limit` | 1–50 | 20 | Resultados por página |
| `page` | Entero positivo | 1 | Página |
| `quality` | `480p`, `720p`, `1080p`, `1080p.x265`, `2160p`, `3D` | Todas | Calidad |
| `minimum_rating` | 0–9 | 0 | Valoración IMDb mínima |
| `query_term` | Texto | `0` | Título, código IMDb, actor o director |
| `genre` | Género IMDb | Todos | Género |
| `sort_by` | `title`, `year`, `rating`, `peers`, `seeds`, `download_count`, `like_count`, `date_added` | `date_added` | Campo de ordenación |
| `order_by` | `desc`, `asc` | `desc` | Sentido |
| `with_rt_ratings` | Booleano | `false` | Añadir Rotten Tomatoes |

`data` incluye `movie_count`, `limit`, `page_number` y `movies`.

La API no documenta un parámetro `year`. El script usa `query_term=YYYY`, comportamiento verificado con la API actual, y vuelve a filtrar por igualdad exacta de `movie.year`. Si además se busca un título, usa el título como `query_term` y aplica el año solo del lado del cliente.

Los alias del script para ordenar son:

| CLI | API |
|---|---|
| `latest` | `date_added` |
| `year` | `year` |
| `alphabetical` | `title` |
| `download-count` | `download_count` |
| `like-count` | `like_count` |

### Movie Details

```text
GET {api}/movie_details.json
```

Usar `movie_id=ID` para el ID numérico de YTS o `imdb_id=ttNNNNNNN` para IMDb. `with_images=true` añade capturas y `with_cast=true` añade reparto. La película aparece en `data.movie`.

### Movie Suggestions

```text
GET {api}/movie_suggestions.json?movie_id=ID
```

Devuelve hasta cuatro películas relacionadas en `data.movies`.

### Movie Parental Guides

```text
GET {api}/movie_parental_guides.json?movie_id=ID
```

Devuelve las guías parentales de la película indicada.

## Torrents y magnets

Cada película puede contener `torrents`. Campos observados:

| Campo | Significado |
|---|---|
| `url` | Descarga directa del archivo `.torrent` |
| `hash` | Info hash BitTorrent |
| `quality` | `720p`, `1080p`, `2160p`, etc. |
| `type` | Fuente, normalmente `bluray` o `web` |
| `is_repack` | Indicador de repack |
| `video_codec` | `x264`, `x265`, etc. |
| `bit_depth` | Profundidad de color |
| `audio_channels` | Canales de audio |
| `seeds`, `peers` | Disponibilidad observada |
| `size`, `size_bytes` | Tamaño legible y exacto |
| `date_uploaded`, `date_uploaded_unix` | Fecha de alta del torrent |

YTS no entrega el magnet completo. El script lo construye con `hash`, un nombre codificado y la lista de trackers recomendada en la documentación oficial. La disponibilidad cambia; informar seeds y fecha junto al enlace cuando resulte relevante.

## Diferencias y límites

- El segmento `year` de la ruta web filtra el año de estreno; no representa `date_uploaded`.
- `--year` filtra el estreno y `--since` filtra la fecha de alta.
- El filtro de idioma del script es local porque `language` no figura entre los parámetros documentados de `list_movies`.
- Un filtro local aplicado a una sola página puede devolver menos de 50 resultados aunque existan más en páginas posteriores.
- `--pages 0` recorre todas las páginas devueltas para la consulta. Usarlo con cuidado en catálogos amplios.
- Las carpetas de `compare` y el valor de `--torrent-priority` se validan antes de consultar la API, así que un error de escritura falla al instante y no tras descargar el catálogo entero.
- Entre un 2 % y un 3 % de las peticiones se estancan más de 5 s, y algunas llegan a 30 s, aunque acaban respondiendo `200`. Un `--pages 0` puede tardar bastante más de lo que sugiere el número de páginas; no confundir esa lentitud con un bloqueo.
- Cada salida que consulta la API lleva un bloque `network` con las peticiones HTTP reales, los reintentos y sus motivos. Sirve para justificar una respuesta lenta y para detectar que YTS ha empezado a limitar.
- El sitio puede bloquear HTML automatizado mientras la API continúa operativa.
- Los datos, recuentos, seeds, enlaces, dominio y catálogo son temporales: consultarlos de nuevo para respuestas actuales.

## Comparación local

El comando `compare` acepta una o más carpetas y recorre formatos de vídeo habituales, de forma recursiva salvo `--no-recursive`. Obtiene candidatos de título y año tanto del archivo como de su carpeta padre. `recompare` repite este trabajo desde un informe JSON guardado sin consultar la API.

Normaliza:

- Mayúsculas y minúsculas.
- Tildes y otros diacríticos.
- Puntuación y separadores.
- Etiquetas comunes como `1080p`, `2160p`, `BluRay`, `WEB-DL`, `x264` y `x265`.
- Años situados al principio o al final y años repetidos.
- Numerales romanos habituales y la palabra `Episode`.
- Variantes con `&`, `/` o `and`.
- Título completo y variante sin calificadores entre paréntesis.

Cada nombre produce varias lecturas de «título más años compatibles». Un número de cuatro cifras al principio del nombre es ambiguo —`2001 A Space Odyssey.mkv` puede ser la película de 1968 o un estreno de 2001— así que se conservan las dos interpretaciones: la que lo trata como año y la que lo trata como parte del título. Una lectura sin año casa con cualquier estreno, porque el nombre no aporta año con el que descartar la película.

La coincidencia local exige el mismo año cuando la lectura lo contiene. Normaliza puntuación, diacríticos, numerales romanos, números escritos con palabras y términos como `Episode` o `Part`. Declara `owned` ante igualdad normalizada, igualdad compacta, contención con numeración compatible cuando lo que sobra son palabras vacías, o similitud casi exacta. Quedan como `review`, y nunca reciben un torrent recomendado:

- Los nombres locales con un número de saga adicional (`same-year-sequence-alias`).
- La contención en la que sobra una palabra con carga semántica, como `Alien` frente a `Alien: Covenant` (`same-year-extra-words`).
- Los parecidos por encima del umbral difuso (`same-year-possible-alias`).

`--fuzzy-review-threshold` controla el umbral de revisión y vale `0.72` de forma predeterminada; con `0` se desactiva la revisión y esos títulos pasan a faltantes.

`--recommend-torrents` añade una release preferida a cada ausencia según `--torrent-priority`. La prioridad predeterminada es:

1. `720p:bluray`.
2. `1080p:bluray`.
3. `2160p:bluray`.
4. `720p:web`.
5. `1080p:web`.
6. `2160p:web`.

La salida CSV reúne todo el catálogo con estado `owned`, `review` o `missing`, ruta local, método de coincidencia, similitud y torrent recomendado; incluye las filas `owned` aunque no se pase `--show-owned`, que sólo decide si el JSON las lleva. La salida HTML presenta las ausencias por año de estreno y fecha de alta descendentes, con enlaces clicables, y separa los casos de revisión sin torrent. La salida Markdown enumera ausencias y casos de revisión. Usar `--output` para escribir informes grandes en un archivo.

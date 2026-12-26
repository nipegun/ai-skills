# Límites de tasa de YTS

## Índice

1. [Conclusión operativa](#conclusión-operativa)
2. [Qué se midió](#qué-se-midió)
3. [Resultados](#resultados)
4. [Lo que sí rompe las ejecuciones](#lo-que-sí-rompe-las-ejecuciones)
5. [Cómo repetir la medición](#cómo-repetir-la-medición)

## Conclusión operativa

**No hay ningún límite de tasa observable.** Medido el 4 de agosto de 2026 contra `https://movies-api.accel.li/api/v2` con unas 600 peticiones repartidas en escalones de 1 a 132 peticiones por segundo: cero respuestas `429`, cero `403`, cero `503`, ninguna cabecera `Retry-After` y ninguna cabecera `X-RateLimit-*`.

Por tanto, el ritmo predeterminado del parser —`--request-delay 0.2`— no está calibrado contra un muro real, porque no se encontró ninguno. Es sencillamente un ritmo cortés, muy por debajo de cualquier cosa que moleste al servicio. **No hace falta bajarlo y no conviene subirlo.**

Dos matices que hacen que la pregunta importe menos de lo que parece:

- El parser es **secuencial**: abre una petición, espera la respuesta y abre la siguiente. Con una latencia mediana de 0,25–0,35 s, su techo absoluto está en **3–4 peticiones por segundo** aunque se ponga `--request-delay 0`. Nunca puede acercarse a los ritmos donde cabría esperar un bloqueo.
- Medido de extremo a extremo, un `--pages 0` completo (150 peticiones seguidas con el retardo predeterminado) rinde **0,82 peticiones por segundo reales**, porque las pausas y algún tirón de latencia dominan el total.

## Qué se midió

Sonda: `scripts/yts_rate_probe.py`. Sube el ritmo por escalones, y cuando un escalón resulta sospechoso lo confirma **con el tráfico ya parado** antes de declarar bloqueo. Esa confirmación es imprescindible: en la primera pasada un corte SSL aislado se tomó por un bloqueo a 4 req/s, y la comprobación en reposo respondió `200` a los 0,24 s, demostrando que era ruido de red.

Se separan tres señales que es fácil confundir:

| Señal | Qué significa |
|---|---|
| `429`, `403`, `503` | Limitación explícita del servidor. Es lo único que prueba un rate limit. |
| Corte o timeout de conexión | Ruido de red. Sólo cuenta si se repite en la misma ráfaga y persiste en reposo. |
| Latencia alta con `200` final | Congestión: la petición se atiende, sólo tarda. No es un bloqueo. |

El despacho de peticiones lo marca un hilo programador y la latencia la absorbe un pool de hilos. Sin eso el ritmo real quedaría limitado a 1/latencia y los escalones altos serían ficticios: en la primera pasada, pidiendo 4 req/s se estaban enviando 0,45.

## Resultados

Ráfagas con despacho controlado, 20–30 peticiones por escalón:

| Ritmo pedido | Ritmo real de salida | Códigos | Latencia p50 | Latencia máx |
|---:|---:|---|---:|---:|
| 1 req/s | 1,05 req/s | 20× `200` | 0,274 s | 30,30 s |
| 2 req/s | 2,11 req/s | 20× `200` | 0,317 s | 33,39 s |
| 4 req/s | 4,21 req/s | 20× `200` | 0,247 s | 4,50 s |
| 8 req/s | 8,42 req/s | 20× `200` | 0,265 s | 30,26 s |
| 16 req/s | 16,84 req/s | 20× `200` | 0,257 s | 30,26 s |
| 32 req/s | 33,66 req/s | 20× `200` | 0,293 s | 30,27 s |
| 64 req/s | 66,19 req/s | 30× `200` | 0,228 s | 0,28 s |
| 128 req/s | 132,23 req/s | 30× `200` | 0,257 s | 8,07 s |

Escalones secuenciales con una sola conexión viva (30 peticiones cada uno) con retardos de 0,5 s, 0,2 s, 0,1 s y 0 s: todos `200`.

Carga sostenida realista, que es la que de verdad importa —150 peticiones secuenciales con `--request-delay 0.2`, equivalente a un `--pages 0` del catálogo de ciencia ficción:

- 150 de 150 con `200`. Ningún fallo.
- 182,5 s en total: **0,82 req/s efectivos**.
- Latencia p50 0,350 s, p90 2,536 s, p99 30,392 s, máx 30,701 s.
- 4 peticiones por encima de 5 s.

El sitio web `https://yts.gg/api/v2` a 4 req/s: 20 de 20 con `200`. La documentación en `/api` responde sin desafío de Cloudflare; son las páginas `browse-movies` las que sí pueden lanzarlo.

Cabeceras devueltas en todos los casos: `server: cloudflare` y `cf-ray`. Ninguna cabecera de cuota.

## Lo que sí rompe las ejecuciones

El problema real nunca fue el ritmo, sino la **fiabilidad por petición**. Entre todas las pasadas aparecieron 2 fallos duros en unas 600 peticiones (≈ 0,3 %): un `SSL: UNEXPECTED_EOF_WHILE_READING` y un `URLError`. Además, entre un 2 % y un 3 % de las peticiones se estancan más de 5 s, algunas hasta 30 s, aunque terminan devolviendo `200`.

Se descartó que los estancamientos fuesen culpa del entorno: el host no tiene ruta IPv6 hacia la API, pero esa conexión falla en 0,000 s y cae a IPv4 de inmediato, así que no explica los 30 s. Forzando IPv4 los estancamientos siguen apareciendo.

Con un 0,3 % de fallo por petición, un `--pages 0` de ciencia ficción —unas 115 páginas— tenía cerca de un **29 % de probabilidad de abortar entero**, porque el parser no reintentaba nada. Ese era el verdadero riesgo, no un bloqueo por tasa.

Por eso el parser reintenta con retroceso exponencial (`--max-retries`, 4 de forma predeterminada, y `--retry-backoff`, 1,5 s de base):

- Reintenta ante `408`, `425`, `429`, `500`, `502`, `503`, `504` y ante cualquier corte o timeout de conexión.
- No reintenta ante `400` o `404`, que no mejoran repitiendo.
- Respeta `Retry-After` cuando el servidor la envía, en segundos o como fecha HTTP, con un tope de 60 s.
- Añade un jitter de hasta 0,4 s para que dos ejecuciones simultáneas no reintenten sincronizadas.

Con cuatro reintentos, la probabilidad de perder una ejecución larga por un corte esporádico deja de ser relevante.

Toda salida que consulte la API incluye un bloque `network` con `http_requests`, `retries`, `rate_limited_responses` y `retry_reasons`. Si `rate_limited_responses` deja de ser `0` alguna vez, es que YTS ha introducido un límite y esta página debe rehacerse.

## Cómo repetir la medición

Conviene rehacerla si cambia el dominio o si `rate_limited_responses` deja de valer cero:

```bash
python3 scripts/yts_rate_probe.py --levels 1,2,4,8,16,32 --burst 20 --output sonda.json
```

Escalones altos, sólo si los anteriores salen limpios:

```bash
python3 scripts/yts_rate_probe.py --levels 64,128 --burst 30 --cooldown 15
```

Opciones útiles: `--api-base` para apuntar a otra base, `--burst` para las peticiones por escalón, `--cooldown` para el reposo entre escalones y `--confirm-attempts` para las comprobaciones en reposo antes de declarar bloqueo. La sonda se detiene sola en cuanto confirma un bloqueo y mide cuánto tarda el servicio en volver a responder.

Mantener las ráfagas cortas. El objetivo es localizar el umbral con el mínimo tráfico posible, no castigar un servicio gratuito.

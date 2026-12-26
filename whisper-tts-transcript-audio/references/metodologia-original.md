# Evidencia y metodología de origen

## Material leído

Fuente: carpeta `transcripciones/_proceso` del lote histórico original (ruta interna omitida).

Se leyeron los 405 archivos originales completos (303.884.380 bytes), analizando los JSON, textos, subtítulos, comandos y registros. Inventario por grupos: 6 archivos raíz, 180 JSON finales, 180 registros, 36 archivos de primeras pasadas y 3 archivos de revisión de un tramo musical. Después se añadieron los tres archivos de reglas exigidos por el usuario; no forman parte de ese inventario original.

El resultado registrado el 11 de noviembre de 2026 fue: 180 audios, 69,508 horas, 180 TXT, 180 SRT, 715.576 palabras y cero fallos. El conjunto de JSON finales contiene 53.022 segmentos y 1.066.889 tokens. Todos declaran `es` como idioma detectado; ese campo no describe cada cambio de idioma del audio. La verificación histórica comprueba integridad y anomalías, con revisión adicional del episodio musical, no exactitud de cada palabra.

| Archivo o grupo | Papel en el proceso |
| --- | --- |
| `comando-primera-pasada.txt` | Bash con Python embebido: inventario, conversión, lote GPU, estado y avisos. |
| `comando-transcripcion.txt` | Añade compatibilidad con estado anterior y reparación mediante `-mc 0`; después invoca la revisión específica del tramo musical. |
| `comandos-ejecutados.txt` | 180 comandos principales de Whisper y 12 segundas pasadas, además de las conversiones. |
| `estado.json` | Configuración, firma, tamaño/fecha de los audios, duración, estado, palabras, idioma, probabilidades y avisos. |
| `registros/` | Comandos de cada episodio, información de GPU, reconocimiento y tiempos. |
| `segmentos/` | JSON completo con segmentos, tiempos, tokens y probabilidades. |
| `primeras-pasadas/` | TXT, SRT y JSON anteriores a la reparación de 12 episodios. |
| Script y carpeta de revisión puntual | Revisión reproducible de letra cantada omitida por VAD. |
| `verificacion-final.json` | Inventario final, fallos, anomalías, conservación de tamaño/fecha y referencia a la revisión musical. |

En el lote histórico se repararon 12 episodios. Las primeras pasadas contienen las repeticiones que activaron la reparación. Ningún JSON final repite una línea normalizada de más de 45 caracteres 3 o más veces. No se observaron segmentos con inicio posterior al fin.

## Parámetros reproducibles

Whisper.cpp local: `~/.local/share/whisper.cpp/whisper-cli` (ruta local omitida; configurable con `--cli`).

| Recurso | Valor histórico |
| --- | --- |
| Modelo | `ggml-large-v3.bin` (por defecto en `~/.local/share/whisper.cpp/models/`), completo, tipo f16 según `ftype = 1` |
| SHA-256 del modelo | `64d182b440b98d5203c4f9bd541544d84c605196c4f7b845dfa11fb23594d1e2` |
| VAD | `ggml-silero-v6.2.0.bin` (por defecto en `~/.local/share/whisper.cpp/models/`) |
| SHA-256 del VAD | `2aa269b785eeb53a82983a20501ddf7c1d9c48e33ab63a41391ac6c9f7fb6987` |
| Paralelismo | 3 procesos de Whisper; 5 hilos por proceso |
| GPU observada | CUDA, 15.943 MiB de VRAM; unos 3.094 MB solo para los pesos por proceso |
| Idioma | `auto`, traducción desactivada |
| Salida | `-otxt -osrt -ojf` |

Los hashes describen los archivos históricos, no un requisito para cualquier futura versión. El script reutilizable calcula hashes reales para no atribuir a otro archivo un hash antiguo. Si se busca reproducción estricta, comparar estos valores con `--dry-run`.

Conversión original:

```bash
ffmpeg -nostdin -hide_banner -loglevel error -y -threads 1 \
  -i '/ruta/original.mp3' -vn -ac 1 \
  -af 'aresample=16000:resampler=soxr:precision=28' \
  -c:a pcm_f32le '/ruta/temporal/audio.wav'
```

Opciones originales de reconocimiento, además de modelo, audio y prefijo de salida:

```text
-l auto -t 5 -bs 8 -bo 8 -fa -sns
--prompt <glosario> --carry-initial-prompt
--vad -vm <modelo-silero> -vt 0.35 -vspd 100 -vsd 700 -vp 300 -vo 0.10
-otxt -osrt -ojf
```

Glosario histórico, útil únicamente si el contenido lo justifica:

```text
NiPeGun, hacks4geeks. Apple, iPhone, iPad, MacBook Pro, macOS, Hackintosh, Microsoft, Windows, GNU/Linux, Debian, Android, hardware, software, open source, gaming, router, NAS, Telegram, WhatsApp, Bitcoin.
```

## Qué se generalizó

Se conservaron conversión, modelo, detección de voz, decodificación, salidas, análisis de repeticiones y una única reparación sin contexto. Se hicieron configurables rutas, glosario, concurrencia e idioma; se añadió selección de un archivo, comprobación de las tres salidas y hashes reales para reanudar con más garantías. Los resultados incompatibles se destinan a otra salida y los resultados previos se respaldan antes de reprocesar.

La primera implementación reanudaba comprobando principalmente el TXT; el script de la skill comprueba TXT, SRT y JSON. No reutiliza literalmente el script de revisión puntual del lote histórico, porque contiene rutas, SHA-256, tiempos y una frase exclusivos de ese audio. Su técnica se recoge en [revisiones.md](revisiones.md).

## Validación de esta adaptación

Los helpers se comprobaron con siete pruebas aisladas de comportamiento en [scripts/probar.py](../scripts/probar.py): reanudación y recuperación de una salida ausente, reparación con primera pasada archivada, detención ante repeticiones persistentes, protección ante configuración distinta, simulación sin salidas, detección de cambios en el original y desplazamiento de marcas con tokens sin tiempo disponible.

El 11 de noviembre de 2026 también se transcribió una muestra temporal de 12 segundos de un audio de prueba, con los modelos cuyos hashes figuran arriba y uso de CUDA confirmado en el registro. Se generaron TXT, SRT y JSON y la verificación automática terminó sin avisos. Esta prueba funcional en español no certifica la exactitud de futuros audios mixtos ni sustituye la revisión de cambios de idioma.

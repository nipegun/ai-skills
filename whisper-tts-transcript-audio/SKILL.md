---
name: whisper-tts-transcript-audio
description: Transcribir audios locales o carpetas a TXT y SRT con Whisper.cpp large-v3, CUDA y Silero VAD, conservando la mezcla de español de España, español de Argentina e inglés estadounidense. Usar para repetir la metodología de hacks4geeks, reanudar lotes y revisar repeticiones o voz omitida. No genera voz TTS ni traduce a otro idioma.
---

# Transcripción local con Whisper.cpp

Convertir los audios en texto fiel al idioma hablado, conservando los originales. El nombre solicitado contiene `tts`, pero el trabajo es reconocimiento de voz (audio a texto). El usuario quiere conservar la mezcla de español de España, español de Argentina e inglés con acento de Estados Unidos, sin traducir ni neutralizar sus variedades.

## Preparar el lote

1. Resolver la ruta real del archivo o carpeta. En GVfs la ruta observada es `smb-share:…`; no dar por válida la variante `smbshare:…`. El script recorre únicamente los archivos directos de una carpeta. Seleccionar explícitamente otros lotes si se necesitan subcarpetas.
2. Usar Python 3.10+ en Linux, FFmpeg con `libsoxr`, `ffprobe`, Whisper.cpp y los modelos locales. Los valores predeterminados buscan `~/.local/share/whisper.cpp/whisper-cli`, `~/.local/share/whisper.cpp/models/ggml-large-v3.bin` y `~/.local/share/whisper.cpp/models/ggml-silero-v6.2.0.bin`. Se pueden cambiar con `--cli`, `--model` y `--vad-model`. No sustituir `large-v3` completo por turbo, modelos pequeños o cuantizados sin que la tarea lo requiera.
3. Comprobar recursos antes de un lote grande. El original empleó 3 procesos, 5 hilos cada uno y una GPU con unos 16 GB de VRAM. Usar `--workers 1` cuando haya menos memoria o la capacidad sea desconocida. Mantener `--threads 5` permite variar la concurrencia sin invalidar la reanudación. Usar `--cpu --workers 1` únicamente cuando se haya elegido CPU; registrar esa diferencia.
4. Dejar `--language auto` para contenido mixto. Si existe un glosario conocido, pasarlo en `--prompt` sin inventar nombres ni añadir instrucciones de traducción. El prompt del podcast no debe contaminar otros contenidos. Los acentos regionales no requieren códigos de idioma distintos: `es` cubre las dos variedades citadas.

## Ejecutar y reanudar

En los comandos siguientes, asignar `skill_dir` a la ubicación real de esta skill:

```bash
skill_dir='/ruta/a/whisper-tts-transcript-audio'
python3 "$skill_dir/scripts/transcribir.py" '/ruta/audios' --dry-run
python3 -u "$skill_dir/scripts/transcribir.py" '/ruta/audios' --workers 3
```

`--dry-run` lee archivos y calcula hashes para mostrar el plan; no carga el modelo para inferencia ni escribe transcripciones. La ejecución real comprueba también la conversión SoX y la inferencia. Para un solo archivo o una salida distinta:

```bash
python3 -u "$skill_dir/scripts/transcribir.py" '/ruta/entrevista.mp3' \
  --output '/ruta/resultados' --workers 1 --prompt 'Nombres y términos conocidos'
```

El script mantiene los parámetros de la metodología: audio mono de 16 kHz, PCM float32, SoX con precisión 28, sin normalización ni reducción de ruido; `large-v3`, beam/best-of 8, Flash Attention en GPU, supresión de tokens no verbales y Silero VAD con umbral 0,35, voz mínima 100 ms, silencio 700 ms, margen 300 ms y solapamiento 0,10 s. Conserva TXT, SRT y JSON completo con tokens. Consultar [el proceso de origen](references/metodologia-original.md) para sus hashes, comandos y evidencia.

Los WAV temporales se crean en caché local, también cuando los originales están en SMB. El bloqueo del lote es local y depende de la salida; mantener la misma `--cache` en procesos que compartan destino. Los procesos hijos se ejecutan sin `LD_LIBRARY_PATH` ni `LD_PRELOAD`, como en el procedimiento original; no modificar globalmente esas variables.

Repetir el mismo comando reanuda el lote: reutiliza archivos terminados únicamente si coinciden configuración, tamaño y fecha del original, y hashes de las tres salidas. Cambiar `--workers` no invalida el reconocimiento. Los modelos y el ejecutable se identifican por su hash real. Ante configuraciones incompatibles o salidas ajenas sin estado, elegir otra carpeta de salida. No ejecutar el script nuevo sobre el archivo histórico `estado.json`: su esquema es diferente.

Las salidas se publican con sustitución atómica por archivo, y se marca el episodio completo al terminar las tres. Los resultados existentes se respaldan antes de reprocesarlos. El bloqueo coordina procesos de esta máquina; no garantiza exclusión entre equipos distintos que escriban en el mismo SMB.

## Revisar calidad y mezcla de idiomas

- Una línea normalizada de más de 45 caracteres repetida al menos 3 veces dispara una única segunda pasada con `-mc 0`. Se archiva la primera. Si persiste, conservar candidatos y marcar fallo para revisión; no reintentar indefinidamente ni eliminar frases que podrían ser reales.
- La densidad inferior a 0,35 palabras por segundo, el idioma inesperado o frases sospechosas de subtitulado generan avisos. Son indicios, no prueba de error. La probabilidad media de tokens no es una medida certificada de exactitud.
- `auto` puede detectar el idioma dominante de un archivo; `result.language = es` no prueba que los tramos en inglés estén bien transcritos. Contrastar muestras alrededor de los cambios de idioma conocidos o sospechados. Si un tramo inglés se convierte en español, omite palabras o inventa texto, recortarlo y reconocerlo con `--language en --no-context`; usar `es` para los tramos españoles. No forzar español sobre un archivo mixto entero. No usar `--translate`/`-tr`.
- Si VAD omite canto o voz entre música, hacer una revisión dirigida sin VAD y con el idioma del tramo conocido. Un caso histórico con voz cantada usó una selección específica de 58–92 s; esos tiempos y su comprobación de texto no son reglas para otros audios.
- Seguir [revisiones de tramos](references/revisiones.md) para extraer audio, restaurar tiempos absolutos y guardar decisiones sin inventar palabras ni perder fragmentos correctos.

Si no se puede escuchar o contrastar un fragmento, declararlo pendiente de revisión. No presentar una comprobación automática como revisión auditiva completa.

## Entregar y verificar

```text
transcripciones/
  <nombre>.txt
  <nombre>.srt
  _proceso/
    estado.json
    comandos-ejecutados.txt
    script-transcripcion.py
    verificacion-final.json
    segmentos/<nombre>.json
    registros/<nombre>.log
    primeras-pasadas/          # solo si hubo repeticiones
```

Comprobar que los registros muestran uso real de CUDA en ejecuciones GPU; la presencia de `-fa` por sí sola no lo acredita. Conservar los avisos y revisiones. Para verificar de nuevo sin cargar modelos:

```bash
python3 "$skill_dir/scripts/transcribir.py" '/ruta/audios' --verify-only
```

Indicar la misma `--output` si se eligió otra salida. La verificación examina todo el estado de ese destino. Los códigos de salida son `0` para integridad automática sin avisos, `1` para fallos y `2` para resultados que requieren revisión. Comprobar también que el inventario de audios solicitado está completo, pues `--verify-only` no añade nuevos archivos al lote.

Al terminar, informar ubicación, número de audios, idiomas conservados, archivos fallidos y revisiones pendientes. No afirmar que se tradujo ni que cada palabra se verificó de oído.

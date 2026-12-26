# Revisar voz omitida y cambios de idioma

Usar esta guía cuando haya repeticiones persistentes, baja densidad, canto descartado o cambios entre español e inglés reconocidos incorrectamente. Conservar el audio, la primera salida y los registros; comparar candidatos con el tramo audible antes de sustituir texto.

## Delimitar el problema

Buscar el intervalo en SRT/JSON y escuchar el audio correspondiente cuando exista una herramienta de escucha. Tomar un margen antes y después que no corte palabras. Determinar si el problema es idioma, contexto repetitivo o detección de voz. Para ambos acentos españoles se usa `es`; para el inglés estadounidense, `en`. No hay que traducir ni convertir expresiones argentinas a españolas.

En un audio mixto no forzar un solo idioma global como arreglo automático. Reconocer tramos suficientemente homogéneos con su idioma conocido y luego integrar únicamente lo que se haya verificado. No usar `-tr`: la ayuda local de Whisper.cpp lo define como traducción al inglés, ajena a esta tarea.

## Crear un candidato del recorte

Ejemplo con un tramo de 58 a 92 segundos: esos tiempos ilustran el caso histórico, deben sustituirse por los del audio actual. Crear la carpeta de revisión fuera de la carpeta de audios del lote.

```bash
skill_dir='/ruta/a/whisper-tts-transcript-audio'
audio='/ruta/audio-original.mp3'
revision='/ruta/resultados/_proceso/revisiones/tramo-01'
mkdir -p "$revision"
ffmpeg -nostdin -hide_banner -loglevel error \
  -i "$audio" -ss 58 -t 34 -vn -ac 1 \
  -af 'aresample=16000:resampler=soxr:precision=28' \
  -c:a pcm_f32le "$revision/recorte.wav"
python3 -u "$skill_dir/scripts/transcribir.py" "$revision/recorte.wav" \
  --output "$revision/candidato" --language es --workers 1 --no-context --no-vad
python3 "$skill_dir/scripts/desplazar_marcas.py" \
  "$revision/candidato/_proceso/segmentos/recorte.json" \
  --offset-seconds 58 --source "$audio" --output-prefix "$revision/absoluto"
```

Elegir `en` para un tramo inglés. Desactivar VAD si el problema es voz descartada, particularmente canto; mantenerlo si solo se investiga el idioma de habla normal. El caso histórico usó CPU (`--cpu --workers 1 --threads 4` en el script nuevo), sin VAD, sin contexto y sin prompt. Eso no obliga a usar CPU para cada revisión futura.

`desplazar_marcas.py` suma el inicio del recorte, en milisegundos, a segmentos y tokens, y regenera TXT/SRT/JSON. Conserva las marcas negativas de tokens que indican tiempo no disponible. Por defecto conserva todo el texto; `--omit-music-labels` elimina únicamente segmentos cuyo texto entero sea una de las etiquetas de música documentadas en el script. No elimina fragmentos cantados. No ejecutarlo dos veces sobre un JSON ya desplazado.

## Integrar y registrar

El helper genera candidatos nuevos y rechaza sobrescribirlos. Los candidatos absolutos representan solo el recorte, no el episodio completo. Para integrar una corrección:

1. Verificar que el lote no esté activo y conservar copias del TXT, SRT, JSON, registro y estado anteriores.
2. Comprobar que el SHA-256 del audio coincide con el utilizado al revisar. Registrar selección de tiempos, idioma, parámetros y evidencia que justifica el cambio.
3. Integrar los segmentos corregidos dentro del JSON completo, preservando los tramos correctos anteriores y posteriores. Resolver bordes que atraviesen el recorte al comparar con el audio; no eliminar automáticamente todo segmento solapado. Regenerar el TXT y numerar de nuevo el SRT a partir del JSON integrado.
4. Verificar que las marcas vuelven a la escala del original y que no se desplazaron dos veces. Conservar la relación entre los segmentos y sus tokens; no presentar probabilidades antiguas como confianza de palabras editadas manualmente.
5. Publicar las tres salidas juntas a nivel lógico, mediante temporales y sustituciones por archivo. En el estado de esta skill, actualizar `output_sha256` en orden TXT/SRT/JSON, `word_count`, probabilidades si siguen siendo válidas y la referencia `manual_review`; registrar por separado qué avisos quedaron resueltos y cuáles siguen abiertos. No mezclar esta actualización con un lote en ejecución.
6. Ejecutar `--verify-only` y revisar su informe. Una densidad baja puede seguir siendo correcta si casi todo el audio es instrumental; el verificador seguirá señalándola y la decisión humana debe constar en el archivo de revisión. No falsificar duraciones ni borrar la advertencia para obtener un código cero.

## Caso histórico de revisión musical

El audio estaba ligado a un SHA-256 específico (omitido). Se reconocieron los 34 segundos entre 58 y 92, con idioma español, `-ng -t 4 -bs 8 -bo 8 -mc 0 -sns`, sin VAD ni prompt. Se sumaron 58.000 ms a segmentos y tokens; se conservaron 53 palabras de letra cantada y se omitieron únicamente etiquetas de música. La probabilidad media registrada fue 0,942. Las secciones instrumentales se dejaron sin texto.

La comprobación histórica de una frase inicial y la sustitución del episodio completo solo tenían sentido para ese archivo identificado. No reutilizar esa frase, hash o intervalo como criterio para otros audios, ni completar letras de memoria.

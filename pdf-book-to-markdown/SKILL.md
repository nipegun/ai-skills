---
name: pdf-book-to-markdown
description: Convierte libros distribuidos como archivos PDF en documentos Markdown (.md) fieles al original, con nombre final basado en año de publicación, título y autor, detección del idioma y comprobación de modelos de Tesseract. Usar cuando Codex deba transcribir un libro completo o un rango de sus páginas, ya contenga texto incrustado, contenido mixto o páginas escaneadas como imágenes que requieran OCR; proponer al usuario los paquetes de idioma ausentes sin instalarlos automáticamente; conservar el índice, el orden de lectura, capítulos, subcapítulos, listas, notas, tablas, figuras y estilo editorial; y reconstruir fragmentos de programación dentro de cercas de código Markdown. No usar como conversor genérico de formularios, facturas u otros PDF sin estructura de libro.
---

# Libro PDF a Markdown

Transformar el libro contenido en el PDF sin modificar el original y entregar un archivo `.md` en UTF-8 llamado `AAAA - Título [Autor].md`. Tratar la extracción y el OCR como materia prima: reconstruir después la estructura mediante el índice y la inspección visual.

## Principios obligatorios

- Mantener el idioma, la ortografía, la puntuación, la numeración y la redacción originales. Corregir errores del OCR comprobándolos en la imagen, pero no «mejorar» al autor.
- Procesar todas las páginas en su orden físico y distinguir ese número de la paginación impresa.
- Preservar la jerarquía real del libro. No convertir automáticamente cada línea grande o cada salto de página en un encabezado.
- No inventar texto ilegible. Marcar provisionalmente `[ilegible]`, revisar la imagen a mayor resolución y declarar cualquier fragmento que siga sin resolverse.
- Verificar visualmente cada página escaneada. Usar vistas agrupadas para el control general y ampliar títulos, código, tablas, fórmulas y páginas de baja confianza.
- Encerrar cada fragmento de programación en una cerca de al menos tres acentos graves. Conservar exactamente espacios, saltos, símbolos, mayúsculas y literales.
- No presentar `raw.md` como resultado final: contiene texto de extracción aún no reconstruido.
- No instalar ni modificar nada del sistema. Comprobar antes los modelos de Tesseract, proponer al usuario los que falten y esperar su autorización.

## Flujo

### 1. Inspeccionar el PDF

Resolver primero la ruta de entrada y un directorio de trabajo independiente. Resolver el nombre definitivo del `.md` después de revisar los metadatos editoriales. No escribir dentro del PDF ni sobrescribir un resultado existente.

Ejecutar:

```bash
pdfinfo "<entrada.pdf>"
pdffonts "<entrada.pdf>"
pdfimages -list "<entrada.pdf>"
pdftotext -f 1 -l 5 -layout -nopgbrk "<entrada.pdf>" -
```

Muestrear también páginas del principio, centro y final. Considerar escaneado un PDF sin texto útil y con una imagen de página completa por página. Considerar mixto un PDF en el que solo algunas páginas carezcan de texto o tengan texto corrupto.

Leer [ocr-y-diagnostico.md](references/ocr-y-diagnostico.md) cuando haya páginas escaneadas, orientación incorrecta, columnas, baja confianza o código difícil.

### 2. Detectar y confirmar los idiomas

Leer [idiomas-tesseract.md](references/idiomas-tesseract.md) y ejecutar:

```bash
python3 "<ruta-de-la-skill>/scripts/detect_pdf_languages.py" \
  "<entrada.pdf>" \
  --workdir "<directorio-de-detección>"
```

Abrir al menos tres imágenes representativas de `samples/` y confirmar el resultado contra páginas de prosa. Si la detección es dudosa, muestrear más páginas; no inferir el idioma únicamente por el título o el código.

El detector termina con `0` cuando confirma los idiomas y todos sus modelos están instalados, con `3` cuando falta algún modelo y con `4` cuando el idioma no queda determinado. Un `3` o un `4` no son fallos de ejecución: obligan a revisar las muestras o a pedir autorización antes de seguir. Cualquier otro error se comunica con `2`.

Comparar los códigos confirmados con `tesseract --list-langs`. Si falta un modelo, presentar al usuario los paquetes y comandos de `language-report.json`, aclarar que no se ejecutó nada y pedir autorización. Detener el OCR hasta que el usuario autorice la instalación o elija otra alternativa. Después de una instalación autorizada, verificar los modelos y repetir la detección.

### 3. Elegir el modo

- Usar `auto` para un PDF digital o mixto: conservar texto incrustado de calidad y aplicar OCR solo donde falte o sea defectuoso.
- Usar `ocr` cuando todas las páginas sean imágenes o el texto oculto sea inservible.
- Usar `text` únicamente si se ha comprobado que todas las páginas contienen texto fiable.
- Pasar siempre `--ocr-lang` con los códigos confirmados, por ejemplo `eng`, `spa` o `spa+eng`. No continuar con un idioma incorrecto.

### 4. Extraer por páginas

Ejecutar el recurso sin modificarlo:

```bash
python3 "<ruta-de-la-skill>/scripts/extract_pdf.py" \
  "<entrada.pdf>" \
  --workdir "<directorio-de-trabajo>" \
  --mode auto \
  --ocr-lang "<códigos-confirmados>" \
  --jobs 2
```

Usar `--pages 1-30,145,200-210` para una prueba o un reintento. Usar `--resume` solo con el mismo PDF y la misma configuración. Consultar `--help` para los ajustes de resolución, segmentación y OCR.

El extractor genera:

- `pages/page-NNNN.txt`: texto elegido para cada página;
- `images/`: imágenes de las páginas sometidas a OCR o renderizadas por petición;
- `ocr/`: texto, TSV y hOCR con posiciones y confianza;
- `raw.md`: concatenación auditable con marcadores de página;
- `manifest.json` y `review.tsv`: procedencia, métricas y avisos.

Revisar todos los avisos y toda página vacía inesperada. No eliminar el directorio de trabajo hasta aceptar el resultado final.

### 5. Reconstruir el esquema antes del cuerpo

Leer completamente [reconstruccion-editorial.md](references/reconstruccion-editorial.md) antes de editar el Markdown.

Localizar portada, créditos, prólogos, índice y comienzo de cada capítulo. Crear en el directorio de trabajo un esquema temporal con:

- título exacto y autores;
- niveles de capítulos y subcapítulos;
- numeración original;
- correspondencia entre páginas PDF y páginas impresas;
- páginas con código, tablas, figuras, fórmulas, notas o diseño multicolumna.

Usar el índice como fuente principal de jerarquía y las páginas de apertura como confirmación. Resolver discrepancias contra la página impresa, no mediante suposiciones.

### 6. Resolver los metadatos y el nombre de salida

Determinar el año de publicación, el título y el autor antes de crear el entregable:

- Si el nombre de entrada ya cumple `AAAA - Título [Autor].pdf`, considerar esos componentes metadatos suministrados por el usuario y conservar literalmente su ortografía y capitalización.
- En los demás casos, obtener el título y el autor de la portadilla o la portada; obtener el año de la página de créditos de la edición. Usar metadatos internos del PDF solo cuando sean coherentes con las páginas visibles.
- No usar como año de publicación la fecha de creación, digitalización o modificación del archivo.
- Si un dato no puede determinarse, usar exactamente `0000`, `Unknown title` o `Unknown author`, según corresponda. No traducir esos marcadores.
- Limpiar únicamente caracteres que no sean seguros en nombres de archivo; no traducir, corregir ni convertir el título a capitalización de título.

Calcular un destino libre con:

```bash
python3 "<ruta-de-la-skill>/scripts/resolve_output_filename.py" \
  "<entrada.pdf>" \
  --output-dir "<directorio-de-salida>" \
  --year "<año-confirmado>" \
  --title "<título-confirmado>" \
  --author "<autor-confirmado>" \
  --json
```

Omitir las opciones de componentes desconocidos. Omitir las tres si el nombre del PDF ya tiene el formato requerido y debe conservarse literalmente.

El recurso no crea archivos. Si el nombre base ya existe, añade `001` después del título y sigue con el número posterior al mayor existente, por ejemplo `0000 - Unknown title 002 [Unknown author].md`. Aplica la misma protección a libros con metadatos conocidos y nunca sobrescribe. Reconoce `Unkown title` y `Unknown autor` solo para continuar una serie preexistente escrita con esas variantes; cuando no existe esa serie, usa las grafías canónicas.

No añadir al nombre final rangos de páginas, indicadores de OCR, fechas de conversión ni otros sufijos ajenos a la secuencia de colisiones. Volver a comprobar que la ruta calculada sigue libre inmediatamente antes de crear el archivo.

### 7. Construir un borrador fiel

Partir de `raw.md`, no de una sola extracción global. Mantener durante la revisión los comentarios `<!-- source-page: N; ... -->` para detectar omisiones.

- Reunir líneas partidas únicamente cuando formen el mismo párrafo.
- Deshacer guiones de final de línea solo cuando sean guiones tipográficos de partición; conservar palabras compuestas y operadores.
- Quitar encabezados corridos, pies y números de página repetidos solo después de comprobar que no aportan contenido.
- Representar títulos con `#` a `######`, listas con su anidación, notas con referencias Markdown y énfasis solo cuando sea inequívoco.
- Mantener el índice, su orden, numeración y sangría. No crear enlaces si no se pueden comprobar sus destinos.
- Transcribir el código desde la imagen y encerrarlo entre cercas Markdown. Usar una etiqueta de lenguaje solo cuando sea segura; usar `text` para salidas de consola.
- Conservar figuras o diseños que no admitan transcripción fiel como recursos locales enlazados desde el `.md`, con texto alternativo descriptivo.

### 8. Revisar contra las páginas

Comparar en orden el borrador con todas las páginas originales. Ampliar y revisar de forma individual:

- cualquier confianza OCR inferior a 85;
- títulos, primeras y últimas páginas de sección;
- bloques monoespaciados, código, tablas, diagramas, fórmulas y notas;
- palabras partidas, caracteres parecidos (`0/O`, `1/l/I`, guiones y comillas);
- páginas con columnas, rotación, manchas o texto manuscrito.

Para una página problemática, extraerla en otro directorio con `--pages`, probar otro `--psm` o más resolución y copiar al borrador solo el texto verificado.

### 9. Validar y entregar

Ejecutar antes de quitar los marcadores:

```bash
python3 "<ruta-de-la-skill>/scripts/verify_conversion.py" \
  "<directorio-de-trabajo>" \
  "<borrador.md>" \
  --require-page-markers
```

Corregir cercas sin cerrar, marcadores ausentes, páginas con cobertura anormal y avisos de OCR. Después retirar del entregable los comentarios de procedencia, salvo que el usuario quiera trazabilidad, y ejecutar de nuevo sin `--require-page-markers`.

Entregar el `.md` UTF-8 con el nombre calculado en el paso 6 y, si existen figuras, su carpeta de recursos. Informar con precisión de páginas o caracteres que continúen dudosos; no afirmar fidelidad total si no se revisó el documento completo.

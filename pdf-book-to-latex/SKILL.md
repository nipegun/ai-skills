---
name: pdf-book-to-latex
description: Convierte libros distribuidos como archivos PDF en documentos LaTeX (.tex) fieles, estructurados y compilables, con nombre final basado en año de publicación, título y autor, detección del idioma y comprobación de los modelos de Tesseract y de la cadena de compilación de LaTeX. Usar cuando Codex deba transcribir un libro completo o un rango de sus páginas, ya contenga texto incrustado, contenido mixto o páginas escaneadas que requieran OCR; proponer al usuario los modelos de idioma y los paquetes de LaTeX ausentes sin instalarlos automáticamente; conservar el índice impreso, el orden de lectura, capítulos, subcapítulos, listas, notas, tablas, figuras, fórmulas y estilo editorial; y reconstruir código de programación en entornos LaTeX que preserven literalmente su formato. No usar como conversor genérico de formularios, facturas u otros PDF sin estructura de libro.
---

# Libro PDF a LaTeX

Transformar el libro contenido en el PDF sin modificar el original y entregar un archivo `.tex` UTF-8 llamado `AAAA - Título [Autor].tex`, acompañado por sus recursos locales cuando existan. Tratar la extracción y el OCR como materia prima: reconstruir después la estructura editorial y validar el código LaTeX.

## Principios obligatorios

- Mantener el idioma, la ortografía, la puntuación, la numeración y la redacción originales. Corregir errores del OCR comprobándolos en la imagen, pero no «mejorar» al autor.
- Procesar todas las páginas en su orden físico y distinguir ese número de la paginación impresa.
- Preservar la jerarquía real del libro. No convertir automáticamente cada línea grande ni cada salto de página en un comando de sección.
- No inventar texto ilegible. Marcar provisionalmente `[ilegible]`, revisar la imagen a mayor resolución y declarar cualquier fragmento que siga sin resolverse.
- Verificar visualmente cada página escaneada. Ampliar títulos, código, tablas, fórmulas y páginas de baja confianza.
- Representar cada fragmento de programación con `lstlisting`, `verbatim` u otro entorno literal. Conservar exactamente espacios, saltos, símbolos, mayúsculas y literales.
- Escapar los caracteres reservados en la prosa, pero no alterar contenido dentro de código literal, matemáticas o comandos LaTeX ya construidos.
- No presentar `raw.txt` como resultado final: contiene texto de extracción aún no reconstruido.
- No instalar ni modificar nada del sistema. Comprobar antes de empezar los modelos de Tesseract y la cadena de compilación de LaTeX, proponer al usuario lo que falte y esperar su autorización.

## Flujo

### 1. Inspeccionar el PDF

Resolver primero la ruta de entrada y un directorio de trabajo independiente. Resolver el nombre definitivo del `.tex` después de revisar los metadatos editoriales. No escribir dentro del PDF ni sobrescribir un resultado existente.

Ejecutar:

```bash
pdfinfo "<entrada.pdf>"
pdffonts "<entrada.pdf>"
pdfimages -list "<entrada.pdf>"
pdftotext -f 1 -l 5 -layout -nopgbrk "<entrada.pdf>" -
```

Muestrear también páginas del principio, centro y final. Considerar escaneado un PDF sin texto útil y con una imagen de página completa por página. Considerar mixto un PDF en el que solo algunas páginas carezcan de texto o tengan texto corrupto.

Leer [ocr-y-diagnostico.md](references/ocr-y-diagnostico.md) cuando haya páginas escaneadas, orientación incorrecta, columnas, baja confianza o código difícil.

### 2. Comprobar los requisitos de LaTeX

Comprobar la cadena de compilación antes de transcribir, no al final: descubrir en el paso 10 que falta un motor o un paquete obliga a esperar con el trabajo ya hecho.

```bash
python3 "<ruta-de-la-skill>/scripts/check_latex_requirements.py" \
  --workdir "<directorio-de-comprobación>"
```

Usar un directorio propio, distinto del que recibirá la extracción: `extract_pdf.py` exige un directorio de trabajo vacío y se detendría al encontrar el informe. Omitir `--workdir` si basta con la salida por pantalla.

El recurso comprueba los motores, los paquetes de la plantilla y las fuentes que esta declara. No se limita a mirar si el ejecutable existe: compila la plantilla real con un listado acentuado, porque un motor instalado puede estar inservible por un componente ausente y porque `listings` aborta con pdfLaTeX ante un carácter no ASCII sin equivalencia. Guarda `latex-report.json` y **no instala nada**.

Termina con `0` cuando hay al menos una vía de compilación y con `3` cuando no queda ninguna; `2` indica un error de ejecución. El estado `ready` significa que todo está disponible; `usable`, que se puede compilar pero este sistema no ofrece todas las vías; `incomplete`, que no hay ninguna.

Si falta algo, presentar al usuario los paquetes y comandos de `latex-report.json`, aclarar que no se ejecutó nada y pedir autorización. Con estado `incomplete`, detener la conversión hasta que el usuario autorice la instalación o acepte entregar el `.tex` sin compilar. Con estado `usable`, continuar y volver a comprobar con `--engine` cuando el paso 8 determine el motor: un libro en un alfabeto no latino necesita LuaLaTeX o XeLaTeX, y esa vía puede ser justamente la que falta.

```bash
python3 "<ruta-de-la-skill>/scripts/check_latex_requirements.py" --engine lualatex
```

Después de una instalación autorizada, repetir la comprobación antes de seguir.

### 3. Detectar y confirmar los idiomas

Leer [idiomas-tesseract.md](references/idiomas-tesseract.md) y ejecutar:

```bash
python3 "<ruta-de-la-skill>/scripts/detect_pdf_languages.py" \
  "<entrada.pdf>" \
  --workdir "<directorio-de-detección>"
```

Abrir al menos tres imágenes representativas de `samples/` y confirmar el resultado contra páginas de prosa. Si la detección es dudosa, muestrear más páginas; no inferir el idioma únicamente por el título o el código.

El detector termina con `0` cuando confirma los idiomas y todos sus modelos están instalados, con `3` cuando falta algún modelo y con `4` cuando el idioma no queda determinado. Un `3` o un `4` no son fallos de ejecución: obligan a revisar las muestras o a pedir autorización antes de seguir. Cualquier otro error se comunica con `2`.

Comparar los códigos confirmados con `tesseract --list-langs`. Si falta un modelo, presentar al usuario los paquetes y comandos de `language-report.json`, aclarar que no se ejecutó nada y pedir autorización. Detener el OCR hasta que el usuario autorice la instalación o elija otra alternativa. Después de una instalación autorizada, verificar los modelos y repetir la detección.

### 4. Elegir el modo

- Usar `auto` para un PDF digital o mixto: conservar texto incrustado de calidad y aplicar OCR solo donde falte o sea defectuoso.
- Usar `ocr` cuando todas las páginas sean imágenes o el texto oculto sea inservible.
- Usar `text` únicamente si se ha comprobado que todas las páginas contienen texto fiable.
- Pasar siempre `--ocr-lang` con los códigos confirmados, por ejemplo `eng`, `spa` o `spa+eng`. No continuar con un idioma incorrecto.

### 5. Extraer por páginas

Ejecutar:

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
- `raw.txt`: concatenación auditable con comentarios de página compatibles con LaTeX;
- `manifest.json` y `review.tsv`: procedencia, métricas y avisos.

Revisar todos los avisos y toda página vacía inesperada. No eliminar el directorio de trabajo hasta aceptar el resultado final.

### 6. Reconstruir el esquema antes del cuerpo

Leer completamente [reconstruccion-latex.md](references/reconstruccion-latex.md) antes de crear el `.tex`.

Localizar portada, créditos, prólogos, índice impreso y comienzo de cada capítulo. Crear un esquema temporal con:

- título exacto, autores y año de la edición;
- niveles de partes, capítulos y subcapítulos;
- numeración original;
- correspondencia entre páginas PDF y páginas impresas;
- páginas con código, tablas, figuras, fórmulas, notas o diseño multicolumna.

Usar el índice impreso como fuente principal de jerarquía y las páginas de apertura como confirmación. Resolver discrepancias contra la página impresa.

### 7. Resolver los metadatos y el nombre de salida

Determinar el año de publicación, el título y el autor antes de crear el entregable:

- Si el nombre de entrada ya cumple `AAAA - Título [Autor].pdf`, considerar esos componentes metadatos suministrados por el usuario y conservar literalmente su ortografía y capitalización.
- En los demás casos, obtener título y autor de la portadilla o portada, y el año de la página de créditos de la edición. Usar metadatos internos del PDF solo cuando coincidan con las páginas visibles.
- No usar como año de publicación la fecha de creación, digitalización o modificación del archivo.
- Si un dato no puede determinarse, usar exactamente `0000`, `Unknown title` o `Unknown author`. No traducir esos marcadores.
- Limpiar únicamente caracteres inseguros para el nombre de archivo; no traducir ni corregir el título.

Calcular un destino libre:

```bash
python3 "<ruta-de-la-skill>/scripts/resolve_output_filename.py" \
  "<entrada.pdf>" \
  --output-dir "<directorio-de-salida>" \
  --year "<año-confirmado>" \
  --title "<título-confirmado>" \
  --author "<autor-confirmado>" \
  --json
```

Omitir las opciones desconocidas. Omitir las tres si el nombre del PDF ya tiene el formato requerido. El recurso no crea archivos. Si el nombre base existe, añade `001` después del título y continúa después del mayor número existente; aplica la misma protección a cualquier libro y nunca sobrescribe. Reconoce las variantes históricas `Unkown title` y `Unknown autor` únicamente para continuar una serie ya existente.

No añadir rangos de páginas, indicadores de OCR ni fechas de conversión al nombre. Comprobar de nuevo que la ruta calculada sigue libre inmediatamente antes de crearla.

### 8. Construir el documento LaTeX

Copiar [plantilla-libro.tex](assets/plantilla-libro.tex) como punto de partida y adaptarla al documento; no conservar marcadores de posición. Elegir `book`, `report` o `article` según la estructura real. Configurar el idioma detectado y preferir LuaLaTeX o XeLaTeX para escrituras no latinas o necesidades Unicode.

Partir de `raw.txt` y mantener durante la revisión los comentarios `% source-page: N; ...`:

- reunir líneas partidas solo cuando pertenezcan al mismo párrafo;
- deshacer guiones de final de línea solo si son particiones tipográficas;
- eliminar encabezados corridos, pies y folios repetidos después de comprobarlos;
- mapear la jerarquía a `\part`, `\chapter`, `\section` y niveles sucesivos;
- reproducir el índice impreso como contenido del libro; no sustituirlo silenciosamente por `\tableofcontents`;
- usar `\emph`, listas, citas, notas, tablas, figuras y matemáticas solo cuando el original lo justifique;
- guardar las figuras necesarias en una carpeta relativa estable y referenciarlas con `\includegraphics`;
- envolver código en `lstlisting` o `verbatim`, sin escapar ni reformatear su contenido;
- no usar la imagen de una página completa como sustitución silenciosa de la transcripción.

### 9. Revisar contra las páginas

Comparar en orden el borrador con todas las páginas originales. Ampliar y revisar individualmente:

- cualquier confianza OCR inferior a 85;
- títulos y primeras y últimas páginas de sección;
- bloques monoespaciados, código, tablas, diagramas, fórmulas y notas;
- caracteres parecidos (`0/O`, `1/l/I`, guiones, comillas y barras);
- páginas con columnas, rotación, manchas o texto manuscrito.

Para una página problemática, extraerla en otro directorio con `--pages`, probar otro `--psm` o más resolución y copiar solo el texto verificado.

### 10. Validar y entregar

Antes de quitar los marcadores, ejecutar:

```bash
python3 "<ruta-de-la-skill>/scripts/verify_conversion.py" \
  "<directorio-de-trabajo>" \
  "<borrador.tex>" \
  --require-page-markers \
  --compile
```

Con `--compile`, el recurso prueba LuaLaTeX, XeLaTeX y pdfLaTeX en ese orden y hace dos pasadas con cada uno; usar `--engine` para imponer uno concreto. Solo compila cuando no hay errores estructurales, de modo que primero hay que resolver estos. Corregir entornos, llaves, recursos, marcadores, cobertura anormal y errores de compilación.

Si la compilación falla por un paquete ausente o si el paso 2 quedó en estado `incomplete`, volver a ejecutar `check_latex_requirements.py` con el motor elegido, presentar su propuesta al usuario y esperar autorización. No instalar paquetes del sistema por cuenta propia. Cuando el usuario no autorice la instalación, ejecutar sin `--compile`, entregar el `.tex` e informar de que no pudo compilarse y de qué falta.

Después retirar los comentarios de procedencia del entregable, salvo que el usuario solicite trazabilidad, y validar de nuevo sin `--require-page-markers`. Entregar el `.tex` UTF-8 con el nombre calculado y sus recursos. El PDF compilado puede acompañarlo como comprobación, pero no sustituye al fuente. Informar con precisión de páginas o caracteres aún dudosos.

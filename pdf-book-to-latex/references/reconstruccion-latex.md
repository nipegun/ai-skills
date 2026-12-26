# Reconstrucción editorial en LaTeX

Consultar esta guía después de extraer todas las páginas y antes de convertir `raw.txt` en el documento final.

## Clase, motor e idioma

Antes de elegir el motor, comprobar cuáles están realmente disponibles con `scripts/check_latex_requirements.py`. Ese recurso compila la plantilla como prueba, de modo que distingue un motor instalado de uno utilizable, y propone los paquetes ausentes sin instalarlos. Si el libro necesita una vía concreta, comprobarla con `--engine` antes de escribir el preámbulo.


- Elegir `book` para un libro con partes o capítulos, `report` para una obra extensa sin necesidades tipográficas de libro y `article` cuando no haya capítulos.
- Preferir LuaLaTeX o XeLaTeX para alfabetos no latinos, combinación amplia de escrituras o fuentes OpenType. Usar pdfLaTeX solo si el texto y los paquetes son compatibles; en ese caso, comprobar antes que los caracteres no ASCII que aparezcan dentro del código tienen equivalencia en el `literate` de `listings`.
- Configurar el idioma confirmado con `babel` o `polyglossia`. No traducir el contenido para adaptarlo al idioma del documento.
- Mantener el preámbulo pequeño. Añadir un paquete únicamente cuando resuelva una necesidad observada y comprobar que está instalado con `kpsewhich <paquete>.sty` antes de usarlo. Un paquete ausente que no figure entre los requisitos de la skill también hay que proponerlo al usuario, nunca instalarlo sin autorización.

## Jerarquía, índice y paginación

1. Transcribir portada, créditos e índice impreso antes de decidir los niveles.
2. Copiar literalmente números, títulos y orden de partes, capítulos y secciones.
3. Mapear de manera estable a `\part`, `\chapter`, `\section`, `\subsection` y niveles sucesivos.
4. Confirmar cada entrada del índice en su página de apertura. No deducir su nivel solo por el tamaño producido por el OCR.
5. Reproducir el índice impreso, incluida su paginación original. Un `\tableofcontents` generado puede añadirse si se solicita, pero no reemplaza silenciosamente ese contenido.
6. Usar `\frontmatter`, `\mainmatter` y `\backmatter` cuando la clase y el original lo justifiquen. No forzar saltos de página ausentes solo para imitar accidentalmente el escaneo.

## Texto y caracteres reservados

Unir líneas visuales del mismo párrafo con un espacio. Conservar saltos entre párrafos, versos, firmas, epígrafes y contenido cuya disposición tenga significado. Escapar en la prosa:

| Original | LaTeX |
|---|---|
| `#` | `\#` |
| `$` | `\$` |
| `%` | `\%` |
| `&` | `\&` |
| `_` | `\_` |
| `{` y `}` | `\{` y `\}` |
| `~` | `\textasciitilde{}` |
| `^` | `\textasciicircum{}` |
| `\` | `\textbackslash{}` |

No aplicar esta sustitución dentro de `lstlisting`, `verbatim`, expresiones matemáticas ni comandos LaTeX ya construidos. Conservar guiones léxicos y operadores; deshacer solo los guiones tipográficos que partan una palabra entre líneas.

Usar `\emph{}` y comandos de peso únicamente cuando el énfasis sea inequívoco. Representar citas extensas con `quote` o `quotation`, notas con `\footnote{}` y listas con `itemize`, `enumerate` o `description`, manteniendo su numeración y anidación.

## Código y contenido monoespaciado

Tratar como código cualquier programa, listado, sesión de terminal, configuración o pseudocódigo cuya forma dependa de espacios y saltos.

1. Comparar cada línea con la imagen a resolución suficiente.
2. Conservar sangría, líneas vacías, etiquetas, comentarios, mayúsculas, puntuación y números de línea que pertenezcan al listado.
3. No corregir sintaxis ni modernizar instrucciones. Corregir únicamente errores introducidos por el OCR.
4. Usar `lstlisting` para listados configurables y `verbatim` cuando baste una reproducción literal. No escapar caracteres dentro de estos entornos.
5. Indicar un lenguaje en `lstlisting` solo si es seguro y está soportado; omitirlo para pseudocódigo o sintaxis desconocida.
6. Separar explicación, entrada, salida y código cuando el libro los diferencie.
7. Con pdfLaTeX, `listings` no interpreta UTF-8 por su cuenta: un solo carácter no ASCII dentro de un listado detiene la compilación con `Invalid UTF-8 byte sequence ... \lst@EC`. La plantilla ya trae en `literate` el repertorio latino occidental y la tipografía habitual; si el código del libro contiene otro carácter, añadir su equivalencia a esa lista o compilar con LuaLaTeX o XeLaTeX, que aceptan UTF-8 sin conversiones. No resolverlo eliminando el carácter del listado.

Ejemplo de forma:

```latex
\begin{lstlisting}[language={[Motorola68k]Assembler}]
LOOP:   MOVE.B  (A0)+,D0
        BNE     LOOP
\end{lstlisting}
```

Revisar especialmente `0/O`, `1/l/I`, `S/5`, `B/8`, comillas, dos puntos, punto y coma, guion, raya y barras.

## Tablas, figuras, fórmulas y notas

- Usar `tabular` o `tabularx` para tablas breves y `longtable` para tablas que crucen páginas. Verificar alineación, encabezados, celdas combinadas y notas.
- Conservar como imagen local una tabla o un diagrama cuya estructura no pueda reconstruirse sin pérdida. No inventar una interpretación.
- Guardar figuras con nombres estables, por ejemplo `recursos/figura-03-02.png`, y usar rutas relativas en `\includegraphics`.
- Mantener el pie original con `\caption{}` y una etiqueta interna estable solo si hace falta. No agregar descripciones como si fueran parte del libro.
- Transcribir fórmulas a LaTeX únicamente cuando todos los símbolos sean legibles. Verificar subíndices, superíndices, matrices, signos menos y letras griegas.
- Distinguir llamadas de notas, exponentes y referencias bibliográficas antes de elegir el comando.
- Mantener la secuencia de lectura en páginas multicolumna; no concatenar las líneas por su posición horizontal.

## Fidelidad y compilación

- Conservar grafías históricas, terminología, unidades y convenciones del original.
- No traducir, resumir, completar frases ni normalizar variantes.
- Marcar temporalmente dudas con `[ilegible]` o `[¿texto?]` y registrar la página PDF.
- Resolverlas mediante otra renderización, otro modo de segmentación o inspección manual. Si persisten, mantener una marca clara o una nota editorial acordada.
- Comprobar llaves, entornos y rutas de recursos antes de compilar.
- Tratar los errores de compilación y los avisos de referencias sin resolver como trabajo pendiente. Distinguirlos de avisos tipográficos tolerables, como cajas desbordadas que hayan sido inspeccionadas.
- Compilar desde el directorio del `.tex` para que las rutas relativas sean reproducibles.

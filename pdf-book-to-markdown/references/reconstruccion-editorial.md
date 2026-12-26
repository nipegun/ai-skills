# Reconstrucción editorial

Consultar esta guía después de extraer todas las páginas y antes de convertir `raw.md` en el documento final.

## Jerarquía e índice

1. Transcribir portada, créditos e índice antes de decidir los niveles de encabezado.
2. Copiar literalmente números, nombres y orden de partes, capítulos y secciones.
3. Elegir una correspondencia estable, por ejemplo: título del libro en nivel 1, partes en nivel 2, capítulos en nivel 3 y secciones en niveles sucesivos. Ajustarla si el libro muestra otra jerarquía.
4. Confirmar cada elemento del índice en su página de apertura. No deducir un nivel solo por el tamaño producido por el OCR.
5. Conservar la sangría del índice mediante listas anidadas. Mantener las páginas impresas si forman parte del índice original.
6. No añadir una sección al índice original ni renombrarla para que coincida con un ancla.

## Párrafos y elementos editoriales

- Unir líneas visuales de un mismo párrafo con un espacio. Mantener saltos entre párrafos, versos, direcciones, firmas, epígrafes y texto con valor espacial.
- Resolver palabras divididas al final de línea mirando la línea siguiente. Mantener guiones léxicos, signos menos y operadores.
- Eliminar encabezados corridos, pies editoriales y folios repetidos, pero conservar encabezados que anuncien una sección o información no repetida.
- Usar `*cursiva*` y `**negrita**` solo cuando el estilo sea evidente y semántico.
- Representar citas extensas con `>` y conservar su separación en párrafos.
- Representar notas al pie con `[^id]` y `[^id]: texto`. Mantener su llamada junto a la palabra correcta y evitar confundirla con exponentes.
- Preservar dedicatorias, advertencias, pies de figura, recuadros y leyendas aunque no aparezcan en el índice.

## Código y contenido monoespaciado

Tratar como código cualquier programa, listado, sesión de terminal, configuración o pseudocódigo cuya forma dependa de espacios y saltos.

1. Comparar cada línea con la imagen a resolución suficiente.
2. Conservar sangría, líneas vacías, etiquetas, comentarios, mayúsculas, puntuación y números de línea que sean parte del listado.
3. No corregir sintaxis ni modernizar instrucciones. Una errata impresa pertenece al original; un error introducido por OCR debe corregirse.
4. Usar una cerca de tres acentos graves y una etiqueta segura, como `asm`, `c`, `python` o `text`. Si el contenido contiene tres acentos graves consecutivos, usar una cerca exterior más larga.
5. Separar explicación, entrada, salida y código en bloques distintos cuando el libro los distinga.
6. No convertir un listado en tabla ni una tabla de opcodes en código si su estructura tabular aporta significado.

Ejemplo de forma, no de contenido:

````markdown
```asm
LOOP:   MOVE.B  (A0)+,D0
        BNE     LOOP
```
````

Revisar especialmente confusiones entre `0` y `O`, `1`, `l` e `I`, `S` y `5`, `B` y `8`, comillas, dos puntos, punto y coma, guion y raya.

## Listas, tablas, figuras y fórmulas

- Conservar numeración y anidación de listas. No transformar párrafos numerados en encabezados.
- Usar una tabla Markdown solo si las celdas son rectangulares, su orden es inequívoco y no hay combinaciones complejas.
- Usar HTML dentro del Markdown cuando una tabla necesite filas o columnas combinadas y el entorno de destino lo admita.
- Conservar como imagen local una tabla, diagrama o fórmula que no pueda transcribirse sin pérdida. Incluir pie y texto alternativo, sin inventar una interpretación.
- Transcribir fórmulas a LaTeX únicamente si todos los símbolos son legibles. Verificar subíndices, superíndices, signos menos y letras griegas.
- Mantener la secuencia de lectura de columnas. No concatenar primero todas las líneas horizontales de una página de dos columnas.

## Ilustraciones y recursos

Crear una carpeta de recursos junto al `.md` cuando haya material visual necesario. Usar nombres estables y ordenados, como `figura-03-02.png`, y enlaces relativos:

```markdown
![Diagrama de temporización descrito en el pie original](recursos/figura-03-02.png)
```

No incluir la página escaneada completa como sustituto silencioso de una transcripción. Si una página debe conservarse completa por su diseño, explicarlo en el texto de entrega.

## Fidelidad y dudas

- Conservar grafías históricas, terminología, unidades y convenciones del original.
- No traducir, resumir, completar frases ni normalizar variantes.
- Marcar temporalmente dudas con `[ilegible]` o `[¿texto?]` y registrar la página PDF.
- Resolverlas con otra renderización, otro modo de segmentación o inspección manual.
- Si una duda no se resuelve, mantener una marca clara o una nota editorial acordada con el usuario; nunca elegir en silencio.

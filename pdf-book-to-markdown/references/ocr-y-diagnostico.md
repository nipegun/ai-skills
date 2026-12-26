# OCR y diagnóstico

## Dependencias

El extractor utiliza Python 3 y herramientas de línea de comandos:

- `pdfinfo` y `pdftotext` para metadatos y texto incrustado;
- `pdftoppm` para rasterizar páginas;
- `tesseract` para OCR, TSV y hOCR.

Comprobarlas con `command -v`. No instalar paquetes ni modificar el sistema sin autorización.

## Detectar el tipo de PDF

- Texto digital: `pdffonts` enumera fuentes y `pdftotext` devuelve texto coherente en todas las muestras.
- Escaneo: no hay fuentes ni texto útil y `pdfimages -list` suele mostrar una imagen casi del tamaño de la página por cada página.
- Mixto: algunas páginas tienen texto correcto y otras están vacías, corruptas o son imágenes.
- OCR oculto defectuoso: existe mucho texto, pero contiene caracteres de sustitución, orden incorrecto o palabras sin relación con la imagen.

Usar `auto` para los dos últimos casos y `ocr` para un escaneo completo. Si el OCR oculto es largo pero defectuoso, forzar `ocr`.

## Idiomas

Seguir [idiomas-tesseract.md](idiomas-tesseract.md) para detectar los idiomas, confirmar las muestras y proponer modelos ausentes. Un modelo incorrecto puede producir texto plausible pero falso, especialmente en tildes, signos y palabras cortas.

## Resolución y segmentación

- Empezar con 300 ppp, que suele coincidir con libros escaneados.
- Probar 400 ppp para letra pequeña, manchas, superíndices o código; más resolución aumenta tiempo y espacio.
- `--psm 3`: página automática general, adecuada para prosa y diseños variados.
- `--psm 4`: columnas de texto.
- `--psm 6`: un bloque uniforme, útil para listados y regiones recortadas.
- `--psm 11`: texto disperso, rótulos y diagramas.

No elegir el resultado por cantidad de caracteres. Comparar orden, símbolos y estructura contra la imagen.

Para código, puede ser útil desactivar diccionarios en una ejecución separada:

```bash
--tesseract-config load_system_dawg=0 \
--tesseract-config load_freq_dawg=0
```

Esto evita algunas «correcciones» de identificadores, pero obliga a una revisión visual más estricta.

## Rotación, inclinación y columnas

`pdftoppm` aplica la rotación declarada por el PDF, pero no siempre corrige una imagen que fue escaneada de lado. Si la imagen renderizada está girada:

1. identificar el ángulo mediante inspección u OSD de Tesseract;
2. crear una copia de trabajo rotada, nunca modificar el PDF original;
3. ejecutar OCR sobre esa copia;
4. registrar la corrección en el directorio de trabajo.

Para una página multicolumna, comprobar que el OCR no alterne líneas entre columnas. Probar `--psm 4`; si persiste, dividir una copia de la imagen por columnas y transcribirlas en orden.

## Confianza y reintentos

La confianza media de Tesseract sirve para priorizar revisión, no para certificar exactitud. Revisar siempre:

- confianza inferior a 85;
- texto muy corto en una página no vacía;
- caracteres de sustitución o secuencias incoherentes;
- código, tablas, fórmulas, pies pequeños y páginas manchadas;
- cambios bruscos de cantidad de texto entre páginas similares.

Reintentar páginas problemáticas en un directorio separado:

```bash
python3 "<ruta-de-la-skill>/scripts/extract_pdf.py" \
  "<entrada.pdf>" \
  --workdir "<reintento>" \
  --mode ocr \
  --ocr-lang eng \
  --pages 145-148 \
  --dpi 400 \
  --psm 6
```

Comparar el `.txt`, el TSV, el hOCR y la imagen. Integrar en el borrador únicamente las correcciones verificadas.

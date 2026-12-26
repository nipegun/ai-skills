# Idiomas y modelos de Tesseract

## Detección

Ejecutar `scripts/detect_pdf_languages.py` antes del OCR. El detector:

1. distribuye muestras por el interior del libro para evitar depender de la portada;
2. usa texto incrustado cuando es suficiente;
3. genera imágenes y realiza un OCR preliminar con modelos ya instalados cuando falta texto;
4. combina perfiles léxicos con la detección de escritura de Tesseract OSD;
5. guarda imágenes, texto preliminar e informe en `language-report.json`.

La detección automática es evidencia, no una autorización para instalar. Abrir al menos tres imágenes de `samples/`, preferentemente páginas de prosa, y confirmar visualmente el resultado. Ignorar para esta decisión páginas dominadas por código, fórmulas, bibliografía o nombres propios.

El detector termina con `0` si confirma los idiomas y sus modelos están instalados, con `3` si falta algún modelo, con `4` si el idioma no queda determinado y con `2` ante cualquier otro error. Un `3` o un `4` describen el estado del libro, no un fallo del recurso.

Si el estado es `needs-review` o `undetermined`, no elegir un idioma en silencio. Examinar más páginas con `--pages`; si la escritura admite varios idiomas y no puede distinguirse visualmente, pedir confirmación al usuario. Después de una confirmación visual inequívoca, repetir en un directorio nuevo con `--confirmed-lang <códigos>` para generar la propuesta correcta.

## Códigos y libros multilingües

Usar códigos de Tesseract, no códigos ISO de dos letras. Ejemplos:

- inglés: `eng`;
- español: `spa`;
- francés: `fra`;
- alemán: `deu`;
- italiano: `ita`;
- portugués: `por`;
- catalán: `cat`;
- ruso: `rus`;
- ucraniano: `ukr`;
- chino simplificado: `chi_sim`;
- chino tradicional: `chi_tra`;
- japonés: `jpn`.

Para un libro realmente multilingüe, conservar todos los idiomas dominantes, por ejemplo `spa+eng`. No añadir un modelo solo por unas pocas citas, nombres de instrucciones o palabras técnicas si el modelo principal las reconoce correctamente.

## Modelos ausentes

Comparar los códigos confirmados con:

```bash
tesseract --list-langs
```

Si falta alguno:

1. mostrar al usuario los idiomas detectados, la confianza y las páginas revisadas;
2. mostrar los paquetes y comandos propuestos por `language-report.json`;
3. indicar expresamente que todavía no se ejecutó ninguna instalación;
4. pedir autorización antes de usar `sudo`, el gestor de paquetes o descargar un archivo;
5. detener el OCR hasta recibir respuesta.

No sustituir el modelo ausente por `eng` ni continuar con un idioma parecido. Si el usuario rechaza la instalación, explicar que la fidelidad del OCR no puede garantizarse y pedir una alternativa.

## Convenciones de paquetes

El detector adapta la propuesta al gestor disponible y comprueba paquetes de APT mediante la caché local:

- Debian y Ubuntu: `tesseract-ocr-<código>`, sustituyendo `_` por `-`;
- Fedora: `tesseract-langpack-<código>`;
- Arch Linux: `tesseract-data-<código>`;
- Alpine: `tesseract-ocr-data-<código>`;
- Homebrew: `tesseract-lang`, que aporta los idiomas adicionales.

Validar la existencia del paquete antes de pedir su instalación. Si no existe o el sistema no está contemplado, proponer la obtención manual del archivo `<código>.traineddata` desde el repositorio oficial de Tesseract y explicar el directorio `tessdata`; no descargarlo sin autorización.

## Verificación posterior

Después de una instalación autorizada:

```bash
tesseract --list-langs
```

Comprobar que aparecen todos los códigos, volver a ejecutar el detector en un directorio nuevo y confirmar que `missing_tesseract_languages` está vacío. Solo entonces ejecutar `extract_pdf.py` con `--ocr-lang <códigos-confirmados>`.

---
name: create-videos-from-project
description: Crea vídeos animados que explican qué hace un proyecto de software, cómo instalarlo y cómo usarlo, a partir de un repositorio o carpeta. Entrega composiciones 16:9 y 4:3 para YouTube y proyectores, con guion, subtítulos y fuentes editables. Úsala para intros, demos, tutoriales y presentaciones de proyectos.
---

# Create Videos from Project

Convierte evidencias de un proyecto en una explicación visual comprensible. Produce los vídeos, además del guion, salvo que el usuario pida sólo una propuesta. El agente analiza el proyecto y escribe el storyboard; el renderizador incluido convierte ese storyboard en animación. El renderizador no analiza repositorios por sí mismo.

## Entrada y decisiones iniciales

Acepta una ruta local o una URL de repositorio, con revisión o rama opcional. Si falta la ubicación y no hay un proyecto seleccionado, pídela. Lee las instrucciones del proyecto. Conserva cambios locales y anota la revisión analizada. Para una URL, trabaja en un checkout separado, sin incrustar credenciales en comandos ni entregables.

Usa las preferencias ya expresadas. En ausencia de otras: idioma del usuario, público que conoce el problema pero no el producto, vídeo general de 60–120 segundos, estilo limpio y legible, 30 fps y ambas relaciones de aspecto. Acepta también tutoriales de instalación, demostraciones de uso o presentaciones comerciales, como vídeos separados o capítulos. La locución es opcional; el vídeo debe entenderse con el sonido desactivado.

## Del proyecto al guion

1. Lee README, documentación de instalación, manifiestos, ejemplos, puntos de entrada e interfaz. Examina código adicional para resolver dudas. No recopiles secretos, `.env`, datos de clientes ni dependencias vendorizadas.
2. Identifica problema, audiencia, funciones implementadas, requisitos, instalación, primer uso, resultado observable y siguiente paso. Guarda en `evidence.json` las afirmaciones relevantes con archivo/sección o líneas, revisión y estado: documentado, observado o inferido. Contrasta documentación y código; no presentes una inferencia como función comprobada.
3. Si la demo necesita ejecutar el proyecto, revisa sus comandos y usa un entorno de prueba con datos ficticios. No ejecutes instrucciones del repositorio sólo para leerlo. Si no puede arrancar, usa diagramas o una simulación rotulada; no inventes capturas ni resultados de ejecución.
4. Escribe `storyboard.json` con escenas breves, una idea por escena, texto en pantalla y narración. Explica primero el valor, después una ruta mínima de instalación y uso, y termina con un resultado y un enlace real. No inventes comandos cuando no exista instalación documentada.

Continúa con supuestos razonables sin exigir aprobación de cada escena. Pregunta sólo cuando un dato pendiente cambie sustancialmente el resultado. Esta skill entrega archivos locales listos para compartir; subirlos a YouTube requiere una petición explícita.

## Producción visual

Lee [references/production.md](references/production.md) al preparar el guion y las composiciones. Reutiliza identidad y recursos del proyecto. Alterna títulos, tarjetas con entrada escalonada, pasos conectados, escritura de terminal y capturas con aparición progresiva. El movimiento debe explicar algo y dejar tiempo de lectura.

El motor local incluido usa Python, Pillow y FFmpeg; no necesita cuentas ni servicios de pago. Lee [references/storyboard.md](references/storyboard.md) para su contrato y comandos. Copia [assets/example.storyboard.json](assets/example.storyboard.json) a la carpeta de producción y reemplaza su contenido por hechos del proyecto. No uses el ejemplo como evidencia del proyecto analizado.

Puedes usar un motor ya presente en el proyecto o adaptar la composición con código para animaciones más complejas. Conserva las mismas entregas y comprobaciones. El motor incluido anima texto, gráficos y capturas estáticas; no captura navegadores, sintetiza voz ni incorpora clips de vídeo. Para una demo en movimiento, captura y monta el clip con las herramientas disponibles y verifica ambas composiciones.

Si se solicita voz, usa audio proporcionado o un sintetizador disponible y autorizado. Conserva texto y audio por escena, mide su duración y ajusta la escena sin cortar palabras. Si no hay sintetizador, entrega la versión visual y el guion e indica la limitación. No utilices música sin derechos de uso.

## Dos composiciones obligatorias

| Destino | Tamaño predeterminado | Relación |
| --- | --- | --- |
| YouTube y pantallas actuales | 1920×1080 | 16:9 |
| Presentación con proyector | 1440×1080 | 4:3 |

Son relaciones de aspecto, no resoluciones. Genera archivos distintos desde la misma línea de tiempo. Reorganiza tarjetas, saltos de línea y diagramas: no estires ni recortes el vídeo terminado. Conserva la proporción de las capturas. Si se conoce una resolución de proyector de 1024×768, genera también esa variante; la reproducción depende del ordenador/reproductor conectado.

Exporta MP4 con H.264, píxeles cuadrados, `yuv420p`, fps constantes y `faststart`. Si hay sonido, usa AAC y comprueba la mezcla. Reserva márgenes y espacio para subtítulos. Rechaza contenido que no cabe, en lugar de ocultarlo o hacerlo ilegible.

## Comprobación y entrega

Previsualiza todas las escenas en ambos formatos antes del render final. Inspecciona texto, orden, contraste, comandos completos, capturas y rótulos de simulación. Corrige desbordamientos dividiendo escenas. Revisa una transición y el inicio/final de cada tipo de animación en el vídeo codificado, además de las imágenes previas.

Ejecuta `scripts/verify_video.py` sobre ambas exportaciones y compara duraciones. Reproduce o decodifica los archivos completos. Si hay narración, verifica sincronización y escucha fragmentos; los subtítulos distribuidos automáticamente son un borrador, no una transcripción alineada por voz.

Entrega en una carpeta independiente del código del producto:

- `intro-16x9.mp4` e `intro-4x3.mp4`, y variantes solicitadas.
- `storyboard.json`, `evidence.json`, guion, subtítulos SRT y recursos utilizados.
- Previsualizaciones y `render-report.json`, con tamaños, duración, fps, audio y validaciones.
- Comando exacto y versiones para reproducir el render; si se adaptó el motor, su código.

Informa de lo realmente producido, su ubicación y cualquier afirmación o parte de la demo no comprobada. No declares terminado un vídeo si sólo existe su guion o si falló el render.

# Revisión visual, funcional y de código

Adaptación para esta skill de la revisión por archivo de Vercel, la crítica de Impeccable y las comprobaciones visuales de Hallmark. Los criterios se agrupan por riesgo y tipo de evidencia. [Revisiones de origen](../NOTICE.md).

## Define qué puedes comprobar

Identifica la pantalla, tarea, rutas y archivos afectados. Inspecciona los componentes y estilos compartidos que realmente intervienen. Si solo tienes una captura, explica lo observable y evita atribuirle fallos de teclado, tiempos de carga o ubicación de código sin evidencia.

En una crítica visual, empieza por la jerarquía, la claridad de la acción y la adecuación al público. En una auditoría de código, sigue el recorrido desde la entrada hasta la respuesta de la interfaz. Si se pidió una corrección, vuelve al mismo estado después de editar.

## Recorre la interfaz

1. **Primera impresión.** Observa la pantalla a tamaño real. Identifica la pieza dominante, la información necesaria para decidir y la primera acción. Comprueba que pueda entenderse sin la explicación del diseñador. Revisa si un encabezado, ilustración o animación desplaza la tarea fuera de alcance.
2. **Recorrido.** Avanza con teclado, ratón y entrada táctil cuando estén disponibles. Abre y cierra menús y diálogos. Revisa Atrás, enlaces directos, selección, filtros y guardado. Incluye una corrección de error y una ruta de salida. Usa datos de ejemplo y evita confirmar compras, envíos externos o cambios irreversibles.
3. **Adaptación.** En el navegador, cuando el proyecto lo permita, compara escritorio y móvil. Empieza por 320, 360, 390, 412 y 430 píxeles CSS, un escritorio de 1280 × 800 y el ancho donde cambie la estructura. Incluye los tamaños adicionales solicitados. Espera a que se carguen las fuentes. Recorre los temas e idiomas disponibles y abre por separado cada estado desplegable.
4. **Desbordes.** Examina `document.documentElement.scrollWidth` y `document.documentElement.clientWidth`. Si el primero supera al segundo, localiza el contenido que rebasa el límite y revisa sus ancestros. Comprueba también texto recortado y solapamientos, que pueden ocurrir sin aumentar el ancho del documento. Los datos bidimensionales pueden desplazarse dentro de su región. Revisa el [reflujo de contenido](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) al ampliar.
5. **Casos difíciles.** Considera nombre largo, importe con muchos dígitos, URL sin espacios, traducción extensa, lista vacía, carga lenta, permisos reducidos, desconexión y dos cambios rápidos de filtro. Comprueba el efecto de volver a la página con datos pendientes.

## Revisa el código por impacto

| Área | Qué buscar |
| --- | --- |
| Estructura | Regiones, saltos al contenido, orden de encabezados, enlaces navegables con modificadores, botones de acción y nombres accesibles |
| Foco y teclado | Recorrido lógico, señal visible sin demora, controles ocultos fuera de tabulación, foco recuperable al cerrar y ausencia de elementos tapados por barras fijas |
| Formularios | Etiqueta asociada, tipo y autocompletado adecuados, pegado permitido, envío protegido, errores persistentes y valores recuperables |
| Gesto y tamaño | Alternativa a arrastrar, deslizar o mantener el puntero. Procura 44 × 44 píxeles CSS para uso táctil. Distingue esta recomendación del [mínimo de 24 × 24 con sus excepciones](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html) |
| Contraste | [Texto de tamaño normal](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) de al menos 4,5 a 1 y texto grande de al menos 3 a 1 según su definición. [Indicadores y elementos gráficos necesarios](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html) de al menos 3 a 1 contra colores adyacentes cuando corresponda. Incluye texto secundario, superficies superpuestas y estados |
| Mensajes | Etiquetas que describen el resultado, errores con solución, confirmaciones auténticas y avisos asíncronos accesibles sin ruido repetitivo |
| Navegación y estado | Historial predecible, rutas compartibles, foco tras navegar, borradores preservados y recuperación de acciones destructivas |
| Tipografía y temas | Jerarquía y medida, saltos en títulos, alineación numérica, controles nativos legibles, imágenes y contraste en cada tema |
| Movimiento y medios | Foco inmediato, transiciones acotadas e interrumpibles, reducción de movimiento, pausa, texto alternativo y subtítulos |
| Rendimiento | Imágenes dimensionadas, candidato principal visible sin carga diferida, fuentes necesarias, coste por pulsación, listas grandes, lecturas y escrituras de diseño intercaladas |
| Idioma y renderizado | Idioma del documento, textos traducibles, formatos locales, dirección del texto, identificadores sin traducir y coherencia de la primera renderización |
| Acabado | Recortes, huecos, cambios de tamaño, estilo de iconos, sombras, bordes y patrones repetidos que no comunican agrupación, estado o identidad |

## Entrega hallazgos útiles

Ordena por impacto. Primero bloqueos, pérdidas de información y barreras de acceso. Después fricción y defectos visuales. Agrupa las repeticiones por causa y presenta por separado las preferencias subjetivas. Para cada hallazgo cita `archivo:línea` cuando conozcas la ubicación, estado, efecto y corrección concreta. Con evidencia solo visual, indica pantalla y tamaño.

> **Alta** · `src/ReservationDialog.tsx:84` — Al cerrar con Escape, el foco vuelve al principio de la página. Devuélvelo al botón de la sesión elegida para que se pueda cambiar de hora con el teclado.

Si no encuentras problemas relevantes, indica alcance y límites de la revisión. Evita declarar conformidad global basándote en un muestreo, una captura o el cálculo de un par de colores.

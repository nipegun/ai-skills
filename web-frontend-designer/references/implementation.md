# Patrones de implementación

Guía integrada para web. Adapta los patrones a los componentes existentes y consulta únicamente las secciones que intervengan en el cambio.

## Distribución y tipografía

Empieza por el orden del documento que necesita alguien al leer con el teclado o en un teléfono. Usa restricciones del contenido para decidir cuándo se apilan las columnas. Una barra secundaria puede pasar a un panel plegable. Si la selección de una fila abre un detalle, conserva la posición de la lista al regresar.

En HTML incluye `<meta name="viewport" content="width=device-width, initial-scale=1.0">` y permite ampliar el contenido. Para una cuadrícula de elementos que comparten estructura, este patrón permite encoger una columna por debajo de su tamaño ideal.

```css
.collection {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 17rem), 1fr));
  gap: var(--wf-space-6);
}

.collection > *,
.toolbar > * {
  min-inline-size: 0;
  overflow-wrap: anywhere;
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--wf-space-3);
}

.article-body {
  max-inline-size: 68ch;
  font-size: var(--wf-text-body);
  line-height: var(--wf-leading-body);
}

.table-region {
  max-inline-size: 100%;
  overflow-x: auto;
}

.table-region .amount {
  text-align: end;
  font-variant-numeric: tabular-nums;
}
```

Ajusta los ancestros flex o grid con `min-inline-size: 0` y las columnas flexibles con `minmax(0, 1fr)`. Mantén las cadenas largas legibles. Si abreviar resulta imprescindible, ofrece el valor completo también por teclado y en pantallas táctiles. Corrige el elemento que causa el desborde sin enmascararlo en la raíz.

Usa propiedades lógicas si cambia la dirección del texto. Cuida los márgenes de zonas seguras, el teclado virtual y las barras persistentes. Ajusta `scroll-padding-block-start` o `scroll-margin-block-start` para dejar visibles anclas y foco. En componentes reutilizables, considera consultas de contenedor cuando el espacio disponible dependa de la columna.

## Componentes y estados

| Transición | Conducta observable |
| --- | --- |
| Reposo, puntero, foco y pulsación | Señal clara con cada método de entrada. El foco aparece de inmediato. El puntero nunca es el único acceso |
| Selección, expansión y desactivación | Muestra la decisión también con forma o texto. Usa el estado nativo o el atributo ARIA adecuado. Si una opción está bloqueada, explica el motivo donde pueda leerse |
| Espera y actualización | Conserva las dimensiones del control y los datos útiles anteriores. Evita envíos duplicados y respuestas tardías que sobrescriban una elección posterior |
| Éxito | Refleja el resultado confirmado. Si el cambio ocurre fuera del foco, anúncialo sin interrumpir innecesariamente |
| Error y recuperación | Preserva los valores recuperables. Mantén el problema junto al elemento afectado y ofrece una vía concreta para continuar |
| Ausencia de datos o permisos | Diferencia el primer uso, filtros sin resultados y acceso restringido. No ofrezcas acciones imposibles |

Prefiere `button` para acciones, enlaces reales para destinos y controles nativos para formularios. Da un nombre accesible a cada control de solo icono. Usa una familia de iconos coherente con la interfaz y oculta los elementos puramente decorativos de la lectura asistida.

### Formularios y diálogos

- Vincula cada campo con una etiqueta visible. Añade `name`, tipo, `inputmode` y `autocomplete` según el dato. Conserva el pegado, el autocompletado y la composición de caracteres. Acepta nombres con espacios, tildes y apóstrofos.
- Evita señalar como incorrecto un campo intacto. Al enviar, identifica los errores y dirige el foco al resumen enlazado o al primer campo inválido. Vincula cada mensaje mediante `aria-describedby` y actualiza `aria-invalid` al corregirlo. Evita anunciar el mismo mensaje dos veces.
- Para un cambio reversible, ofrece deshacer cuando sea viable. Para una eliminación irreversible, identifica el objeto y la consecuencia antes de confirmar. Protege las modificaciones pendientes hasta guardar o descartarlas de forma deliberada.
- Abre un diálogo modal con `showModal()` o con el componente accesible del proyecto. Proporciona un título, un cierre visible y un foco inicial sensato. Mantén el recorrido de tabulación dentro, permite Escape y devuelve el foco al activador o al siguiente destino lógico. Evita que el contenido de fondo se desplace mientras está bloqueado.

### Tablas, gráficos y navegación

Conserva el contexto de filtros, pestañas y paginación en la URL cuando sea útil compartirlo o usar Atrás. Mantén fuera de la URL secretos y datos sensibles. Al ordenar una tabla, usa un botón en la cabecera y `aria-sort` en la columna ordenada. Separa un cero de un dato desconocido.

Escoge el gráfico por la pregunta. Una línea muestra evolución, barras con un origen coherente comparan magnitudes y una dispersión permite observar relaciones. Etiqueta unidades y periodo. Combina color con otra señal y da acceso a los valores mediante resumen, tabla o equivalente. Para conjuntos extensos, decide entre paginación, agregación o virtualización según el coste medido y conserva el acceso por teclado.

## Recursos, temas y movimiento

- Reserva el espacio de imágenes y vídeos con dimensiones o proporciones. Ajusta `srcset`, `sizes` y el recorte al diseño. Prioriza el recurso principal visible y difiere los que estén fuera de la primera vista. Describe imágenes informativas y usa `alt=""` en las decorativas.
- Conserva una fuente alternativa útil. Carga solo pesos, alfabetos y recursos que se usan. Comprueba que la fuente final mantenga legibles los títulos largos y las cifras. Respeta las restricciones de alojamiento y privacidad del proyecto.
- Usa roles semánticos para ambos temas si existen. Ajusta `color-scheme`, controles nativos y color de fondo desde el primer renderizado. Evita perder la preferencia del usuario al recargar o cambiar de vista.
- Define las propiedades que cambian. Para movimientos frecuentes, prioriza `transform` y `opacity`, admite interrupciones y conserva un estado final visible cuando se desactive la animación. Con `prefers-reduced-motion: reduce`, elimina desplazamientos prescindibles y evita bucles decorativos. Permite pausar contenido en movimiento y proporciona subtítulos cuando corresponda.
- Para aplicaciones con renderizado en servidor, alinea el primer contenido en cliente y servidor. Usa la configuración regional del proyecto para fechas, cantidades y divisas. En búsquedas y filtros, cancela solicitudes obsoletas o descarta respuestas que ya no correspondan.

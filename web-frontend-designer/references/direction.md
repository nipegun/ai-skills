# Dirección de arte para una interfaz web

Adaptación de los enfoques de Anthropic, Impeccable y Hallmark. Se han unificado los criterios de composición, contenido y revisión. Véase [NOTICE.md](../NOTICE.md).

## Encuentra una idea que cambie la estructura

Antes de elegir una paleta, identifica el objeto que distingue al proyecto. Puede ser un inventario, una fecha disponible, un mapa, la textura de un material o un ejemplo ejecutable. Determina qué parte podrá ver o manipular una persona en la primera pantalla.

Si hay margen para explorar, compara dos esquemas breves usando el mismo contenido real. Cambia la posición del objeto, la relación con el texto o la primera acción. Para decidir, responde cuál permite comprender o hacer antes lo que importa y cuál sobrevive mejor en un móvil. Solo presenta varias opciones cuando le sirva al usuario.

| El visitante quiere… | Composición posible | En una pantalla estrecha |
| --- | --- | --- |
| Elegir una función de teatro | Cartel con la obra en curso, fechas alineadas por día y acceso a las sesiones | Mantén fecha, hora y elección de sesión juntas. El cartel puede recortarse |
| Corregir faltantes de un almacén | Lista ordenada por urgencia con detalle y acción sobre el artículo seleccionado | Da una ruta propia al detalle y conserva filtros, selección y posición al volver |
| Consultar una colección | Índice por periodo junto a la pieza y su ficha de procedencia | Coloca la obra antes de la ficha. Deja disponible el salto al índice |
| Probar una herramienta de audio | Fragmento reproducible, forma de onda y cambio audible entre dos ajustes | Ofrece reproducción explícita y controles táctiles. Muestra también el ajuste activo por escrito |
| Comprender una API | Pregunta concreta junto a un ejemplo mínimo y su resultado | Alterna explicación y ejemplo en orden de lectura. Desplaza el código dentro de su bloque |

La misma organización puede tener un escaparate y un panel interno. Comparte identidad y componentes. Ajusta la densidad, el tamaño del titular y el ritmo al trabajo de cada pantalla.

## Convierte la idea en decisiones

- **Jerarquía.** Define qué se reconoce primero, qué se compara después y dónde empieza la acción. Alinea elementos relacionados. Usa espacio, peso y contraste antes de añadir otro contenedor. Reserva la numeración para secuencias reales y las tarjetas para unidades que tengan sentido por separado.
- **Tipografía.** Examina un titular real, una etiqueta larga, una cifra y los caracteres de los idiomas del proyecto. Decide si una sola familia con pesos distintos basta. Si combinas dos, asigna una función a cada una. En lectura, empieza con una medida de 55 a 75 caracteres y ajusta la interlínea según la fuente. En tablas alinea cantidades y usa cifras tabulares.
- **Color.** Extrae la identidad de recursos y estilos comprobables. Asigna pares de fondo y texto, acento y texto de acción, foco, selección y estados semánticos. Si el color de marca resulta difícil de leer, úsalo como superficie con texto adecuado o conserva el color en elementos gráficos. En oscuro, vuelve a decidir los niveles de superficie, los bordes y el contraste de la información secundaria.
- **Imagen.** Elige el encuadre por el mensaje. Mantén el sujeto fuera de las zonas de texto y comprueba el recorte más estrecho. Si el producto ya existe, muéstralo en un estado significativo. Para una foto imprescindible que falta, usa una alternativa permitida y explica cuándo es provisional. Si solo hay texto o datos, diseña a partir de ellos.
- **Movimiento.** Decide qué relación espacial o cambio de estado debe explicar. Una expansión puede mantener la referencia a la fila original. Una confirmación puede reemplazar el estado de guardado sin desplazar el contenido. Mantén el acceso al contenido sin esperar a una animación.

## Escribe el recorrido completo

Usa el mismo verbo y objeto antes y después de la acción. Para una reserva, «Elegir hora», «Confirmar reserva» y «Reserva confirmada» describen cambios distintos. Si la hora deja de estar disponible, conserva el día elegido y muestra otras horas reales. Un mensaje como «Esa hora acaba de ocuparse. Elige otra para el mismo día» indica cómo continuar.

Distingue la primera visita, una búsqueda sin coincidencias y un fallo de carga. Las acciones «Añadir el primer artículo», «Quitar filtros» y «Reintentar» corresponden a causas diferentes. Suprime promesas imprecisas, títulos que repiten la navegación y explicaciones del proceso de diseño dentro de la interfaz.

## Cuando la petición es subjetiva

| Petición | Cambio que merece probarse | Qué preservar |
| --- | --- | --- |
| «Dale personalidad» | Cambia la proporción del elemento principal o incorpora una interacción propia del producto | Lectura, navegación y marca |
| «Está recargada» | Quita marcos redundantes, agrupa acciones secundarias y reduce competidores del contenido principal | Visibilidad de acciones frecuentes y estados críticos |
| «Cuesta usarla» | Recorre una tarea desde el comienzo y elimina una decisión innecesaria o una pérdida de contexto | Datos ya introducidos, recuperación y control del usuario |
| «Que quede más pulida» | Corrige desalineaciones ópticas, saltos al cargar, pesos, recortes y estados incoherentes | Concepto y alcance existentes |

Sube y baja el nivel de zoom. De lejos debe entenderse la jerarquía. De cerca deben coincidir líneas de base, bordes y estados. Revisa también una vista interior, la última sección y el resultado de la acción principal.

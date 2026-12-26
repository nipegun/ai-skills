---
name: web-frontend-designer
description: "Diseña, implementa, rediseña y revisa interfaces web. Úsala para crear páginas de aterrizaje, tiendas, portfolios, paneles, formularios, flujos y componentes, convertir una captura o un diseño en frontend, definir un sistema visual o mejorar una UI existente. Cubre dirección de arte, tipografía, paletas, variables CSS, contenido, gráficos, interacción, accesibilidad, adaptación a móviles y auditoría visual o de código. También para peticiones como «haz que parezca menos genérica», «mejora la UX», «diseña la web», «frontend design» o «review my UI». Excluye trabajo exclusivamente de backend, aplicaciones nativas y diseño gráfico sin interfaz web."
---

# Web Frontend Designer

Trabaja en el idioma del usuario. Mantén el idioma, las convenciones y la tecnología de la interfaz de destino. Las rutas de esta guía son relativas a la carpeta que contiene este archivo.

## Delimita el encargo

- **Creación o rediseño.** Inspecciona la ruta, pantallas vecinas, sistema de diseño, estilos, recursos disponibles y punto de entrada. Identifica quién llega, qué necesita hacer y qué material real lo demuestra. Si se pide código, entrega el flujo funcionando. Si se pide una propuesta, muestra la composición, el contenido y las decisiones aplicables.
- **Cambio puntual.** Conserva contratos, datos, rutas, permisos, textos aprobados y componentes compartidos. Resuelve el problema en el nivel donde se origina. Cambiar la densidad de una tabla no requiere renovar la marca.
- **Referencia visual.** Mide proporciones, jerarquía, recortes, alineaciones y estados antes de implementar. Respeta las decisiones explícitas del usuario. Deduce las vistas que falten a partir del contenido.
- **Crítica o auditoría.** Lee [la guía de revisión](references/review.md). Cuando solo se pide revisar, entrega hallazgos sin editar archivos.

Pregunta únicamente si falta un dato que cambiaría sustancialmente el resultado y no puedes deducirlo. Distingue los ejemplos ficticios de los hechos. Nunca inventes clientes, cifras de uso, reseñas, premios, descuentos ni disponibilidad.

## Diseña alrededor de la tarea

Elige el modo de cada pantalla. Una misma aplicación puede combinar varios.

| Modo | Intención | Qué debe destacar |
| --- | --- | --- |
| `operate` | Trabajar, editar, comparar, comprar | Objeto de trabajo, estado y acción siguiente |
| `read` | Entender, localizar, consultar | Pregunta, respuesta y orientación dentro del documento |
| `persuade` | Evaluar una oferta o tomar una decisión | Propuesta concreta, evidencia y primer paso útil |
| `experience` | Explorar una obra, una demostración o un relato | La propia pieza y cómo recorrerla o salir |

Cuando haya libertad visual, consulta [dirección de arte](references/direction.md). Compara composiciones que cambien el orden, la escala o la interacción. Elige una por su relación con el contenido. Si puedes sustituir el nombre por el de otro negocio sin tocar nada más, revisa la idea central.

Para explorar opciones, usa el [catálogo local](references/catalog.md). Desde esta carpeta, por ejemplo, `python3 -B scripts/designer.py brief "museum collection archive" --mode read` propone perfiles y temas. Usa `search` para decisiones concretas, `tokens` para obtener CSS y `contrast` para comparar colores. Si el proyecto ya resuelve la decisión, reutiliza esa solución. Las sugerencias del catálogo son opcionales.

## Implementa y revisa

1. Trabaja primero en la vista que permite realizar la acción principal. Usa contenido representativo desde el inicio. Integra navegación y controles reales. Identifica cualquier simulación necesaria si falta un servicio.
2. Aplica [los patrones de implementación](references/implementation.md) que correspondan a la tarea. Define los estilos por función, incluidos foco, selección, error y carga. Mantén estable la interfaz con datos largos, vacíos o tardíos.
3. Revisa el resultado según [la guía de revisión](references/review.md) y las reglas del proyecto destino. Si se permite y hay navegador, inspecciona el resultado renderizado en escritorio y móvil, recorre la tarea y corrige los problemas observados dentro del alcance.
4. Entrega el resultado y explica brevemente la decisión que más afecta al uso. Distingue lo comprobado de lo pendiente. En una auditoría, empieza por el problema de mayor impacto y su ubicación.

La skill funciona sin instalar las cinco herramientas originales. [Procedencia, adaptaciones y licencias](NOTICE.md).

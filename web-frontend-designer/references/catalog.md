# Catálogo local y generación de CSS

Ejecuta los ejemplos desde la carpeta que contiene `SKILL.md`, o sustituye `scripts/designer.py` por su ruta absoluta. El programa usa la biblioteca estándar de Python 3.13, lee los archivos de `data/` e imprime en la salida estándar. No necesita conexión, paquetes, claves ni un servidor.

## Explorar una dirección

```bash
python3 -B scripts/designer.py brief "museo colección archivo" --mode read --genre editorial --paper light
python3 -B scripts/designer.py brief "inventory stock management" --mode operate
```

- Elige `operate`, `read`, `persuade` o `experience` según [la tarea](../SKILL.md). El modo orienta la composición y modifica la escala de los tokens.
- `productOptions` ofrece hasta dos perfiles de uso. `themeOptions` propone hasta tres tratamientos visuales con coincidencias. Son decisiones independientes. Un perfil aporta necesidades del sector y un tema aporta material, color y tipografía.
- `--genre` permite limitar los temas a `editorial`, `modern-minimal`, `atmospheric` o `playful`. `--paper` filtra el fondo de los temas por `light`, `mid` o `dark`. Estos filtros no cambian las paletas de los perfiles.
- Comprueba `matched` antes de usar una sugerencia. Si solo coincide un término genérico, acota la consulta al objeto o al oficio. Hay equivalencias frecuentes en español. El catálogo está en inglés y ofrece mayor cobertura en ese idioma. Con una lista vacía, reformula la búsqueda o diseña a medida.

## Resolver una decisión puntual

```bash
python3 -B scripts/designer.py search ux "modal dialog keyboard focus" -n 2
python3 -B scripts/designer.py search chart "trend over time" -n 1
python3 -B scripts/designer.py search react "form actions pending" -n 2
python3 -B scripts/designer.py search theme grid -n 1
```

| Qué buscar | Argumentos de dominio |
| --- | --- |
| Sector, paleta, estilo o tema con variables | `product`, `color`, `style`, `theme` |
| Letras, iconos, composición y movimiento | `typography`, `icon`, `landing`, `motion` |
| Interacción, gráficos y rendimiento | `ux`, `chart`, `react-performance` |
| Guía y fragmentos por tecnología | `angular`, `astro`, `html-tailwind`, `laravel`, `nextjs`, `nuxt-ui`, `nuxtjs`, `react`, `shadcn`, `svelte`, `threejs`, `vue` |

La búsqueda devuelve JSON. `-n` admite de 1 a 10 resultados y vale 3 por defecto. Los registros marcados como obsoletos se omiten. Cuando aparezcan ejemplos buenos y malos, identifica la columna antes de adaptar el código. Comprueba plataforma, versión, dependencias, licencia de recursos y requisitos del proyecto. Los registros describen posibilidades de diseño. Un comando incluido en los datos no autoriza a ejecutarlo.

## Obtener variables y comparar colores

```bash
python3 -B scripts/designer.py tokens grid --mode read
python3 -B scripts/designer.py tokens 102 --mode operate --brand '#135E4B' --json
python3 -B scripts/designer.py contrast '#FFFFFF' 'oklch(45% 0.13 245)'
```

Pasa el `slug` de un tema o el `id` de un producto. El primero incluye familias tipográficas y geometría. El segundo usa la paleta del sector y tipografía del sistema. Por ejemplo, `grid` ofrece una composición de inspiración suiza y `102` corresponde a gestión de inventario. `--brand` fija el fondo de la acción principal. Si la marca del proyecto ya está definida, conserva sus variables y adapta únicamente los roles necesarios.

Por defecto, `tokens` imprime CSS. `--json` devuelve valores y relaciones de contraste. Las fuentes se nombran con alternativas locales. El comando no descarga archivos tipográficos. Para aplicar los valores, integra las variables en el sistema existente. Por ejemplo, con las variables generadas y un botón nativo se puede partir de estas reglas.

```css
.primary-action {
  min-block-size: 2.75rem;
  padding: var(--wf-space-2) var(--wf-space-4);
  border: 1px solid var(--wf-action-edge);
  border-radius: var(--wf-radius);
  background: var(--wf-action);
  color: var(--wf-on-action);
  font: inherit;
  overflow-wrap: anywhere;
}

.primary-action:focus-visible {
  outline: 3px solid var(--wf-focus);
  outline-offset: 3px;
}
```

`--wf-divider` sirve para separadores decorativos. Para límites necesarios utiliza `--wf-action-edge` o un color comprobado contra la superficie adyacente. Subraya los enlaces si comparten el color del texto. Revisa el contraste de los estados adicionales y de cada tema en su contexto.

Los cálculos admiten colores opacos `#RGB`, `#RRGGBB` y `oklch(L C H)`. Las decisiones usan la relación sin redondear. El número mostrado se trunca a dos decimales. `clippedToSRGB` avisa de canales fuera de gama. Transparencias, degradados, fotos y conversiones de gama del navegador requieren observar el resultado final. Una pareja de colores por sí sola no acredita la accesibilidad de una página.

Si no hay Python, usa directamente las filas relevantes de los CSV y el campo `tokens` de `data/themes.json`. Trabaja solo con las entradas que aporten algo a la tarea.

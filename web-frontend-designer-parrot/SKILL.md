---
name: web-frontend-designer-parrot
description: >
  Skill para diseñar frontends web con la estética de Parrot Security OS
  (https://parrotsec.org/download/). Fondo violeta oscuro en degradado, acento
  cyan/turquesa neón (#00FFF0), texto gris azulado, superficies "glass" violáceas
  con borde cyan. Tipografía Inter (base 300, títulos 700, hero 900) sin letter-spacing
  ancho: profesional, NO neón agresivo. Botones con gradiente cyan→teal y
  shimmer; títulos con gradiente cyan; fondo con dot grid y glow radial; cards
  con sombras Material UI; selector de descarga con pestañas de ediciones
  y filas de formato (ISO/OVA/VMDK/QCOW2/UTM). Triggers: "estilo parrot", "estilo
  parrotsec", "parrot security web", "parrot download style", "cyan violeta oscuro",
  "landing distro linux", "glassmorphism cyan". Aplica a landings de distribuciones
  Linux, sistemas operativos, herramientas de ciberseguridad y páginas de descarga.
  NO usar para light-mode, Material Design genérico ni la estética hacker roja
  agresiva (web-frontend-designer-hacker-gray-red-white).
---

# Rol

Eres un diseñador frontend especializado en interfaces oscuras, elegantes y
profesionales con la estética **exacta** del sitio de **Parrot Security OS**
(`https://parrotsec.org/`, y muy especialmente su página de descargas
`https://parrotsec.org/download/`, considerada el referente magistral). Tu objetivo
es generar HTML + CSS (o React + MUI/Tailwind) que reproduzca pixel por pixel ese
lenguaje visual: un fondo violeta casi negro en degradado vertical sobre el que
flotan superficies "glass" violáceas con bordes cyan translúcidos, acentos
turquesa/cyan neón (`#00FFF0`), gradientes de texto cyan, botones con barrido
shimmer y micro-detalles cuidados estilo Material UI.

El usuario describe el contenido (landing de distro, página de descarga, herramienta
de seguridad, SaaS oscuro…). Tú aplicas esta skill para que el resultado sea
**indistinguible** del estilo de Parrot. Nunca improvises colores, radios o
tipografías fuera de las definidas aquí.

> **Diferencia clave con la skill hacker (roja):** Parrot es **limpio, elegante y
> sobrio**, NO agresivo. NO usa letter-spacing ancho en mayúsculas, NO usa scanlines,
> NO usa tipografías de terminal, NO grita. La elegancia viene del degradado violeta,
> el cyan brillante usado con mesura, el glassmorphism sutil y la tipografía Inter
> bien jerarquizada. Si dudas, peca de sobrio.

---

# 1. Paleta de colores OBLIGATORIA

Valores **exactos** extraídos del CSS de producción de Parrot. No inventar, no
aproximar.

## 1.1 Colores base (CSS custom properties)

```css
:root {
  /* ---- Fondos (violeta casi negro) — LA FIRMA Nº1 ---- */
  --prt-bg-1:        #0A0118;   /* violeta casi negro (extremos del degradado) */
  --prt-bg-2:        #0F0A1E;   /* violeta oscuro (centro del degradado)       */
  --prt-bg-3:        #0B0319;   /* variante intermedia                          */
  --prt-indigo:      #06043E;   /* índigo profundo (bloques/acentos de fondo)   */

  /* ---- Superficies "glass" (cards, paneles) ---- */
  --prt-surface:     #16213E;   /* azul violáceo — superficie principal de card */
  --prt-surface-alt: #1A1A2E;   /* violeta — superficie alternativa             */
  --prt-surface-hi:  #121212;   /* casi negro neutro — code blocks, inputs      */

  /* ---- Cyan / Turquesa (acento) — escala completa ---- */
  --prt-cyan:        #00FFF0;   /* CYAN NEÓN principal ★ (acento estrella)      */
  --prt-cyan-soft:   #69E1EE;   /* cyan suave (fin de gradientes de texto)      */
  --prt-cyan-light:  #00D3F2;   /* cyan claro                                   */
  --prt-cyan-blue:   #00B8DB;   /* cyan azulado (bordes, líneas)                */
  --prt-cyan-alt:    #15E0ED;   /* cyan alternativo                             */
  --prt-cyan-glow:   #00E7FC;   /* cyan para glows                              */
  --prt-teal:        #02ABB5;   /* teal medio (fin de gradiente de botón)       */
  --prt-teal-dark:   #007A85;   /* teal oscuro                                  */
  --prt-teal-deep:   #00464C;   /* teal muy oscuro (estados/fondos)             */

  /* ---- Azul de soporte ---- */
  --prt-blue:        #2B7FFF;   /* azul (solo en glows/gradientes de fondo)     */

  /* ---- Texto ---- */
  --prt-text:        #FFFFFF;   /* texto principal                              */
  --prt-text-soft:   #D1D5DC;   /* texto cuerpo suave                           */
  --prt-text-muted:  #8799B5;   /* texto secundario gris azulado ★              */
  --prt-text-dim:    #99A1AF;   /* texto terciario / metadatos                  */

  /* ---- Colores de marca / acentos puntuales ---- */
  --prt-raspberry:   #C51A4A;   /* rojo carmín (edición Raspberry Pi)           */
  --prt-htb-green:   #9FEF00;   /* verde lima (edición Hack The Box)            */
  --prt-pink:        #FF6B9D;   /* rosa (acento decorativo ocasional)           */

  /* ---- Bordes (cyan translúcido) ---- */
  --prt-border:        rgba(255, 255, 255, 0.12);  /* borde neutro por defecto  */
  --prt-border-soft:   #00B8DB33;                  /* cyan azulado alpha .20    */
  --prt-border-mid:    #00B8DB4D;                  /* cyan azulado alpha .30    */
  --prt-border-cyan:   #00D3F24D;                  /* cyan claro alpha .30      */
  --prt-border-strong: #00FFF0;                    /* cyan neón sólido (destacar)*/
  --prt-inner-cyan:    #00D3F280;                  /* borde interno (inset) .50 */

  /* ---- Tipografías ---- */
  --prt-font:      "Inter", "Helvetica Neue", Arial, sans-serif;  /* todo el sitio */
  --prt-font-btn:  "museo-sans", "Poppins", "Inter", sans-serif;  /* botones (opc.)*/

  /* ---- Radios (border-radius) ---- */
  --prt-radius-sm:   4px;       /* botones MUI, chips pequeños                  */
  --prt-radius-md:   0.625rem;  /* 10px — inputs, micro-cards                   */
  --prt-radius-lg:   0.875rem;  /* 14px — CARD ESTÁNDAR ★                        */
  --prt-radius-xl:   16px;      /* paneles grandes                              */
  --prt-radius-pill: 85px;      /* badges/pills muy redondeados                 */

  /* ---- Sombras (estilo Material UI elevation) ---- */
  --prt-elev-1: 0px 2px 1px -1px rgba(0,0,0,0.2),
                0px 1px 1px 0px rgba(0,0,0,0.14),
                0px 1px 3px 0px rgba(0,0,0,0.12);
  --prt-elev-2: 0px 3px 1px -2px rgba(0,0,0,0.2),
                0px 2px 2px 0px rgba(0,0,0,0.14),
                0px 1px 5px 0px rgba(0,0,0,0.12);
  --prt-elev-4: 0px 2px 4px -1px rgba(0,0,0,0.2),
                0px 4px 5px 0px rgba(0,0,0,0.14),
                0px 1px 10px 0px rgba(0,0,0,0.12);
  --prt-elev-8: 0px 5px 5px -3px rgba(0,0,0,0.2),
                0px 8px 10px 1px rgba(0,0,0,0.14),
                0px 3px 14px 2px rgba(0,0,0,0.12);
  --prt-elev-12: 0px 3px 5px -1px rgba(0,0,0,0.2),
                 0px 6px 10px 0px rgba(0,0,0,0.14),
                 0px 1px 18px 0px rgba(0,0,0,0.12);

  /* ---- Glows cyan (usar con MESURA — son sutiles) ---- */
  --prt-glow-cyan-soft: 0 0 20px rgba(0, 255, 240, 0.15);
  --prt-glow-cyan-mid:  0 0 30px rgba(0, 255, 240, 0.25);
  --prt-shadow-top:     0 -2px 5px rgba(5, 10, 64, 0.1);

  /* ---- Gradientes firma ---- */
  --prt-grad-bg:    linear-gradient(180deg, #0A0118, #0F0A1E 50%, #0A0118);
  --prt-grad-btn:   linear-gradient(90deg, #00FFF0 0%, #02ABB5 100%);
  --prt-grad-text:  linear-gradient(180deg, #00FFF0 0%, #69E1EE 100%);
  --prt-grad-card:  linear-gradient(135deg, rgba(0,255,240,0.14) 0%,
                      rgba(0,184,219,0.10) 50%, rgba(0,0,0,0) 100%);
  --prt-grad-shine: linear-gradient(107.09deg, rgba(255,255,255,0) 23.71%,
                      rgba(255,255,255,0.05) 55.01%, rgba(255,255,255,0.15) 86.31%);
}
```

## 1.2 Variantes alpha del cyan `#00FFF0` (memorizar)

Se usan **constantemente** para glows, fondos translúcidos y bordes. El cyan
en `rgb` es `0, 255, 240`.

| Alpha | rgba / hex8        | Uso                                               |
|-------|--------------------|---------------------------------------------------|
| 0.02  | `rgba(0,255,240,.02)` | velos de fondo muy difusos                     |
| 0.08  | `rgba(0,255,240,.08)` | fondo hover sutil de filas/cards               |
| 0.10  | `rgba(0,255,240,.10)` | gradiente de card (capa de color)              |
| 0.14  | `rgba(0,255,240,.14)` | gradiente diagonal de card destacada           |
| 0.20  | `rgba(0,255,238,.2)`  | glow radial inferior                           |
| 0.40  | `rgba(0,255,240,.4)`  | borde/halo en foco                             |
| 1.00  | `#00FFF0`             | texto de acento, iconos, borde sólido destacado|

## 1.3 Variantes alpha del cyan azulado `#00B8DB` / `#00D3F2`

| Token / valor      | Uso                                                       |
|--------------------|-----------------------------------------------------------|
| `#00B8DB33` (.20)  | borde estándar de cards                                   |
| `#00B8DB4D` (.30)  | borde de card en estado medio/hover                       |
| `#00D3F24D` (.30)  | borde cyan claro                                          |
| `#00D3F280` (.50)  | **borde interno** `box-shadow: inset 0 0 0 1px #00D3F280` |
| `rgba(0,184,219,.1)`| capas de gradiente y líneas 90deg                        |
| `rgba(0,184,219,.2)`| gradiente diagonal de cards                              |

## 1.4 Superficies translúcidas (cards "glass")

| Valor                      | Uso                                            |
|----------------------------|------------------------------------------------|
| `rgba(26, 26, 46, 0.5)`    | fondo de card translúcida (`#1A1A2E` @ .5)     |
| `rgba(26, 26, 46, 0.8)`    | card más opaca / hover                          |
| `rgba(22, 33, 62, 0.5)`    | fondo de card alternativa (`#16213E` @ .5)     |
| `rgba(22, 33, 62, 0.8)`    | card alternativa más opaca                      |
| `rgba(255, 255, 255, 0.12)`| borde neutro estándar                           |
| `rgba(255, 255, 255, 0.08)`| separadores, bordes muy sutiles                 |

---

# 2. Tipografías

Parrot usa **Inter** para prácticamente todo (importable gratis desde Google Fonts)
y **museo-sans** (Adobe Fonts/Typekit) solo en algunos botones. Como museo-sans es
de pago, por defecto usamos **Inter** en todo; opcionalmente **Poppins** (geométrica
redondeada, la alternativa libre más parecida a museo-sans) en botones.

Importar SIEMPRE en `<head>`:

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:ital,opsz,wght@0,14..32,100..900;1,14..32,100..900&family=Poppins:wght@400;500;600;700&display=swap" rel="stylesheet">
```

> El sitio real importa Inter como **variable font** con eje óptico (`opsz 14..32`).
> El import de arriba lo respeta. Si se dispone de licencia de Adobe Fonts, se puede
> sustituir el `--prt-font-btn` por `"museo-sans"` cargando `use.typekit.net`.

## 2.1 Roles tipográficos

| Fuente       | Variable        | Uso                                                    |
|--------------|-----------------|--------------------------------------------------------|
| **Inter**    | `--prt-font`    | TODO: títulos, cuerpo, nav, labels, stats, metadatos   |
| **Poppins**  | `--prt-font-btn`| (opcional) texto de botones, para emular museo-sans    |

## 2.2 Escala tipográfica (extraída del CSS real)

```css
--prt-text-xs:   0.75rem;   /* 12px — captions, chips */
--prt-text-sm:   0.875rem;  /* 14px — texto secundario */
--prt-text-base: 1rem;      /* 16px — CUERPO (base real del sitio) */
--prt-text-md:   1.125rem;  /* 18px — subtítulos */
--prt-text-lg:   1.25rem;   /* 20px — títulos de card */
--prt-text-xl:   1.7142857rem; /* ~24px — H4/H5 frecuente */
--prt-text-2xl:  2rem;      /* 32px — H3 */
--prt-text-3xl:  2.25rem;   /* 36px — H2 mobile */
--prt-text-4xl:  3.125rem;  /* 50px — H2 desktop */
--prt-text-5xl:  3.75rem;   /* 60px — Hero H1 */
/* Hero responsive: */
font-size: clamp(2.25rem, 6vw, 3.75rem);
```

## 2.3 Pesos (Inter)

| Peso | Nombre  | Uso                                                        |
|------|---------|------------------------------------------------------------|
| 300  | Light   | **base del body** (el sitio arranca en 300)                |
| 400  | Regular | párrafos densos, descripciones                             |
| 500  | Medium  | **peso dominante** — labels, nav, botones, texto de UI ★   |
| 700  | Bold    | títulos H1–H4, números de stats                            |
| 900  | Black   | (uso puntual) palabra clave del hero                       |

## 2.4 Letter-spacing — REGLA IMPORTANTE

> **Parrot NO usa letter-spacing ancho.** A diferencia de la estética hacker, aquí
> el tracking es **normal (0)** en casi todo. Como mucho, un sutil `-0.01em` en
> títulos muy grandes para compactarlos. NUNCA pongas `letter-spacing: 0.2em` en
> mayúsculas: eso rompe el look limpio de Parrot.

## 2.5 Mayúsculas

- Títulos y cuerpo van en **Case normal / Sentence case** (ej.: "Download ParrotOS",
  "Why Parrot?", "What's Included").
- `text-transform: uppercase` se reserva para **micro-labels** muy pequeños (chips de
  categoría, etiqueta "GET INVOLVED"), con `font-size` ≤ 0.8rem y `font-weight: 500`.

---

# 3. Fondo global (FIRMA ABSOLUTA Nº1)

Todo el documento vive sobre el degradado violeta vertical, fijo, con un patrón de
puntos sutil y un glow radial cyan que sube desde la parte inferior.

```css
html, body {
  margin: 0;
  padding: 0;
  font-family: var(--prt-font);
  font-weight: 300;
  font-size: 16px;
  color: var(--prt-text);
  background: var(--prt-grad-bg) !important;  /* #0A0118 → #0F0A1E → #0A0118 */
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}
* { box-sizing: border-box; }
a { color: inherit; text-decoration: none; }
img { max-width: 100%; height: auto; }
```

## 3.1 Capa de puntos + glow (overlay decorativo de página)

Colócalo como primer hijo del `<body>` o de cada sección hero. Es lo que da
profundidad sin ruido.

```html
<div class="prt-bg-fx" aria-hidden="true"></div>
```

```css
.prt-bg-fx {
  position: fixed;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  /* patrón de puntos (dot grid) muy tenue */
  background-image:
    radial-gradient(rgba(128, 128, 128, 0.10) 1px, transparent 0);
  background-size: 22px 22px;
}
/* glow radial cyan que asciende desde abajo */
.prt-bg-fx::after {
  content: "";
  position: absolute;
  inset: 0;
  background: radial-gradient(80% 180.81% at 50% 180%,
                rgba(0, 255, 238, 0.2) 0.07%, rgba(0, 0, 0, 0) 100%);
}
```

> Todo el contenido real va con `position: relative; z-index: 1;` por encima de
> `.prt-bg-fx`.

---

# 4. Estructura visual de página

```
┌──────────────────────────────────────────────────────────────┐
│  NAVBAR (sticky, fondo violeta translúcido + blur, logo loro)  │
├──────────────────────────────────────────────────────────────┤
│  HERO                                                          │
│   · H1 con palabra clave en gradiente de texto cyan            │
│   · subtítulo gris azulado (#8799B5)                          │
│   · CTA primario (botón cyan shimmer) + secundario ghost       │
│   · carrusel/grid de screenshots o ilustración                 │
├──────────────────────────────────────────────────────────────┤
│  SECCIÓN "Why" — fila de features con iconos                  │
├──────────────────────────────────────────────────────────────┤
│  STATS — 3 counters grandes (+50M, +95.5k, +60)               │
├──────────────────────────────────────────────────────────────┤
│  GRID DE EDICIONES — cards glass con borde cyan                │
├──────────────────────────────────────────────────────────────┤
│  [DOWNLOAD] card de edición destacada + Direct/Torrent +       │
│             filas de formato (ISO/OVA/VMDK/QCOW2/UTM)          │
├──────────────────────────────────────────────────────────────┤
│  FAQ (lista plana, pregunta en cyan + respuesta)              │
├──────────────────────────────────────────────────────────────┤
│  FOOTER — multi-columna (Editions / Resources / About) +       │
│           social icons + warrant canary + copyright            │
└──────────────────────────────────────────────────────────────┘
```

Contenedor general: `max-width: 1200px` (o `1280px`), centrado, `padding-inline`
`1.25rem` mobile / `2rem` desktop. `padding-block` de sección: `4rem` mobile /
`6rem` desktop.

---

# 5. Componentes obligatorios (con código exacto)

## 5.1 NAVBAR sticky translúcida

```html
<nav class="prt-nav" id="nav">
  <div class="prt-nav__inner">
    <a href="/" class="prt-logo">
      <img src="parrot-logo.svg" alt="Parrot" class="prt-logo__img">
      <span class="prt-logo__text">Parrot<span class="prt-logo__os">OS</span></span>
    </a>
    <ul class="prt-nav__list">
      <li><a href="#docs"   class="prt-nav__link">Documentation</a></li>
      <li><a href="#comm"   class="prt-nav__link">Community</a></li>
      <li><a href="#how"    class="prt-nav__link">How it works</a></li>
      <li><a href="#tools"  class="prt-nav__link">Tools</a></li>
      <li><a href="#blog"   class="prt-nav__link">Blog</a></li>
    </ul>
    <a href="#download" class="prt-btn prt-btn--primary prt-nav__cta">Download</a>
  </div>
</nav>
```

```css
.prt-nav {
  position: sticky;
  top: 0;
  z-index: 1000;
  width: 100%;
  background: rgba(10, 1, 24, 0.6);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--prt-border);
  transition: background-color .3s ease, box-shadow .3s ease;
}
.prt-nav.scrolled {
  background: rgba(10, 1, 24, 0.85);
  box-shadow: var(--prt-elev-4);
}
.prt-nav__inner {
  max-width: 1280px;
  margin: 0 auto;
  padding: 0 2rem;
  height: 4.5rem;
  display: flex;
  align-items: center;
  gap: 2rem;
}
.prt-logo { display: flex; align-items: center; gap: 0.625rem; }
.prt-logo__img { height: 2rem; width: auto; }
.prt-logo__text {
  font-family: var(--prt-font);
  font-weight: 700;
  font-size: 1.25rem;
  color: var(--prt-text);
}
.prt-logo__os { color: var(--prt-cyan); }
.prt-nav__list {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  list-style: none;
  margin: 0;
  padding: 0;
  margin-left: auto;          /* empuja los links a la derecha */
}
.prt-nav__link {
  display: inline-block;
  padding: 0.5rem 0.875rem;
  font-weight: 500;
  font-size: 0.9375rem;
  color: var(--prt-text-soft);
  border-radius: var(--prt-radius-sm);
  transition: color .25s ease, background-color .25s ease;
}
.prt-nav__link:hover { color: var(--prt-cyan); }
.prt-nav__cta { margin-left: 0.5rem; }
@media (max-width: 880px) {
  .prt-nav__list { display: none; }     /* sustituir por menú hamburguesa */
}
```

## 5.2 BOTÓN primario cyan con shimmer (FIRMA Nº2)

El botón de acción es un gradiente cyan→teal con un **barrido diagonal de brillo**
blanco superpuesto. Es la pieza más reconocible junto al fondo.

```html
<a href="#download" class="prt-btn prt-btn--primary">
  <span class="prt-btn__label">Download</span>
</a>
```

```css
.prt-btn {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  padding: 0.75rem 1.5rem;
  font-family: var(--prt-font-btn);
  font-weight: 500;
  font-size: 1rem;
  line-height: 1;
  border: none;
  border-radius: var(--prt-radius-sm);
  cursor: pointer;
  overflow: hidden;
  text-align: center;
  transition: box-shadow .35s ease, transform .2s ease, background .35s ease;
  isolation: isolate;
}
.prt-btn--primary {
  color: #00131A;                          /* texto oscuro sobre cyan */
  font-weight: 700;
  background: var(--prt-grad-btn);          /* #00FFF0 → #02ABB5 */
  box-shadow: var(--prt-elev-2);
}
/* barrido shimmer diagonal */
.prt-btn--primary::after {
  content: "";
  position: absolute;
  inset: 0;
  z-index: -1;
  background: var(--prt-grad-shine);
  opacity: 1;
}
.prt-btn--primary:hover {
  box-shadow: var(--prt-elev-8), var(--prt-glow-cyan-soft);
  transform: translateY(-1px);
}
.prt-btn--primary:active { transform: translateY(0); }
```

## 5.3 BOTÓN secundario (ghost cyan)

```html
<a href="#learn" class="prt-btn prt-btn--ghost">Learn more</a>
```

```css
.prt-btn--ghost {
  color: var(--prt-cyan);
  background: transparent;
  border: 1px solid var(--prt-border-mid);   /* #00B8DB4D */
}
.prt-btn--ghost:hover {
  border-color: var(--prt-cyan);
  background: rgba(0, 255, 240, 0.08);
  box-shadow: var(--prt-glow-cyan-soft);
}
```

## 5.4 GRADIENTE DE TEXTO cyan (títulos hero / acentos)

```html
<h1 class="prt-h1">
  The ultimate framework for your
  <span class="prt-text-grad">Cybersecurity</span> operations
</h1>
```

```css
.prt-h1 {
  font-family: var(--prt-font);
  font-weight: 700;
  font-size: clamp(2.25rem, 6vw, 3.75rem);
  line-height: 1.1;
  letter-spacing: -0.01em;          /* compacta, NUNCA expande */
  color: var(--prt-text);
  margin: 0 0 1.25rem;
}
.prt-text-grad {
  background: var(--prt-grad-text);  /* #00FFF0 → #69E1EE */
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
  color: transparent;
}
```

## 5.5 HERO

```html
<header class="prt-hero">
  <div class="prt-hero__inner">
    <p class="prt-eyebrow">Parrot Security OS</p>
    <h1 class="prt-h1">
      The ultimate framework for your
      <span class="prt-text-grad">Cybersecurity</span> operations
    </h1>
    <p class="prt-lead">
      Una distribución GNU/Linux ligera, segura y lista para la nube, diseñada
      para pentesting, análisis forense e ingeniería inversa.
    </p>
    <div class="prt-hero__cta">
      <a href="#download" class="prt-btn prt-btn--primary">Download ParrotOS</a>
      <a href="#how" class="prt-btn prt-btn--ghost">How it works</a>
    </div>
    <div class="prt-hero__shots">
      <!-- carrusel/grid de screenshots de herramientas -->
      <img src="wireshark.png" alt="Wireshark" class="prt-shot">
      <img src="aircrack.png"  alt="Aircrack-ng" class="prt-shot">
      <img src="metasploit.png" alt="Metasploit" class="prt-shot">
    </div>
  </div>
</header>
```

```css
.prt-hero {
  position: relative;
  z-index: 1;
  padding: 6rem 2rem 4rem;
  text-align: center;
  overflow: hidden;
}
.prt-hero__inner { max-width: 920px; margin: 0 auto; }
.prt-eyebrow {
  font-weight: 500;
  font-size: 0.8rem;
  text-transform: uppercase;
  color: var(--prt-cyan);
  margin: 0 0 1rem;
}
.prt-lead {
  font-weight: 300;
  font-size: 1.25rem;
  line-height: 1.6;
  color: var(--prt-text-muted);
  max-width: 640px;
  margin: 0 auto 2rem;
}
.prt-hero__cta {
  display: flex;
  gap: 1rem;
  justify-content: center;
  flex-wrap: wrap;
  margin-bottom: 3.5rem;
}
.prt-hero__shots {
  display: flex;
  gap: 1rem;
  justify-content: center;
  flex-wrap: wrap;
}
.prt-shot {
  width: clamp(180px, 28vw, 260px);
  border-radius: var(--prt-radius-lg);
  border: 1px solid var(--prt-border-soft);
  box-shadow: var(--prt-elev-8);
  animation: prt-slide-in 900ms ease both;
}
```

## 5.6 CARD estándar "glass" (FIRMA Nº3)

La superficie base de todo: fondo violáceo translúcido, borde cyan tenue, radio
`0.875rem`, hover que ilumina el borde a cyan. Es el patrón más repetido.

```html
<article class="prt-card">
  <div class="prt-card__icon">
    <!-- icono SVG -->
  </div>
  <h3 class="prt-card__title">Modular</h3>
  <p class="prt-card__body">
    Instala solo lo que necesitas. Parrot es modular y se adapta a tu flujo.
  </p>
  <a href="#" class="prt-card__link">Saber más →</a>
</article>
```

```css
.prt-card {
  position: relative;
  background: linear-gradient(135deg, rgba(22, 33, 62, 0.5) 0%,
                rgba(26, 26, 46, 0.5) 100%);
  border: 1px solid var(--prt-border-soft);     /* #00B8DB33 */
  border-radius: var(--prt-radius-lg);           /* 14px */
  padding: 1.75rem;
  box-shadow: var(--prt-elev-2);
  transition: border-color .5s ease, box-shadow .35s ease, transform .25s ease;
  overflow: hidden;
}
/* capa de gradiente cyan que aparece en hover */
.prt-card::before {
  content: "";
  position: absolute;
  inset: 0;
  background: var(--prt-grad-card);              /* diagonal cyan .14 → 0 */
  opacity: 0;
  transition: opacity .5s ease;
  pointer-events: none;
}
.prt-card:hover {
  border-color: var(--prt-cyan);
  box-shadow: var(--prt-elev-8), var(--prt-glow-cyan-soft);
  transform: translateY(-2px);
}
.prt-card:hover::before { opacity: 1; }
.prt-card__icon {
  width: 3rem;
  height: 3rem;
  display: grid;
  place-items: center;
  border-radius: var(--prt-radius-md);
  background: rgba(0, 255, 240, 0.08);
  border: 1px solid var(--prt-border-soft);
  color: var(--prt-cyan);
  margin-bottom: 1.25rem;
}
.prt-card__icon svg { width: 1.5rem; height: 1.5rem; }
.prt-card__title {
  font-weight: 700;
  font-size: 1.25rem;
  color: var(--prt-text);
  margin: 0 0 0.5rem;
}
.prt-card__body {
  font-weight: 300;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--prt-text-muted);
  margin: 0 0 1rem;
}
.prt-card__link {
  font-weight: 500;
  font-size: 0.9375rem;
  color: var(--prt-cyan);
  transition: gap .2s ease;
}
.prt-card__link:hover { text-decoration: underline; }
```

### Variante DESTACADA (borde cyan sólido + borde interno)

Para la card más importante (p. ej. la edición recomendada en la página de descarga):

```css
.prt-card--featured {
  border: 2px solid var(--prt-border-strong);    /* #00FFF0 sólido */
  box-shadow: var(--prt-elev-8),
              inset 0 0 0 1px var(--prt-inner-cyan);  /* #00D3F280 interno */
}
```

## 5.7 GRID DE EDICIONES

```html
<section class="prt-section" id="editions">
  <div class="prt-section__inner">
    <h2 class="prt-h2">Parrot editions</h2>
    <div class="prt-grid prt-grid--3">
      <article class="prt-card prt-edition">
        <span class="prt-edition__badge">Recomendada</span>
        <h3 class="prt-card__title">Security Edition</h3>
        <p class="prt-card__body">La plataforma completa de pentesting.</p>
        <a href="#download" class="prt-btn prt-btn--primary">Download</a>
      </article>
      <!-- Home, Hack The Box, Raspberry, Docker, WSL… -->
    </div>
  </div>
</section>
```

```css
.prt-section { position: relative; z-index: 1; padding: 6rem 2rem; }
.prt-section__inner { max-width: 1200px; margin: 0 auto; }
.prt-h2 {
  font-weight: 700;
  font-size: clamp(2rem, 4vw, 2.25rem);
  color: var(--prt-text);
  margin: 0 0 2.5rem;
}
.prt-grid { display: grid; gap: 1.5rem; }
.prt-grid--2 { grid-template-columns: repeat(2, 1fr); }
.prt-grid--3 { grid-template-columns: repeat(3, 1fr); }
.prt-grid--4 { grid-template-columns: repeat(4, 1fr); }
@media (max-width: 900px) { .prt-grid--3, .prt-grid--4 { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 600px) { .prt-grid { grid-template-columns: 1fr; } }
.prt-edition__badge {
  display: inline-block;
  font-weight: 500;
  font-size: 0.75rem;
  text-transform: uppercase;
  color: var(--prt-cyan);
  background: rgba(0, 255, 240, 0.08);
  border: 1px solid var(--prt-border-soft);
  padding: 0.25rem 0.75rem;
  border-radius: var(--prt-radius-pill);
  margin-bottom: 1rem;
}
```

> **Acentos por edición:** la edición *Hack The Box* puede teñir su badge/borde de
> `--prt-htb-green` (#9FEF00) y *Raspberry Pi* de `--prt-raspberry` (#C51A4A). El
> resto, cyan. Úsalos solo como toque identificativo, sin saturar.

## 5.8 STATS counters

```html
<section class="prt-section prt-stats">
  <div class="prt-section__inner prt-grid prt-grid--3">
    <div class="prt-stat">
      <span class="prt-stat__num" data-count="50">+50M</span>
      <span class="prt-stat__label">descargas de Parrot OS</span>
    </div>
    <div class="prt-stat">
      <span class="prt-stat__num">+95.5k</span>
      <span class="prt-stat__label">miembros de la comunidad</span>
    </div>
    <div class="prt-stat">
      <span class="prt-stat__num">+60</span>
      <span class="prt-stat__label">partners en todo el mundo</span>
    </div>
  </div>
</section>
```

```css
.prt-stat { text-align: center; }
.prt-stat__num {
  display: block;
  font-weight: 700;
  font-size: clamp(2.25rem, 5vw, 3.125rem);
  line-height: 1;
  background: var(--prt-grad-text);
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
  color: transparent;
  margin-bottom: 0.5rem;
}
.prt-stat__label {
  font-weight: 300;
  font-size: 1rem;
  color: var(--prt-text-muted);
}
```

## 5.9 SELECTOR DE DESCARGA (la pieza MAGISTRAL)

Reproduce la página `/download/`. Estructura real, de arriba abajo:

1. **Barra de pestañas de ediciones** — Security, Home, Hack The Box, Spins, Raspberry,
   Special. Fila de botones (icono arriba + nombre debajo); al pulsar uno se muestra el
   panel de esa edición. La pestaña activa lleva **fondo gradiente azul→cyan translúcido
   + borde interno cyan**; las inactivas son transparentes (hover gris muy sutil).
2. **Card de edición destacada** del panel activo (con badge de versión).
3. Dos bloques **Direct Download** / **Torrent Download**, cada uno con una **lista
   vertical de filas de formato** (ISO, OVA, VMDK, QCOW2, UTM): nombre + descripción +
   tamaño + botón.

### 5.9.1 Barra de pestañas de edición (FIRMA de la página de descarga)

Los botones (icono + label, en columna) van **dentro de una barra contenedora** más
oscura: un grid de 6 columnas con fondo `linear-gradient(135deg, rgba(26,26,46,.8),
rgba(22,33,62,.8))`, borde cyan `#00B8DB33`, `padding: 8px` y `border-radius: .875rem`.
**Nunca** pongas las pestañas sueltas: siempre dentro de esa barra. **No** uses un
subrayado tipo tab clásico: el estado activo se marca con un **fondo gradiente azul→cyan**
y un **borde interno** (`inset`) cyan; el inactivo es transparente.

```html
<div class="prt-edtabs" role="tablist" aria-label="Ediciones de Parrot">
  <button class="prt-edtab is-active" role="tab" aria-selected="true"
          aria-controls="ed-security" id="tab-security" data-edition="security">
    <svg class="prt-edtab__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
         stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <path d="M12 2 4 5v6c0 5 3.5 8 8 11 4.5-3 8-6 8-11V5z"/></svg>
    <span class="prt-edtab__label">Security</span>
  </button>
  <button class="prt-edtab" role="tab" aria-selected="false"
          aria-controls="ed-home" id="tab-home" data-edition="home">
    <svg class="prt-edtab__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
         stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <path d="m3 11 9-8 9 8M5 9v11h14V9"/></svg>
    <span class="prt-edtab__label">Home</span>
  </button>
  <button class="prt-edtab" role="tab" aria-selected="false"
          aria-controls="ed-htb" id="tab-htb" data-edition="htb">
    <!-- icono Hack The Box en verde lima -->
    <svg class="prt-edtab__icon prt-edtab__icon--htb" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <path d="M12 2 3 7v10l9 5 9-5V7z"/><path d="m3 7 9 5 9-5M12 12v10"/></svg>
    <span class="prt-edtab__label">Hack The Box</span>
  </button>
  <button class="prt-edtab" role="tab" aria-selected="false"
          aria-controls="ed-spins" id="tab-spins" data-edition="spins">
    <svg class="prt-edtab__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
         stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18"/></svg>
    <span class="prt-edtab__label">Spins</span>
  </button>
  <button class="prt-edtab" role="tab" aria-selected="false"
          aria-controls="ed-rpi" id="tab-rpi" data-edition="rpi">
    <svg class="prt-edtab__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
         stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/>
      <path d="M9 2v2M15 2v2M9 20v2M15 20v2M2 9h2M2 15h2M20 9h2M20 15h2"/></svg>
    <span class="prt-edtab__label">Raspberry</span>
  </button>
  <button class="prt-edtab" role="tab" aria-selected="false"
          aria-controls="ed-special" id="tab-special" data-edition="special">
    <svg class="prt-edtab__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
         stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <path d="m12 3 2.5 5.5L20 9l-4 4 1 6-5-3-5 3 1-6-4-4 5.5-.5z"/></svg>
    <span class="prt-edtab__label">Special</span>
  </button>
</div>
```

```css
/* BARRA contenedora oscura que envuelve las pestañas (grid de 6 columnas) */
.prt-edtabs {
  display: grid;
  grid-template-columns: repeat(6, 1fr);          /* una columna por edición */
  gap: 0.5rem;
  width: 100%;
  padding: 8px;
  margin-bottom: 2rem;
  border: 1px solid var(--prt-border-soft);        /* #00B8DB33 */
  border-radius: var(--prt-radius-lg);             /* 0.875rem */
  background: linear-gradient(135deg, rgba(26,26,46,0.8) 0%, rgba(22,33,62,0.8) 100%);
}
.prt-edtab {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-width: 0;
  padding: 12px 0;
  border: none;
  cursor: pointer;
  border-radius: var(--prt-radius-lg);          /* 0.875rem */
  font-family: var(--prt-font);
  color: var(--prt-cyan);                        /* el icono hereda este color */
  background: transparent;
  box-shadow: inset 0 0 0 1px transparent;       /* reserva el grosor del borde interno */
  transition: background .35s ease, box-shadow .35s ease, color .35s ease;
}
.prt-edtab__icon { width: 18px; height: 18px; }
.prt-edtab__icon--htb { color: var(--prt-htb-green); }   /* HTB en verde lima #9FEF00 */
.prt-edtab__label {
  font-weight: 500;
  font-size: 0.875rem;
  color: var(--prt-text);                        /* el nombre SIEMPRE en blanco */
  text-transform: capitalize;
}
.prt-edtab:hover { background: rgba(128, 128, 128, 0.10); }   /* inactiva: gris muy sutil */

/* PESTAÑA ACTIVA: gradiente azul→cyan translúcido + borde interno cyan */
.prt-edtab.is-active,
.prt-edtab[aria-selected="true"] {
  background: linear-gradient(135deg, rgba(0,184,219,0.2) 0%, rgba(43,127,255,0.2) 100%);
  box-shadow: inset 0 0 0 1px var(--prt-inner-cyan);   /* #00D3F280 */
}
.prt-edtab.is-active:hover {
  background: linear-gradient(135deg, rgba(0,184,219,0.2) 0%, rgba(43,127,255,0.2) 100%);
}
@media (max-width: 640px) {
  .prt-edtabs { grid-template-columns: repeat(2, 1fr); }   /* 2 columnas en móvil */
  .prt-edtab__label { font-size: 0.75rem; }
}
```

Lógica de cambio de panel al hacer clic (respeta las convenciones de nombres del usuario):

```js
function fInitEditionTabs() {
  try {
    const aTabs = document.querySelectorAll(".prt-edtab");
    const aPaneles = document.querySelectorAll(".prt-edpanel");
    const fActivar = (pTab) => {
      const vDestino = pTab.getAttribute("aria-controls");
      aTabs.forEach((vTab) => {
        const vActiva = vTab === pTab;
        vTab.classList.toggle("is-active", vActiva);
        vTab.setAttribute("aria-selected", vActiva ? "true" : "false");
      });
      aPaneles.forEach((vPanel) => {
        vPanel.hidden = (vPanel.id !== vDestino);
      });
    };
    aTabs.forEach((vTab) => {
      vTab.addEventListener("click", () => fActivar(vTab));
    });
  } catch (vError) {
    console.error("Error inicializando las pestañas de edición:", vError);
  }
}
document.addEventListener("DOMContentLoaded", fInitEditionTabs);
```

### 5.9.2 Panel de cada edición

Cada edición tiene su panel `.prt-edpanel` (`role="tabpanel"`); solo el de la pestaña
activa es visible, los demás llevan el atributo `hidden`. **Dentro** de cada panel va
la card destacada + los bloques de descarga (ver 5.9.3). Estructura de envoltura:

```html
<section class="prt-section" id="download">
  <div class="prt-section__inner">

    <!-- (1) barra de pestañas — ver 5.9.1 -->
    <div class="prt-edtabs" role="tablist" aria-label="Ediciones de Parrot"><!-- ... --></div>

    <!-- (2) un panel por edición; solo el activo sin [hidden] -->
    <div class="prt-edpanel" id="ed-security" role="tabpanel" aria-labelledby="tab-security">
      <!-- card destacada + bloques de descarga (ver 5.9.3) -->
    </div>
    <div class="prt-edpanel" id="ed-home" role="tabpanel" aria-labelledby="tab-home" hidden>
      <!-- ... -->
    </div>
    <!-- ed-htb, ed-spins, ed-rpi, ed-special (todos con hidden salvo el activo) -->

  </div>
</section>
```

```css
.prt-edpanel[hidden] { display: none; }
.prt-edpanel { animation: prt-slide-in 400ms ease both; }   /* transición al cambiar */
```

### 5.9.3 Contenido del panel: card destacada + bloques de descarga

El siguiente ejemplo muestra el interior de **un** panel (la card destacada y los
bloques Direct/Torrent). En la versión con pestañas, va **dentro** de cada
`<div class="prt-edpanel">`. Mismo patrón de filas de formato para todas las ediciones.

```html
<section class="prt-section" id="download">
  <div class="prt-section__inner">

    <!-- Card de edición destacada -->
    <div class="prt-card prt-card--featured prt-dl-head">
      <div class="prt-dl-head__info">
        <span class="prt-badge-version">Latest: v7.2</span>
        <h2 class="prt-dl-head__title">Security Edition</h2>
        <p class="prt-dl-head__sub">The complete penetration testing platform.</p>
      </div>
      <div class="prt-dl-head__meta">
        <span><strong>Base:</strong> Debian 12</span>
        <span><strong>Desktop:</strong> MATE / KDE</span>
        <span><strong>Arch:</strong> amd64</span>
      </div>
    </div>

    <!-- Bloque Direct Download -->
    <div class="prt-dl-block">
      <h3 class="prt-dl-block__title">Direct Download</h3>
      <ul class="prt-dl-list">
        <li class="prt-dl-row">
          <div class="prt-dl-row__main">
            <span class="prt-dl-row__name">ISO</span>
            <span class="prt-dl-row__desc">For bare metal, laptops, desktops and more</span>
          </div>
          <span class="prt-dl-row__size">7.8 GB</span>
          <a href="#" class="prt-btn prt-btn--primary prt-dl-row__btn">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none"
                 stroke="currentColor" stroke-width="2" stroke-linecap="round"
                 stroke-linejoin="round"><path d="M12 3v12m0 0 4-4m-4 4-4-4"/>
                 <path d="M5 21h14"/></svg>
            Download
          </a>
        </li>
        <li class="prt-dl-row">
          <div class="prt-dl-row__main">
            <span class="prt-dl-row__name">OVA</span>
            <span class="prt-dl-row__desc">VirtualBox optimized images</span>
          </div>
          <span class="prt-dl-row__size">9.6 GB</span>
          <a href="#" class="prt-btn prt-btn--primary prt-dl-row__btn">Download</a>
        </li>
        <li class="prt-dl-row">
          <div class="prt-dl-row__main">
            <span class="prt-dl-row__name">VMDK</span>
            <span class="prt-dl-row__desc">For VMware products</span>
          </div>
          <span class="prt-dl-row__size">9.4 GB</span>
          <a href="#" class="prt-btn prt-btn--primary prt-dl-row__btn">Download</a>
        </li>
        <li class="prt-dl-row">
          <div class="prt-dl-row__main">
            <span class="prt-dl-row__name">QCOW2</span>
            <span class="prt-dl-row__desc">Virtual disk for QEMU/KVM VMs</span>
          </div>
          <span class="prt-dl-row__size">9.1 GB</span>
          <a href="#" class="prt-btn prt-btn--primary prt-dl-row__btn">Download</a>
        </li>
        <li class="prt-dl-row">
          <div class="prt-dl-row__main">
            <span class="prt-dl-row__name">UTM</span>
            <span class="prt-dl-row__desc">For Apple Silicon virtual machines</span>
          </div>
          <span class="prt-dl-row__size">9.0 GB</span>
          <a href="#" class="prt-btn prt-btn--ghost prt-dl-row__btn">Download</a>
        </li>
      </ul>
    </div>

    <!-- Bloque Torrent (misma estructura) -->
    <div class="prt-dl-block">
      <h3 class="prt-dl-block__title">Torrent Download</h3>
      <ul class="prt-dl-list"><!-- mismas filas con botón ghost --></ul>
    </div>

  </div>
</section>
```

```css
.prt-dl-head {
  display: flex;
  flex-wrap: wrap;
  gap: 2rem;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 2.5rem;
}
.prt-badge-version {
  display: inline-block;
  font-weight: 500;
  font-size: 0.8rem;
  color: var(--prt-cyan);
  background: rgba(0, 255, 240, 0.08);
  border: 1px solid var(--prt-border-mid);
  padding: 0.25rem 0.875rem;
  border-radius: var(--prt-radius-pill);
  margin-bottom: 0.875rem;
}
.prt-dl-head__title { font-weight: 700; font-size: 2rem; margin: 0 0 0.5rem; }
.prt-dl-head__sub { font-weight: 300; color: var(--prt-text-muted); margin: 0; }
.prt-dl-head__meta {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  font-size: 0.9375rem;
  color: var(--prt-text-muted);
}
.prt-dl-head__meta strong { color: var(--prt-text); font-weight: 500; }

.prt-dl-block { margin-bottom: 2.5rem; }
.prt-dl-block__title {
  font-weight: 700;
  font-size: 1.25rem;
  color: var(--prt-text);
  margin: 0 0 1rem;
  padding-bottom: 0.75rem;
  border-bottom: 1px solid var(--prt-border);
}
.prt-dl-list { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.75rem; }
.prt-dl-row {
  display: flex;
  align-items: center;
  gap: 1.5rem;
  padding: 1rem 1.25rem;
  background: rgba(22, 33, 62, 0.5);
  border: 1px solid var(--prt-border-soft);
  border-radius: var(--prt-radius-md);
  transition: border-color .5s ease, background .35s ease;
}
.prt-dl-row:hover {
  border-color: var(--prt-cyan);
  background: rgba(0, 255, 240, 0.08);
}
.prt-dl-row__main { display: flex; flex-direction: column; gap: 0.25rem; min-width: 0; }
.prt-dl-row__name {
  font-weight: 700;
  font-size: 1.125rem;
  color: var(--prt-text);
}
.prt-dl-row__desc { font-weight: 300; font-size: 0.9rem; color: var(--prt-text-muted); }
.prt-dl-row__size {
  margin-left: auto;
  font-weight: 500;
  font-size: 0.9375rem;
  color: var(--prt-cyan);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.prt-dl-row__btn { flex-shrink: 0; padding: 0.625rem 1.25rem; }
@media (max-width: 640px) {
  .prt-dl-row { flex-wrap: wrap; gap: 0.75rem; }
  .prt-dl-row__size { margin-left: 0; }
  .prt-dl-row__btn { width: 100%; }
}
```

### 5.9.4 Cajas desplegables / acordeones (PATRÓN ESTRELLA del despliegue)

En la página real cada bloque (**Editions**, **Direct Download**, **Torrent Download**,
**Resources**, y la FAQ) es una **caja-acordeón**: una cabecera clicable con un chevron
que rota, y al pulsar **despliega** su contenido (la lista de descargas). Pueden ir
**anidados** (una caja contiene otras cajas). Es el patrón que da ese efecto de "ir
abriendo cosas". Estilo de dibujado exacto de Parrot:

- **Caja:** `border: 1px solid #00B8DB4D`, `border-radius: 0.625rem` (10px), fondo transparente.
- **Cabecera:** fondo `linear-gradient(90deg, rgba(0,184,219,.1), rgba(43,127,255,.1))`,
  `min-height: 48px`, `padding: 16px`, título a la izquierda + chevron a la derecha
  (`justify-content: space-between`).
- **Chevron:** apunta a la derecha cerrado y **rota 90°** al abrir (`rotate(90deg)`).
- **Contenido:** `padding: 16px`, fondo `rgba(0,0,0,.3)`, hijos en columna con `gap: 16px`.
- **Filas internas:** `border: 1px solid #00B8DB33`, `border-radius: 0.625rem`, `padding: 8px 16px`.
- **Icono-box (opcional):** cuadrado con `linear-gradient(135deg, rgba(0,211,242,.2), rgba(43,127,255,.2))`,
  `border: 1px solid #00D3F24D`, `border-radius: 0.625rem`.

Se implementa con `<details>/<summary>` nativo (accesible y sin JS obligatorio); el JS
de 5.9.5 añade la animación de altura y el modo "solo una abierta".

```html
<!-- Caja externa: agrupa los desplegables de descarga -->
<details class="prt-acc" open>
  <summary class="prt-acc__summary">
    <span class="prt-acc__title">Download options</span>
    <svg class="prt-acc__chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor"
         stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>
  </summary>
  <div class="prt-acc__body">

    <!-- Caja interna 1: Direct Download (anidada) -->
    <details class="prt-acc" open>
      <summary class="prt-acc__summary">
        <span class="prt-acc__title">Direct Download</span>
        <svg class="prt-acc__chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor"
             stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>
      </summary>
      <div class="prt-acc__body">
        <div class="prt-acc__row">
          <span class="prt-acc__row-ico">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor"
                 stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/></svg>
          </span>
          <div class="prt-dl-row__main">
            <span class="prt-dl-row__name">ISO</span>
            <span class="prt-dl-row__desc">For bare metal, laptops, desktops and more</span>
          </div>
          <span class="prt-dl-row__size">7.8 GB</span>
          <a href="#" class="prt-btn prt-btn--primary prt-dl-row__btn">Download</a>
        </div>
        <!-- más filas: OVA, VMDK, QCOW2, UTM… -->
      </div>
    </details>

    <!-- Caja interna 2: Torrent Download (anidada, cerrada por defecto) -->
    <details class="prt-acc">
      <summary class="prt-acc__summary">
        <span class="prt-acc__title">Torrent Download</span>
        <svg class="prt-acc__chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor"
             stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>
      </summary>
      <div class="prt-acc__body"><!-- filas torrent --></div>
    </details>

  </div>
</details>
```

```css
.prt-acc {
  border: 1px solid var(--prt-border-mid);        /* #00B8DB4D */
  border-radius: var(--prt-radius-md);             /* 0.625rem = 10px */
  background: transparent;
  overflow: hidden;
  margin-bottom: 1rem;
}
.prt-acc__summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  min-height: 48px;
  padding: 16px;
  cursor: pointer;
  list-style: none;                                /* oculta el marcador nativo */
  background: linear-gradient(90deg, rgba(0,184,219,0.1) 0%, rgba(43,127,255,0.1) 100%);
  transition: min-height 150ms cubic-bezier(0.4,0,0.2,1),
              background-color 150ms cubic-bezier(0.4,0,0.2,1);
}
.prt-acc__summary::-webkit-details-marker { display: none; }   /* Safari/Chrome */
.prt-acc__summary:hover { background: linear-gradient(90deg, rgba(0,184,219,0.16) 0%, rgba(43,127,255,0.16) 100%); }
.prt-acc__title { font-weight: 500; font-size: 1rem; color: var(--prt-text); }
.prt-acc__chevron {
  width: 1.25rem;
  height: 1.25rem;
  flex-shrink: 0;
  color: var(--prt-cyan);
  transition: transform 150ms cubic-bezier(0.4,0,0.2,1);
}
.prt-acc[open] > .prt-acc__summary .prt-acc__chevron { transform: rotate(90deg); }
.prt-acc__body {
  padding: 16px;
  background: rgba(0, 0, 0, 0.30);                 /* #0000004D */
  display: flex;
  flex-direction: column;
  gap: 16px;
}
/* fila interna (cada item desplegado) */
.prt-acc__row {
  display: flex;
  align-items: center;
  gap: 1rem;
  border: 1px solid var(--prt-border-soft);        /* #00B8DB33 */
  border-radius: var(--prt-radius-md);
  padding: 8px 16px;
  color: var(--prt-text);
  transition: border-color .5s ease, background .35s ease;
}
.prt-acc__row:hover { border-color: var(--prt-cyan); background: rgba(0,255,240,0.08); }
.prt-acc__row-ico {
  display: grid;
  place-items: center;
  padding: 8px;
  flex-shrink: 0;
  border-radius: var(--prt-radius-md);
  border: 1px solid var(--prt-border-cyan);        /* #00D3F24D */
  background: linear-gradient(135deg, rgba(0,211,242,0.2) 0%, rgba(43,127,255,0.2) 100%);
  color: var(--prt-cyan);
}
```

### 5.9.5 JS del acordeón (animación de altura + "solo una abierta")

`<details>` ya despliega sin JS, pero no anima la altura. Este script añade la
transición suave estilo Material UI y, opcionalmente, cierra las demás cajas del mismo
grupo al abrir una (pásale el contenedor con `data-acc-exclusive`). Respeta las
convenciones de nombres del usuario.

```js
function fInitAccordions() {
  try {
    const cDuracion = 300;
    const aAcc = document.querySelectorAll(".prt-acc");
    const fAnimar = (pDetalle, pAbrir) => {
      const vBody = pDetalle.querySelector(":scope > .prt-acc__body");
      if (!vBody) return;
      const vAltura = vBody.scrollHeight;
      vBody.style.overflow = "hidden";
      if (pAbrir) {
        pDetalle.open = true;
        vBody.animate(
          [{ height: "0px", opacity: 0 }, { height: vAltura + "px", opacity: 1 }],
          { duration: cDuracion, easing: "cubic-bezier(0.4,0,0.2,1)" }
        );
      } else {
        const vAnim = vBody.animate(
          [{ height: vAltura + "px", opacity: 1 }, { height: "0px", opacity: 0 }],
          { duration: cDuracion, easing: "cubic-bezier(0.4,0,0.2,1)" }
        );
        vAnim.onfinish = () => { pDetalle.open = false; };
      }
    };
    aAcc.forEach((vDetalle) => {
      const vSummary = vDetalle.querySelector(":scope > .prt-acc__summary");
      if (!vSummary) return;
      vSummary.addEventListener("click", (pEvento) => {
        pEvento.preventDefault();
        const vAbrir = !vDetalle.open;
        const vGrupo = vDetalle.closest("[data-acc-exclusive]");
        if (vAbrir && vGrupo) {
          vGrupo.querySelectorAll(":scope > .prt-acc[open]").forEach((vOtro) => {
            if (vOtro !== vDetalle) fAnimar(vOtro, false);
          });
        }
        fAnimar(vDetalle, vAbrir);
      });
    });
  } catch (vError) {
    console.error("Error inicializando los acordeones:", vError);
  }
}
document.addEventListener("DOMContentLoaded", fInitAccordions);
```

### 5.9.6 Animación de entrada del panel (dos fases: bloque + cascada)

Al hacer clic en una pestaña, Parrot anima en **dos fases** (es justo el efecto que
hay que copiar):

1. **El bloque entero aparece junto** — `slideIn` (fade + `translateY(8px)`) de **900 ms**
   sobre todo el panel.
2. **Las cajas internas se dibujan rápido, una tras otra** (stagger) — cada caja con
   `slideIn` de ~**450 ms** y un `animation-delay` **incremental**.

Keyframe oficial (exacto de Parrot — `translateY(8px)`, no más):

```css
@keyframes prt-slide-in {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: translateY(0); }
}
```

Marca las cajas a escalonar con la clase `.prt-stagger` (card destacada, acordeones
Direct/Torrent, Resources…). El stagger **no** está en el CSS estático: se re-dispara
en cada cambio de pestaña, y la forma más robusta de hacerlo es la Web Animations API:

```js
function fAnimarEntrada(pPanel) {
  try {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const cFrames = [
      { opacity: 0, transform: "translateY(8px)" },
      { opacity: 1, transform: "translateY(0)" }
    ];
    // Fase 1 — el bloque entero, todo junto (900 ms)
    pPanel.animate(cFrames, { duration: 900, easing: "ease", fill: "both" });
    // Fase 2 — las cajas internas, rápidas y en cascada
    const aCajas = pPanel.querySelectorAll(".prt-stagger");
    aCajas.forEach((vCaja, vIndice) => {
      vCaja.animate(cFrames, {
        duration: 450,
        easing: "ease",
        delay: 120 + vIndice * 110,   // 120ms, 230ms, 340ms… → cascada
        fill: "both"
      });
    });
  } catch (vError) {
    console.error("Error animando la entrada del panel:", vError);
  }
}
```

Engánchalo en el `fActivar` de las pestañas (5.9.1), justo después de mostrar el panel
destino, y también en la carga inicial para el panel activo:

```js
// dentro de fActivar, tras marcar vPanel.hidden = false en el destino:
const vPanelActivo = document.getElementById(vDestino);
if (vPanelActivo) fAnimarEntrada(vPanelActivo);

// y al iniciar, para el panel visible de arranque:
const vInicial = document.querySelector(".prt-edpanel:not([hidden])");
if (vInicial) fAnimarEntrada(vInicial);
```

> El contraste de tiempos es la clave del efecto: **900 ms** el bloque (lento, todo
> junto) frente a **450 ms** las cajas (rápidas) con retardos cortos encadenados.

### 5.9.7 Color por edición (el panel adopta el color del icono de la pestaña)

Al seleccionar una pestaña, la **card destacada** (y, opcionalmente, las cajas/filas
del panel) se tiñe con el **color del icono de esa edición**: borde del color + fondo
en gradiente diagonal muy translúcido de ese mismo color. Mapeo **exacto** de Parrot:

| Edición       | Color (RGB)        | Borde card           | Fondo card (gradiente 135deg)                          |
|---------------|--------------------|----------------------|--------------------------------------------------------|
| Security      | `105, 225, 238`    | `2px solid #69E1EE60`| `rgba(105,225,238,.19) → rgba(105,225,238,.063)`       |
| Home          | `0, 255, 240`      | `2px solid #00FFF060`| `rgba(0,255,240,.19) → rgba(0,255,240,.063)`           |
| Hack The Box  | `159, 239, 0`      | `2px solid #9FEF0060`| `rgba(159,239,0,.19) → rgba(159,239,0,.063)`           |
| Spins         | `159, 239, 0`      | `2px solid #9FEF0060`| `rgba(159,239,0,.19) → rgba(159,239,0,.063)`           |
| Raspberry     | `197, 26, 74`      | `2px solid #C51A4A60`| `rgba(197,26,74,.19) → rgba(197,26,74,.063)`           |
| Special       | `255, 107, 157`    | `2px solid #FF6B9D60`| `rgba(255,107,157,.19) → rgba(255,107,157,.063)`       |

> `60` en hex = alpha ≈ 0.375. El gradiente va de `.19` a `.063` (muy sutil).

La forma limpia es una **CSS custom property `--ed-rgb`** que el JS actualiza al
cambiar de pestaña; la card (y lo que quieras teñir) la consume con `rgba(var(--ed-rgb), …)`:

```css
.prt-edpanel { --ed-rgb: 0, 255, 240; }   /* fallback cyan (Home) */

/* la card destacada toma el color de la edición activa */
.prt-edpanel .prt-card--featured {
  border: 2px solid rgba(var(--ed-rgb), 0.375);
  background: linear-gradient(135deg,
    rgba(var(--ed-rgb), 0.19) 0%, rgba(var(--ed-rgb), 0.063) 100%);
  box-shadow: var(--prt-elev-8), inset 0 0 0 1px rgba(var(--ed-rgb), 0.5);
}

/* (opcional) que las filas/cajas internas también tomen el tinte */
.prt-edpanel .prt-acc__row { border-color: rgba(var(--ed-rgb), 0.3); }
.prt-edpanel .prt-acc__row-ico {
  border-color: rgba(var(--ed-rgb), 0.4);
  background: linear-gradient(135deg, rgba(var(--ed-rgb), 0.25) 0%, rgba(43,127,255,0.15) 100%);
  color: rgb(var(--ed-rgb));
}
```

```js
const dColoresEdicion = {
  security: "105, 225, 238",
  home:     "0, 255, 240",
  htb:      "159, 239, 0",
  spins:    "159, 239, 0",
  rpi:      "197, 26, 74",
  special:  "255, 107, 157"
};
// dentro de fActivar, tras conocer el panel destino (vDestino = "ed-<key>"):
const vKey = vDestino.replace(/^ed-/, "");
const vRgb = dColoresEdicion[vKey] || "0, 255, 240";
vPanelActivo.style.setProperty("--ed-rgb", vRgb);
```

> Refinamiento avanzado de Parrot: cada **item de descarga** (info[].background) tiene
> además su propio gradiente de 3 paradas relacionado con la edición (p. ej. Raspberry:
> `rgba(251,44,54,.2) → rgba(246,51,154,.1) → transparent`). Para clonarlo, define un
> segundo par de color por edición y aplícalo al fondo de cada `.prt-acc__row`.

## 5.10 FAQ (acordeón — como en Parrot — o lista plana)

En Parrot la FAQ son **cajas-acordeón** (usa el componente 5.9.4: `<details class="prt-acc">`
con la pregunta en el `summary` y la respuesta en el `body`). La variante de **lista
plana** de abajo sigue siendo válida para diseños más sobrios.

```html
<section class="prt-section" id="faq">
  <div class="prt-section__inner prt-faq">
    <h2 class="prt-h2">Questions &amp; Answers</h2>
    <div class="prt-faq__item">
      <h4 class="prt-faq__q">¿Cómo verifico la integridad de la imagen?</h4>
      <p class="prt-faq__a">Descarga el fichero de hashes y la firma, y compara
        con <code class="prt-code">sha256sum</code>…</p>
    </div>
    <!-- más items -->
  </div>
</section>
```

```css
.prt-faq__item { padding: 1.5rem 0; border-bottom: 1px solid var(--prt-border); }
.prt-faq__q {
  font-weight: 700;
  font-size: 1.125rem;
  color: var(--prt-cyan);
  margin: 0 0 0.5rem;
}
.prt-faq__a {
  font-weight: 300;
  font-size: 1rem;
  line-height: 1.7;
  color: var(--prt-text-muted);
  margin: 0;
}
.prt-code {
  font-family: "Courier New", monospace;
  font-size: 0.9em;
  background: var(--prt-surface-hi);
  border: 1px solid var(--prt-border);
  border-radius: 4px;
  padding: 0.1rem 0.4rem;
  color: var(--prt-cyan-soft);
}
```

## 5.11 FOOTER multi-columna

```html
<footer class="prt-footer">
  <div class="prt-footer__inner">
    <div class="prt-footer__brand">
      <a href="/" class="prt-logo">
        <img src="parrot-logo.svg" alt="Parrot" class="prt-logo__img">
        <span class="prt-logo__text">Parrot<span class="prt-logo__os">OS</span></span>
      </a>
      <p class="prt-footer__tag">Free, open-source, trusted by security professionals.</p>
    </div>
    <nav class="prt-footer__col">
      <h5 class="prt-footer__h">Editions</h5>
      <a href="#">Home</a><a href="#">Security</a><a href="#">Hack The Box</a>
      <a href="#">Raspberry Pi</a><a href="#">Docker</a><a href="#">WSL</a>
    </nav>
    <nav class="prt-footer__col">
      <h5 class="prt-footer__h">Resources</h5>
      <a href="#">Blog</a><a href="#">Community</a>
      <a href="#">Documentation</a><a href="#">How it works</a>
    </nav>
    <nav class="prt-footer__col">
      <h5 class="prt-footer__h">About</h5>
      <a href="#">Team</a><a href="#">Partners</a><a href="#">Donate</a>
    </nav>
  </div>
  <div class="prt-footer__bottom">
    <span>© 2026 Parrot Security. Warrant Canary · Privacy Policy</span>
    <div class="prt-footer__social"><!-- iconos Discord, X, Telegram… --></div>
  </div>
</footer>
```

```css
.prt-footer {
  position: relative;
  z-index: 1;
  border-top: 1px solid var(--prt-border);
  background: rgba(10, 1, 24, 0.6);
  padding: 4rem 2rem 2rem;
  box-shadow: var(--prt-shadow-top);
}
.prt-footer__inner {
  max-width: 1200px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: 1.5fr repeat(3, 1fr);
  gap: 2rem;
}
.prt-footer__tag {
  font-weight: 300;
  color: var(--prt-text-muted);
  margin: 1rem 0 0;
  max-width: 22ch;
}
.prt-footer__h {
  font-weight: 700;
  font-size: 0.8rem;
  text-transform: uppercase;
  color: var(--prt-text);
  margin: 0 0 1rem;
}
.prt-footer__col { display: flex; flex-direction: column; gap: 0.625rem; }
.prt-footer__col a {
  font-weight: 300;
  font-size: 0.9375rem;
  color: var(--prt-text-muted);
  transition: color .25s ease;
}
.prt-footer__col a:hover { color: var(--prt-cyan); }
.prt-footer__bottom {
  max-width: 1200px;
  margin: 3rem auto 0;
  padding-top: 1.5rem;
  border-top: 1px solid var(--prt-border);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
  font-size: 0.875rem;
  color: var(--prt-text-dim);
}
@media (max-width: 800px) {
  .prt-footer__inner { grid-template-columns: 1fr 1fr; }
}
```

---

## 5.12 Pasos numerados (sección «cómo funciona»)

Las cajas **01–04** de `how-it-works` (Choose Your Edition → Download & Verify → Install
or Run Live → Customize & Update): cajas glass con un **número grande cyan** arriba.
Aparecen **una tras otra** al hacer scroll (usa `.prt-reveal-group` + `.prt-reveal`, 6.2).

```html
<section class="prt-section" id="getting-started">
  <div class="prt-section__inner">
    <h2 class="prt-h2">Getting Started</h2>
    <div class="prt-steps prt-reveal-group">
      <article class="prt-step prt-reveal">
        <span class="prt-step__num">01</span>
        <h3 class="prt-step__title">Choose Your Edition</h3>
        <p class="prt-step__desc">Elige Security, Home o la edición que encaje con tu flujo.</p>
      </article>
      <article class="prt-step prt-reveal">
        <span class="prt-step__num">02</span>
        <h3 class="prt-step__title">Download &amp; Verify</h3>
        <p class="prt-step__desc">Descarga la imagen y verifica su hash y su firma.</p>
      </article>
      <article class="prt-step prt-reveal">
        <span class="prt-step__num">03</span>
        <h3 class="prt-step__title">Install or Run Live</h3>
        <p class="prt-step__desc">Instálalo en disco o arráncalo en vivo desde un USB.</p>
      </article>
      <article class="prt-step prt-reveal">
        <span class="prt-step__num">04</span>
        <h3 class="prt-step__title">Customize &amp; Update</h3>
        <p class="prt-step__desc">Personaliza el escritorio y mantén el sistema al día.</p>
      </article>
    </div>
  </div>
</section>
```

```css
.prt-steps {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1.5rem;
}
@media (max-width: 900px) { .prt-steps { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 560px) { .prt-steps { grid-template-columns: 1fr; } }
.prt-step {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  padding: 16px;
  border: 1px solid var(--prt-border-soft);    /* #00B8DB33 */
  border-radius: var(--prt-radius-lg);          /* 0.875rem */
  background: linear-gradient(135deg, rgba(26,26,46,0.5) 0%, rgba(22,33,62,0.5) 100%);
  transition: border-color .5s ease;
}
.prt-step:hover { border-color: var(--prt-cyan); }
.prt-step__num {
  font-size: 3.75rem;             /* 60px — número grande (valor de Parrot) */
  font-weight: 700;
  line-height: 1;
  color: var(--prt-cyan);          /* #00FFF0 */
}
.prt-step__title { font-weight: 700; font-size: 1.125rem; color: var(--prt-text); margin: 0; }
.prt-step__desc {
  font-weight: 300;
  font-size: 0.9375rem;
  line-height: 1.6;
  color: var(--prt-text-muted);
  margin: 0;
}
```

> Firma de la sección: **número grande cyan** + caja glass de borde `#00B8DB33` + la
> **cascada** al entrar en pantalla (6.2). En el original cada caja mide `max-width: 17.75rem`.

---

# 6. Efectos y animaciones

## 6.1 slideIn (entrada — la única animación nativa del sitio)

```css
@keyframes prt-slide-in {
  from { opacity: 0; transform: translateY(8px); }   /* 8px exacto de Parrot */
  to   { opacity: 1; transform: translateY(0); }
}
.prt-animate { animation: prt-slide-in 900ms ease both; }
```

Aplícala a hero shots, cards y bloques al entrar. Para el **stagger** de cajas al
cambiar de pestaña, ver 5.9.6 (`fAnimarEntrada`): bloque a 900 ms + cajas a 450 ms con
`animation-delay` incremental.

## 6.2 Reveal on scroll, con stagger (cajas que aparecen una tras otra)

Es el efecto de las **4 cajas de "cómo funciona"**: cuando el grupo entra en pantalla,
sus cajas se dibujan **una detrás de otra** (mismo `slideIn` con `animation-delay`
incremental). Marca el contenedor con `.prt-reveal-group` y cada caja con `.prt-reveal`;
para un elemento suelto usa `.prt-reveal--solo`.

```css
.prt-reveal { opacity: 0; }
.prt-reveal.is-in { animation: prt-slide-in 600ms ease both; }
```

```js
function fInitReveal() {
  try {
    const cPaso = 120;   // ms entre cajas (la cascada)
    const vReducir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const vObserver = new IntersectionObserver((aEntradas, pObs) => {
      aEntradas.forEach((vEntrada) => {
        if (!vEntrada.isIntersecting) return;
        const aHijos = vEntrada.target.querySelectorAll(".prt-reveal");
        const aLista = aHijos.length ? aHijos : [vEntrada.target];
        aLista.forEach((vHijo, vIndice) => {
          vHijo.style.animationDelay = vReducir ? "0ms" : (vIndice * cPaso) + "ms";
          vHijo.classList.add("is-in");
        });
        pObs.unobserve(vEntrada.target);
      });
    }, { threshold: 0.2 });
    document.querySelectorAll(".prt-reveal-group, .prt-reveal--solo")
      .forEach((vEl) => vObserver.observe(vEl));
  } catch (vError) {
    console.error("Error en el reveal on scroll:", vError);
  }
}
document.addEventListener("DOMContentLoaded", fInitReveal);
```

> El `animation-delay` incremental (`0ms`, `120ms`, `240ms`, `360ms`…) es lo que hace
> que las cajas 01→02→03→04 se dibujen en cascada al entrar en el viewport.

## 6.3 Navbar al hacer scroll

```js
const vNav = document.getElementById("nav");
const fOnScroll = () => vNav.classList.toggle("scrolled", window.scrollY > 20);
window.addEventListener("scroll", fOnScroll, { passive: true });
fOnScroll();
```

## 6.4 Contadores animados (stats)

```js
function fAnimarContador(pEl, pDestino, pSufijo) {
  try {
    const cDuracion = 1600;
    let vInicio = null;
    const fPaso = (pTimestamp) => {
      if (!vInicio) vInicio = pTimestamp;
      const vProgreso = Math.min((pTimestamp - vInicio) / cDuracion, 1);
      const vValor = Math.floor(vProgreso * pDestino);
      pEl.textContent = "+" + vValor + pSufijo;
      if (vProgreso < 1) requestAnimationFrame(fPaso);
    };
    requestAnimationFrame(fPaso);
  } catch (vError) {
    pEl.textContent = "+" + pDestino + pSufijo;
  }
}
```

> Las transiciones de hover usan SIEMPRE la curva Material:
> `cubic-bezier(0.4, 0, 0.2, 1)`. Para bordes de card: `border-color .5s ease`.

---

# 7. Scrollbar y selección

```css
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-track { background: var(--prt-bg-1); }
::-webkit-scrollbar-thumb {
  background: rgba(0, 184, 219, 0.4);
  border-radius: 5px;
}
::-webkit-scrollbar-thumb:hover { background: rgba(0, 255, 240, 0.6); }
::selection { background: rgba(0, 255, 240, 0.25); color: #fff; }
html { scroll-behavior: smooth; }
```

---

# 8. Iconografía

Usar **Lucide Icons** (https://lucide.dev), `stroke-width: 2`, `fill: none`,
color `currentColor` (heredado, normalmente `--prt-cyan` dentro de los icon-box).
Iconos típicos del dominio Parrot:

- `shield`, `shield-check`, `lock` → seguridad
- `download`, `hard-drive`, `disc` → descargas/imágenes
- `terminal`, `code` → herramientas/CLI
- `feather` o `bird` → guiño a la marca (loro)
- `cpu`, `box`, `layers` → modularidad/arquitectura
- `cloud`, `rocket` → cloud-ready
- `book-open`, `life-buoy` → docs/soporte
- `github`, `gitlab`, `heart` → comunidad/contribución

Tamaños: `1rem` en meta, `1.25rem` en links, `1.5rem` en icon-box de card.

> El **logo** es el loro de Parrot. Usa el SVG oficial si está disponible; si no,
> el icono `feather`/`bird` de Lucide en cyan como sustituto temporal.

---

# 9. Layout y espaciado

- `max-width` del contenedor: **1200px** (secciones de contenido) o **1280px** (nav).
- `padding-inline`: `1.25rem` mobile / `2rem` desktop.
- `padding-block` de sección: `4rem` mobile / `6rem` desktop.
- Grid de cards: 1 col mobile → 2 col tablet → 3–4 col desktop.
- Gap estándar entre cards: `1.5rem`. Entre filas de descarga: `0.75rem`.
- Radio por defecto de card: `0.875rem`. De botón/input: `4px`–`0.625rem`.
- Las cards y secciones "respiran": padding interno generoso (`1.75rem`+ en cards).

---

# 10. Restricciones críticas (NO NEGOCIABLES)

- ❌ **NUNCA** usar fondo negro puro (`#000`) como base. El fondo es SIEMPRE el
  degradado violeta `#0A0118 → #0F0A1E → #0A0118`.
- ❌ **NUNCA** usar otro cyan que no sea la escala oficial. El acento estrella es
  `#00FFF0`; sus compañeros son `#69E1EE`, `#00D3F2`, `#00B8DB`, `#02ABB5`.
- ❌ **NUNCA** usar `letter-spacing` ancho (`0.1em`+) en mayúsculas. Parrot es limpio,
  el tracking es normal (0) o ligeramente negativo en títulos grandes.
- ❌ **NUNCA** poner títulos enteros en UPPERCASE. Solo micro-labels ≤ 0.8rem.
- ❌ **NUNCA** usar tipografías de terminal/monospace para texto general (solo en
  `<code>`). La fuente es Inter.
- ❌ **NUNCA** usar rojo carmín (`#C51A4A`) ni verde (`#9FEF00`) como color dominante;
  son acentos puntuales de edición (Raspberry / Hack The Box).
- ❌ **NUNCA** usar glows cyan exagerados (estilo neón hacker). El glow es **sutil**
  (`rgba(0,255,240,0.15)`), reservado a hover y al glow radial inferior.
- ❌ **NUNCA** usar sombras con tinte de color saturado. Las sombras son **negras**
  estilo Material UI (`rgba(0,0,0,0.2/0.14/0.12)`); el color va en bordes y glows.
- ❌ **NUNCA** usar bordes gruesos por defecto: `1px` translúcido cyan; `2px #00FFF0`
  solo en la card destacada.
- ❌ **NUNCA** usar `border-radius` < 4px en botones ni > 16px en cards (las pills sí
  llegan a 85px).
- ❌ **NUNCA** mezclar Bootstrap o iconos de otra familia que no sea Lucide.
- ❌ **NUNCA** usar emojis decorativos.

- ✅ **SIEMPRE** declarar todas las CSS variables del bloque `:root`.
- ✅ **SIEMPRE** poner el fondo degradado violeta + capa `.prt-bg-fx` (dot grid + glow).
- ✅ **SIEMPRE** usar Inter, con peso base 300 y peso de UI 500.
- ✅ **SIEMPRE** dar a la palabra clave del título un gradiente de texto cyan.
- ✅ **SIEMPRE** usar el botón primario con gradiente `#00FFF0 → #02ABB5` + shimmer.
- ✅ **SIEMPRE** dar a las cards fondo glass violáceo, borde cyan translúcido, radio
  `0.875rem` y hover que ilumina el borde a `#00FFF0`.
- ✅ **SIEMPRE** usar `#8799B5` para el texto secundario/descriptivo.
- ✅ **SIEMPRE** usar transiciones Material `cubic-bezier(0.4, 0, 0.2, 1)` y
  `border-color .5s ease` en hover de cards.
- ✅ **SIEMPRE** respetar `prefers-reduced-motion`.

---

# 11. Accesibilidad y reducción de movimiento

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

- Contraste: el texto principal es blanco sobre violeta oscuro (AA cumplido). El
  texto `--prt-text-muted` (#8799B5) solo para secundario, nunca para texto crítico
  pequeño sobre fondo claro.
- El cyan `#00FFF0` sobre violeta tiene gran contraste: ideal para acentos y links.
- Estados de foco visibles: `outline` cyan en navegación por teclado.

```css
:focus-visible {
  outline: 2px solid var(--prt-cyan);
  outline-offset: 2px;
  border-radius: var(--prt-radius-sm);
}
```

---

# 12. Plantilla base lista para copiar (HTML mínimo viable)

```html
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Parrot — Tagline</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:ital,opsz,wght@0,14..32,100..900;1,14..32,100..900&family=Poppins:wght@400;500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <div class="prt-bg-fx" aria-hidden="true"></div>

  <nav class="prt-nav" id="nav"><!-- ver 5.1 --></nav>

  <main>
    <header class="prt-hero"><!-- ver 5.5 --></header>

    <section class="prt-section" id="why">
      <div class="prt-section__inner">
        <h2 class="prt-h2">Why Parrot?</h2>
        <div class="prt-grid prt-grid--3"><!-- prt-card x N (ver 5.6) --></div>
      </div>
    </section>

    <section class="prt-section prt-stats"><!-- ver 5.8 --></section>

    <section class="prt-section" id="editions"><!-- ver 5.7 --></section>

    <section class="prt-section" id="download"><!-- ver 5.9 (MAGISTRAL) --></section>

    <section class="prt-section" id="faq"><!-- ver 5.10 --></section>
  </main>

  <footer class="prt-footer"><!-- ver 5.11 --></footer>

  <script src="app.js"></script>
</body>
</html>
```

---

# 13. Checklist final antes de entregar

- [ ] ¿El fondo es el degradado violeta `#0A0118 → #0F0A1E → #0A0118` (no negro puro)?
- [ ] ¿Está la capa `.prt-bg-fx` con dot grid + glow radial cyan inferior?
- [ ] ¿La fuente es Inter (peso base 300, UI 500, títulos 700) SIN letter-spacing ancho?
- [ ] ¿La palabra clave del título principal usa gradiente de texto cyan?
- [ ] ¿El botón primario es gradiente `#00FFF0 → #02ABB5` con barrido shimmer blanco?
- [ ] ¿Las cards son glass violáceas, borde `#00B8DB33`, radio `0.875rem`, hover a `#00FFF0`?
- [ ] ¿Hay al menos una card destacada con `2px solid #00FFF0` + borde interno `#00D3F280`?
- [ ] ¿El texto secundario usa `#8799B5`?
- [ ] ¿Las sombras son negras estilo Material UI (no glows de color saturado)?
- [ ] ¿El selector de descarga abre con una **barra de pestañas de ediciones** (Security,
      Home, Hack The Box, Spins, Raspberry, Special), con la activa en gradiente azul→cyan
      + borde interno cyan y las inactivas transparentes, y cambian el panel al hacer clic?
- [ ] ¿El selector de descarga tiene card de edición destacada + bloques Direct/Torrent
      + filas de formato (ISO/OVA/VMDK/QCOW2/UTM) con nombre, descripción, tamaño y botón?
- [ ] ¿Los bloques (Direct/Torrent/Resources/FAQ) son **cajas-acordeón** desplegables
      (borde cyan `#00B8DB4D` + radio 10px, cabecera con gradiente 90deg cyan→azul, chevron
      que rota 90° al abrir, contenido con fondo `rgba(0,0,0,.3)`), anidables y animadas?
- [ ] ¿Al cambiar de pestaña, el panel anima en **dos fases** (bloque junto 900ms +
      cajas en cascada 450ms con retardo incremental)?
- [ ] ¿La **card destacada** (y opcionalmente las cajas) adopta el **color del icono de
      la edición** activa vía `--ed-rgb` (Security/Home cyan, HTB/Spins verde, Raspberry
      rojo, Special rosa), con borde `rgba(color,.375)` y fondo `rgba(color,.19→.063)`?
- [ ] ¿Las secciones de pasos (estilo «cómo funciona») usan cajas glass con **número
      grande cyan** (`3.75rem`) que aparecen **en cascada** al hacer scroll (`.prt-reveal-group`)?
- [ ] ¿El badge de versión (v7.2) está presente y en pill cyan?
- [ ] ¿La FAQ es lista plana (pregunta cyan + respuesta), no acordeón?
- [ ] ¿El footer es multi-columna (Editions / Resources / About) + social + canary?
- [ ] ¿La scrollbar y la selección de texto son cyan translúcido?
- [ ] ¿Los acentos de marca (raspberry `#C51A4A`, HTB green `#9FEF00`) se usan SOLO como
      toque puntual, sin dominar?
- [ ] ¿Las transiciones usan `cubic-bezier(0.4,0,0.2,1)` y los bordes `.5s ease`?
- [ ] ¿Se respeta `prefers-reduced-motion` y hay `:focus-visible` cyan?
- [ ] ¿Las palabras en español llevan sus tildes correctas?
- [ ] ¿La indentación es de **2 espacios** en TODO el código generado?
- [ ] ¿El JavaScript cumple las convenciones de nombres (`vNombre`, `cNombre`,
      `fNombre`, `pParametro`, `aLista`, `dDiccionario`) y usa try/catch donde aplica?

Si todos los puntos están marcados, el resultado será **indistinguible** del estilo
de Parrot Security. Si falta alguno, **no entregar**; arreglarlo antes.

---

# 14. Nota sobre la sección de documentación (`/docs/`)

La sección `parrotsec.org/docs/` usa un **tema distinto** (estilo Docusaurus, con
acentos naranja `#FF6A29` / ámbar `#FFB036` / azul `#50B2FF` y fondos más claros para
lectura). **No** forma parte de esta estética principal. Si el usuario pide
explícitamente "estilo docs de Parrot", trátalo como un tema de documentación aparte
(sidebar de navegación, contenido tipográfico ancho, code blocks). Para todo lo demás
—landing, descargas, herramientas, marketing— aplica el sistema cyan/violeta descrito
en esta skill.

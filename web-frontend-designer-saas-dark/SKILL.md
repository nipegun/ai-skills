---
name: web-frontend-designer-saas-dark
description: >
  Use this skill when the user asks to build a dark-mode SaaS dashboard, analytics
  platform, fintech UI, or any professional web interface with dark aesthetic. Triggers
  include: mentions of "dark dashboard", "SaaS UI", "analytics panel", "fintech design",
  "dark mode", "KPI cards", "sidebar layout", or requests for admin panels, monitoring
  dashboards, or data-rich web apps with a modern dark theme. Generates production-grade,
  visually distinctive code (HTML/CSS/JS or React) with glassmorphism, purple-blue gradients,
  sidebar navigation, charts, and KPI components. Do NOT use for light-theme UIs, landing
  pages without dashboard structure, or generic form-based pages.
---

This skill guides the creation of production-grade, dark-mode SaaS dashboards with a modern
fintech / analytics aesthetic. The output must feel like a real product — not a template.

The user provides a description of the dashboard, its purpose, data to display, or components
needed. They may also provide a color preference, industry context, or specific layout hints.

---

## Design Identity

Commit to a **dark professional SaaS** aesthetic with these non-negotiable pillars:

- **Fondo**: Azul muy oscuro (`#050d1a`, `#080f1f`) o negro profundo. Nunca gris plano.
- **Tarjetas (Cards)**: Bordes redondeados (`border-radius: 16px+`), fondo semitransparente con glassmorphism sutil (`background: rgba(255,255,255,0.04)`, `backdrop-filter: blur`), borde interior tenue (`border: 1px solid rgba(255,255,255,0.07)`).
- **Gradientes**: Púrpura → azul (`#7c3aed → #2563eb`). Usarlos en acentos, badges, CTAs y líneas decorativas. No en fondos enteros.
- **Tipografía**: Fuente display característica (ej: `Sora`, `DM Sans`, `Outfit`, `Plus Jakarta Sans`). Nunca Inter, Roboto ni Arial. Pesos 300/400/600/700 para jerarquía clara.
- **Contraste**: Métricas y cifras clave en blanco puro o con acento de color. Textos secundarios en `rgba(255,255,255,0.45)`.
- **Sombras**: Suaves, con color: `box-shadow: 0 8px 32px rgba(124,58,237,0.12)`.
- **Glassmorphism**: Ligero y funcional — solo en cards y modales. No saturar toda la UI.

**Tono estético elegido**: Refinado-minimalista con profundidad. Similar a Linear, Vercel Analytics o Stripe Dashboard. Memorable por su uso del espacio y la jerarquía, no por la decoración.

---

## Layout Structure

Implementar siempre este layout base:

```
┌─────────────────────────────────────────────────┐
│  SIDEBAR FIJA (240px)  │  HEADER SUPERIOR        │
│  ─────────────────────  │  ─────────────────────  │
│  Logo / Brand          │  Search global          │
│  Nav items con iconos  │  Notificaciones / Avatar │
│  [Buscador interno]    │                         │
│                        │  CONTENIDO PRINCIPAL    │
│                        │  ─────────────────────  │
│                        │  KPI Cards (grid)       │
│  [Logout] al fondo     │  Charts / Gráficos      │
│                        │  Actividad / Tablas     │
└─────────────────────────────────────────────────┘
```

- Sidebar fija a la izquierda, `position: fixed` o sticky en flex.
- Header con `backdrop-filter` para efecto de profundidad al hacer scroll.
- Main content con scroll independiente.
- Grid de KPIs: 4 columnas en desktop, 2 en tablet, 1 en móvil.

---

## Componentes Obligatorios

### 1. Sidebar
- Logo o nombre del producto arriba
- Items de navegación con iconos SVG o librería (Lucide, Heroicons)
- Ítem activo: fondo con gradiente sutil o borde izquierdo de color acento
- Buscador interno (`input` con icono de lupa, fondo oscuro, sin bordes agresivos)
- Logout al fondo con icono y texto, separado visualmente del nav principal

### 2. Header Superior
- Título de sección actual
- Barra de búsqueda global (opcional si ya hay en sidebar)
- Botones de acción principales: `"Create Report"`, `"Export Data"` — estilo filled con gradiente
- Avatar del usuario con dropdown

### 3. KPI Cards
- Mínimo 4 tarjetas: Usuarios activos, Ingresos, Suscripciones, Tasa de conversión (u otras según contexto)
- Cada card: icono de color, cifra grande en blanco, label secundario, variación porcentual con color (verde/rojo)
- Micro-animación de entrada (fade + slide-up)

### 4. Gráfico de Líneas
- Área bajo la línea con gradiente vertical semitransparente
- Eje X con fechas o periodos
- Línea suave (`stroke-linecap: round`), color púrpura o azul
- Usar `Chart.js`, `Recharts` o SVG puro según el framework

### 5. Gráfico de Barras
- Barras redondeadas en la punta (`border-radius` superior)
- Colores con gradiente por barra o paleta de acentos
- Tooltip elegante en hover

### 6. Sección de Actividad Reciente
- Lista de eventos/transacciones con avatar, descripción, timestamp y badge de estado
- Alternancia sutil de fondo entre filas
- Scroll interno si hay muchos items

---

## Restricciones Críticas

- ❌ No usar Bootstrap por defecto ni sus clases utilitarias como base
- ❌ No usar layouts planos sin jerarquía visual (todo al mismo nivel de contraste)
- ❌ No neumorphism exagerado (sin sombras dobles y extruidas en todos los elementos)
- ❌ No fondos grises neutros (`#1a1a1a` sin matiz) — siempre con tinte azul/oscuro
- ❌ No fuentes genéricas: Inter, Roboto, Arial, system-ui como única opción
- ✅ Priorizar CSS custom properties para toda la paleta y tipografía
- ✅ Hover states suaves (`transition: all 0.2s ease`)
- ✅ Responsive obligatorio: sidebar colapsable en móvil (hamburger o bottom nav)
- ✅ El diseño debe parecer un producto real, no una demo de librería

---

## Paleta de Referencia (CSS Variables)

```css
:root {
  --bg-base:        #060d1a;
  --bg-surface:     #0d1627;
  --bg-elevated:    #111d30;
  --border-subtle:  rgba(255, 255, 255, 0.07);
  --accent-primary: #7c3aed;
  --accent-blue:    #2563eb;
  --accent-cyan:    #06b6d4;
  --text-primary:   #f1f5f9;
  --text-secondary: rgba(241, 245, 249, 0.45);
  --success:        #10b981;
  --danger:         #ef4444;
  --warning:        #f59e0b;
  --gradient-main:  linear-gradient(135deg, #7c3aed, #2563eb);
  --shadow-card:    0 8px 32px rgba(124, 58, 237, 0.10);
  --radius-card:    16px;
  --radius-btn:     10px;
}
```

---

## Motion & Interacción

- Cards: `opacity 0 → 1` + `translateY(12px → 0)` al cargar, con `animation-delay` escalonado
- Sidebar items: highlight con transición de fondo suave en hover
- Botones: `transform: translateY(-1px)` + `box-shadow` intensificado en hover
- Gráficos: animación de entrada (draw o fade)
- Evitar animaciones que duren más de 400ms salvo en transiciones de página

---

## Checklist de Calidad

Antes de entregar el código, verificar:

- [ ] ¿El fondo tiene matiz azul oscuro real, no gris plano?
- [ ] ¿Las cards tienen glassmorphism + borde sutil visible?
- [ ] ¿Los gradientes están presentes en acentos y CTAs?
- [ ] ¿La tipografía tiene jerarquía clara (display / body / label)?
- [ ] ¿El sidebar tiene buscador y logout en el fondo?
- [ ] ¿Hay al menos un gráfico de líneas y uno de barras funcionales?
- [ ] ¿El diseño es responsive y el sidebar se comporta bien en móvil?
- [ ] ¿Los hover states tienen transición suave?
- [ ] ¿El resultado parece un producto SaaS real?

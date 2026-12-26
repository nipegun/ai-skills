# Fuentes y licencias de Web Frontend Designer

Las referencias enlazan a las revisiones concretas empleadas para preparar la skill. Los comandos locales trabajan con los archivos de esta carpeta. No consultan las ramas remotas durante su ejecución.

## UI UX Pro Max

[Next Level Builder, UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/80fd422b1306cf0f0680810561858a2c22d9f877/src/ui-ux-pro-max) · [MIT](licenses/ui-ux-pro-max.txt) · Copyright (c) 2024 Next Level Builder.

Los CSV en `data/` y `data/stacks/` proceden de su directorio `data`. Se han seleccionado los catálogos de diseño y doce tecnologías web. En `scripts/catalog.py` se ha adaptado la clasificación BM25 de `scripts/core.py` con búsquedas por dominio y equivalencias en español. La combinación de perfiles, criterios y paletas en `fProfile` adapta el enfoque de `scripts/design_system.py`. Se excluyen los instaladores, la persistencia automática y los catálogos de plataformas nativas.

## Impeccable

[Paul Bakaus, Impeccable](https://github.com/pbakaus/impeccable/tree/6acba24cd13095ba31c5e0d0237d6dadce9df19f) · [Apache License 2.0](licenses/impeccable.txt) · Copyright 2025 Paul Bakaus.

`scripts/palette.py` adapta las conversiones de color y los cálculos de luminancia y contraste de `crates/foundation/src/color.rs` a Python para colores opacos. `SKILL.md`, `scripts/designer.py` y las guías de dirección, implementación y revisión reorganizan en español los modos de uso y criterios de `skill/reference/`. El flujo de trabajo se ha simplificado para funcionar sin el ejecutable, la extensión de navegador ni servicios externos. Los componentes de terceros de la extensión y las guías de iOS y Android descritos en el [aviso de origen](https://github.com/pbakaus/impeccable/blob/6acba24cd13095ba31c5e0d0237d6dadce9df19f/NOTICE.md) no se incluyen.

## Frontend Design

[Anthropic, Frontend Design](https://github.com/anthropics/skills/tree/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/frontend-design) · [Apache License 2.0](licenses/frontend-design.txt).

Se adapta la metodología de `SKILL.md` en la guía principal y en `references/direction.md`. La composición parte del contenido, compara alternativas y revisa la identidad y el lenguaje de la interfaz. Se añaden ejemplos propios de pantallas operativas y de lectura.

## Web Design Guidelines

[Vercel Labs, Web Design Guidelines](https://github.com/vercel-labs/agent-skills/tree/18e8440f8e9eebe072fe1617bf19af957e942a97/skills/web-design-guidelines) · [MIT](licenses/web-interface-guidelines.txt) · Copyright (c) 2025 Vercel Labs.

Su archivo `references/command.md` corresponde a la [revisión fijada de Web Interface Guidelines](https://github.com/vercel-labs/web-interface-guidelines/blob/434b7f91364665f2f733b310ec54809bf8f37937/command.md). Los criterios técnicos y el formato de hallazgos por ubicación se han reorganizado en `references/review.md` y `references/implementation.md`. Se han separado las preferencias estilísticas de los requisitos de accesibilidad y se han añadido prioridades según el efecto sobre la tarea.

## Hallmark

[Hallmark contributors, Hallmark](https://github.com/nutlope/hallmark/tree/04977e15f3dfd6ee4b74c887dac3eb52665d6c92/skills/hallmark) · [MIT](licenses/hallmark.txt) · Copyright (c) 2026 Hallmark contributors.

`data/themes.json` combina una selección de campos de `references/themes/index.json` y de las declaraciones CSS de los 50 temas de ese mismo directorio. `scripts/catalog.py` y `scripts/palette.py` adaptan la diversidad de candidatos y el cálculo de contraste de `scripts/theme.mjs`, sin sorteo ni historial. Se han añadido roles de color compartidos con las paletas de producto. Las guías adaptan los criterios de composición, material real y estados de interacción.

Los nombres de familias, bibliotecas y recursos incluidos en los catálogos sirven como referencias. No se distribuyen fuentes, fotografías, iconos binarios ni las bibliotecas mencionadas. Conserva los avisos y las licencias correspondientes al redistribuir los materiales incluidos.

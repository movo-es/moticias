# Capacidad: páginas legales

Código: `src/ghost_legales.py`, `verticals/movilidad.json → paginas_legales`. Textos: `docs/legal/`.

## Requisito: se publican desde el repositorio y con permiso
«Aviso legal», «Privacidad», «Cookies» y «Cómo trabajamos» se publican desde `docs/legal/*.md`, con su fecha de versión. Las enciende el editor jefe con su sí al texto (`activo`); encendidas desde el 22-12-2026 (decisión de Rainer). Los párrafos y los títulos se ven separados, como en las noticias (`m.js`, apartado 12).

#### Escenario: apagadas
- CUANDO `activo` es falso
- ENTONCES no se publica ninguna página y el pie de moticias.com no enlaza a ellas.

#### Escenario: encendidas
- CUANDO `activo` es verdadero y un texto cambia
- ENTONCES el cron `ghost_al_dia` rehace esa página y el pie las enlaza todas.

## Requisito: dicen lo que se hace
Ningún texto promete un plazo, un envío o una herramienta que no exista.

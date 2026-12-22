## ADDED Requirements

### Requirement: El título y la descripción para buscadores de `data/` llegan a la web
El cron `ghost_al_dia` SHALL comparar, en cada pasada sin edición pendiente, el título y la descripción para buscadores de cada pieza publicada en Ghost con los de `data/articles/` y republicar las que no coincidan, como mucho 20 por pasada, desde la versión de `main` y sin tocar el estado ni el destacado de la portada (22-12-2026, cambio `seo-que-llega-a-la-web`).

#### Scenario: Una tarea sube fichas para buscadores al repositorio
- **WHEN** una tarea deja en `main` un `seo_title` o `seo_description` nuevos en una pieza publicada
- **THEN** la pieza se republica sola en moticias.com en las pasadas siguientes, sin que nadie lo pida

#### Scenario: El despliegue va por detrás de `main`
- **WHEN** la copia desplegada difiere de Ghost pero la de `main` ya coincide
- **THEN** la pieza no se republica

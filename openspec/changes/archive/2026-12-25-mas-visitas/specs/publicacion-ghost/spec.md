## ADDED Requirements

### Requirement: El tema de moticias.com sale del repositorio (25-12-2026)
El cron `ghost_al_dia` SHALL componer el tema desde `ghost/theme/` y los ajustes de `verticals → portada_web`, y subirlo y activarlo solo cuando cambie. Si la portada o una pieza no responden enteras, SHALL volver a la versión anterior y no reintentar la que falló.

#### Scenario: Cambia el tema
- **WHEN** llega a `main` un cambio en `ghost/theme/` o en `portada_web`
- **THEN** la siguiente pasada lo activa y lo apunta como `tema_activado`

#### Scenario: La versión nueva falla
- **WHEN** la portada no responde bien tras activarla
- **THEN** se activa la anterior, se apunta `tema_revertido` y el aviso de fallos lo cuenta

### Requirement: Lo que ven los buscadores (25-12-2026)
La portada SHALL llevar título, descripción, imagen para compartir y datos estructurados propios. Una página de etiqueta con menos de tres piezas SHALL quedar fuera de los buscadores hasta que las tenga. Las noticias de los dos últimos días SHALL estar en `https://app.moticias.com/noticias.xml`, declarado en `robots.txt`, sin notas de prensa, patrocinados ni agenda.

#### Scenario: Ghost no contesta
- **WHEN** se pide el mapa de noticias y no se puede leer Ghost
- **THEN** responde 503, nunca un mapa vacío

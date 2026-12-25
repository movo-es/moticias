# Capacidad: publicación en moticias.com (Ghost)

## Requisito: moticias.com se sirve desde Ghost
Desde el 8-11-2026 moticias.com se sirve desde Ghost(Pro) en `https://www.moticias.com/` (canónico, con `www`); el dominio sin `www` redirige. Las piezas, páginas y el tema se publican desde el repositorio por la Admin API; el panel de Ghost no es un sitio donde editar.

## Requisito: una pieza, un post, por su slug
Cada pieza de `data/articles/<id>.json` con `status` distinto de `borrador` se proyecta en un post de Ghost cuyo `slug` es el `id`. El JSON guarda en `ghost` el `post_id`, la `url`, el `status`, `updated_at` y `html_hash`. Un post no se reenvía si su `html_hash` no cambió.

#### Escenario: pieza corregida
- CUANDO una pieza publicada cambia su `body_md` y añade `revised_at`
- ENTONCES la siguiente publicación actualiza el post (no crea otro), conserva `published_at` original y el HTML muestra la nota de corrección al final.

## Requisito: el estado lo dicta la regla editorial
Toda pieza verificada y con imagen se publica sola, también las críticas y las que firma el editor jefe (decisión de Rainer, 18-12-2026); de estas se le avisa al momento con el enlace para retirarla. Entran como borrador las que no tienen imagen o están retiradas, y lo «sin confirmar» no se escribe.

## Requisito: reconciliación sin borrados
`--reconciliar` compara el repositorio con Ghost: crea lo que falta con su fecha original, actualiza lo cambiado, pasa a `draft` lo retirado y nunca borra. Deja un informe en `work/`.

## Requisito: legibilidad por máquinas
`llms.txt`, `llms-full.txt`, `robots.txt`, `sitemap.xml`, RSS y la versión `.md` de cada pieza los genera Ghost; el repositorio gobierna su contenido a través de la descripción del sitio, de las etiquetas de sección y del `custom_excerpt` de cada pieza. Cada pieza lleva Schema.org `NewsArticle` y la trazabilidad (fechas de hechos, documento oficial, consulta y redacción) visible.

## Requisito: secretos
`GHOST_URL` y `GHOST_ADMIN_KEY` solo como variables de entorno de la tarea programada y de Vercel. Sin ellos, el publicador se detiene con un mensaje claro y no publica nada.

## Requisito: cabecera sin número de edición (cambio `cabecera-sin-numero`, 15-11-2026)
La cabecera de moticias.com muestra solo la fecha y la hora de la edición; el número no se enseña al lector y se conserva en `data/editions/` y en la etiqueta interna `<meta name="moticias-edicion">` de la página `edicion-hoy`, de la que lo lee el cron `ghost_al_dia`.

### Requisito: lo que consta como publicado está en la web (22-12-2026)
El cron `web_reintentos` comprueba en la web, unas pocas por pasada, las piezas y las cajas de contenido patrocinado que constan como publicadas. Lo que falta se vuelve a subir, y lo que ya está se apunta.

#### Escenario: pieza que consta y no existe en la web
- DADO una pieza con estado «publicado» y fecha pasada cuya dirección da «no existe»
- CUANDO pasa el cron
- ENTONCES se pone en la lista de subidas y sale en la misma pasada o en la siguiente

### Requirement: El título y la descripción para buscadores de `data/` llegan a la web
El cron `ghost_al_dia` SHALL comparar, en cada pasada sin edición pendiente, el título y la descripción para buscadores de cada pieza publicada en Ghost con los de `data/articles/` y republicar las que no coincidan, como mucho 20 por pasada, desde la versión de `main` y sin tocar el estado ni el destacado de la portada (22-12-2026, cambio `seo-que-llega-a-la-web`).

#### Scenario: Una tarea sube fichas para buscadores al repositorio
- **WHEN** una tarea deja en `main` un `seo_title` o `seo_description` nuevos en una pieza publicada
- **THEN** la pieza se republica sola en moticias.com en las pasadas siguientes, sin que nadie lo pida

#### Scenario: El despliegue va por detrás de `main`
- **WHEN** la copia desplegada difiere de Ghost pero la de `main` ya coincide
- **THEN** la pieza no se republica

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

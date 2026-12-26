# Capacidad: licitaciones-abiertas

Lo que el sistema hace hoy. Cada bloque dice de qué cambio viene.

<!-- Del cambio `licitaciones-abiertas`, archivado el 2026-12-26 -->

### Requisito: Una página con todas las licitaciones abiertas
El sistema MUST mantener `/licitaciones-abiertas/` con las licitaciones de transporte cuyo plazo de ofertas no ha terminado, en el orden de `src/orden.py`, y MUST enseñar de cada una organismo, cierre, importe («No consta» si falta; «Ver anuncio» si viene de un portal de `importe_no_fiable`, que enseña cifras equivocadas) y enlace al anuncio oficial o, si no lo hay, a la noticia propia.

#### Escenario: Cierra un plazo
- **WHEN** pasa el día de cierre de una licitación
- **THEN** deja de verse, aunque la página no se haya rehecho todavía

#### Escenario: Falla la lectura diaria de concursos
- **WHEN** no se puede leer la lista del día
- **THEN** la página no se rehace a medias y el paso del cron devuelve error

#### Escenario: Enlace que no es oficial
- **WHEN** un plazo solo enlaza a una web que no está en `dominios_oficiales`
- **THEN** no se enseña ese enlace

### Requisito: Lo del suscriptor sigue siendo del suscriptor
La página MUST NOT enseñar «Para quién es», los contratos parecidos ni el nombre de ningún adjudicatario.

#### Escenario: Concurso con valoración
- **WHEN** un concurso trae esos datos
- **THEN** la página pública no los incluye

### Requisito: Anuncio de ayuda para presentarse
El anuncio de MOVO MUST llevar «Contenido patrocinado» y `rel="sponsored"`, MUST salir solo si está activo y, en las filas, solo en servicios de viajeros y consultoría de movilidad. Al enlace MUST NOT añadirse ningún dato del lector.

#### Escenario: Anuncio apagado
- **WHEN** su estado no es `activo`
- **THEN** no aparecen ni la caja ni los desplegables

### Requisito: Un interruptor para la página y sus accesos
Con `licitaciones_abiertas.activa` en `false`, el sistema MUST NOT publicar la página ni enlazarla desde el menú, la portada o «Licitaciones».

#### Escenario: Página apagada
- **WHEN** corre `ghost_al_dia`
- **THEN** el paso termina bien sin tocar Ghost

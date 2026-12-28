# Tarea diaria · adjudicaciones valoradas

Decisiones de Rainer (28-12-2026): MOTICIAS no solo da las licitaciones que se abren, también las que se resuelven, resumidas y valoradas. La noticia, con el nombre del ganador (dato oficial), es abierta. La valoración «Qué enseña este concurso» es solo para suscriptores con sesión, no nombra a ninguna empresa y va marcada «Contenido de pago, incluido durante la prueba». Lo conforme pasa a la biblioteca de Conocimiento para que el motor de ofertas aprenda. Modelo: Opus para esta tarea; Fable para la segunda comprobación.

Interruptores, en `verticals/movilidad.json → adjudicaciones`: `activa` (página y pestaña) y `valoracion` (la parte de suscriptores). Encendidos el 28-12-2026 con su sí. Apagados, la tarea trabaja igual y nada se ve.

## 1. Buscar (solo fuentes oficiales, sin rastrear la Plataforma de Contratación)

- BOE, sección V-A del día (`https://www.boe.es/boe/dias/AAAA/MM/DD/`): anuncios de formalización de transporte de viajeros, estaciones, puertos, aeropuertos, aparcamiento regulado y consultoría de movilidad. Si el BOE corta la conexión, se reintenta con pausas; a la tercera, se deja para mañana y se dice.
- Diario Oficial de la UE (anuncios de adjudicación de España, CPV 601, 602, 603, 6311, 6371).
- Datos abiertos de contratación de Cataluña y del País Vasco.
- Tribunales de recursos: resoluciones del Tribunal Administrativo Central de Recursos Contractuales (`hacienda.gob.es/TACRC/`) y sus boletines de actualidad; los autonómicos que se dejen leer.
- Titulares de los sensores con «adjudica», «adjudicación», «desierto», «recurso», «anula»: solo como pista; el dato sale del documento oficial.

Entra lo que tenga importancia 3 o más (`importancia_minima`), como mucho `max_dia` casos. La emergencia sanitaria no es mercado nuestro.

## 2. Escribir la parte pública

Un fichero `data/adjudicaciones/<aaaa-mm-dd>-<nombre-corto>.json` por caso, con los campos de los ejemplos de `/mnt/project-files/moticias-adjudicaciones/` (id, clase, fecha, título, órgano, territorio, medio, objeto, resultado, adjudicatario si es adjudicación, importe con su nota, ofertas, resumen de 1 a 4 párrafos y fuente con url oficial, nombre y día de lectura). Cada cifra y cada fecha, copiada del documento abierto en la sesión. Nunca NIF, direcciones, teléfonos ni nombres de personas (tampoco de quien firma o representa). Nunca se nombra un medio de comunicación.

## 3. Segunda comprobación (Fable)

Como en `docs/doble-comprobacion.md`: otro modelo abre por su cuenta el documento oficial y contrasta órgano, objeto, fecha, importe, número de ofertas y resultado. Solo con «conforme» se escribe `comprobado: {por, dia, resultado: "conforme"}`; sin eso, `validar` rechaza el caso y no sale. Lo que no coincide se corrige en la fuente o no se publica. Sin Fable o sin tokens, el caso espera a mañana y el aviso lo dice.

## 4. Valorar (solo suscriptores, sin nombres)

En `work/adjudicaciones/valoraciones.json` (nunca en el repositorio, que es público), por cada id: `ensena` (1 a 5 frases), `errores` (tipo `formal`, `funcional` o `tecnico`, y `que`), `mejor` (qué habría sido mejor hacer) y `lecciones` (`recomendar`, `valorar`, `preparar`, `impugnar`). Sale de lo que dice el documento, de la biblioteca de Conocimiento (`16-ofertas/casos.json`) y de la doctrina publicada; nada inventado, sin cifras en euros y sin nombrar a ninguna empresa, tampoco a la que ganó. Es una lectura periodística: no dice a nadie qué debe hacer en un caso suyo.

```
cd /home/user/moticias && python3 -I src/adjudicaciones.py validar && python3 -I src/adjudicaciones.py valorar work/adjudicaciones/valoraciones.json
```

`valorar` comprueba cada valoración y la guarda en la base privada (`iq_valoraciones`). Si la sesión no tiene las claves de `src/bd.py`, se valida igual (`validar_valoracion`) y se guarda con el conector de Supabase, con un `insert … on conflict (caso) do update … where`, solo en esa tabla. La que no pasa, no se guarda y se dice por qué.

## 5. Publicar y pasar a Conocimiento

- La parte pública se sube al repositorio como cualquier contenido (o por el buzón). El cron `ghost_al_dia` rehace `moticias.com/adjudicaciones/` si está encendida.
- Si el caso tiene importancia 4 o 5, además se escribe su noticia con las reglas de siempre de la redacción.
- `python3 -I src/adjudicaciones.py exportar work/adjudicaciones/valoraciones.json` deja `work/adjudicaciones/para-conocimiento.json` en el formato de la biblioteca, sin adjudicatario. Se abre con eso una propuesta en `movo-es/conocimiento` (`16-ofertas/casos.json`); allí la acepta una persona o su regla de fusión.

## 6. Aviso

Una línea al editor jefe solo si hay algo delicado (un recurso que anula una adjudicación grande, un caso retirado). Lo técnico, a `sistema@avionline.es`. Corregir un caso: se cambia y se anota `revisado`; retirarlo es `estado: "retirado"`. Nada se borra.

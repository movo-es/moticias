# Capacidad: sensores

## ADDED Requisito: medios de tendencias
Los medios de referencia de fuera de España se recogen con los sensores, marcados `uso: tendencias` y con id `int-`, y no entran en el repaso diario de la edición.

#### Escenario: la edición lee los sensores
- CUANDO la edición diaria consulta `sensores_titulares`
- ENTONCES deja fuera los medios cuyo id empieza por `int-`.

#### Escenario: titular alarmante en un medio de fuera
- CUANDO un titular de un medio de tendencias casa con las reglas `grandes`
- ENTONCES no se marca como gran noticia ni va a la cola como aviso.

## ADDED Requisito: filtro de un medio generalista
Un medio con `filtro` solo guarda los titulares que casan con la expresión (sin acentos, en minúsculas).

#### Escenario: palabra parecida
- CUANDO un titular dice «businesses» y el filtro busca «bus»
- ENTONCES no pasa.

## ADDED Requisito: lectura semanal de tendencias
Una vez por semana, `/tendencias-semana` agrupa en tendencias los titulares de los siete días, explica por qué importan en España y propone de 3 a 5 temas propios a la cola del editor (rutina `tendencias`, estado «nuevo»), cada uno con su fuente primaria prevista.

#### Escenario: tema que solo existe porque lo contó un medio
- CUANDO no hay fuente primaria ni lectura española posible
- ENTONCES no se propone.

#### Escenario: publicar
- CUANDO la rutina termina
- ENTONCES no ha publicado nada: los temas esperan al editor jefe y siguen las reglas de siempre.

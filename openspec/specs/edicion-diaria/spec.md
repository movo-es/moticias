# Capacidad: edición diaria

## Requisito: calendario
La rutina produce una edición todos los días, también sábados, domingos y festivos (decisión de Rainer, 20-11-2026), a las 06:05 (Europe/Madrid; desde el 29-12-2026) y cierra antes de las 08:30.

#### Escenario: fin de semana o festivo
- CUANDO la rutina arranca en sábado, domingo o festivo nacional
- ENTONCES hace la edición como cualquier otro día; si ese día no hay BOE, se salta ese paso y lo dice.

#### Escenario: edición ya cerrada
- CUANDO existe `editions/{hoy}`
- ENTONCES termina con «MOTICIAS: la edición de hoy ya estaba cerrada» sin escribir nada.

## Requisito: contenido mínimo
Cada edición tiene de 5 a 8 noticias nuevas con fuente primaria, un análisis (firmado por el editor jefe solo si es importante y queda cupo, `src/firma.py`; si no, por la redacción) en el ámbito que toca por rotación, de 5 a 15 referencias del BOE con nota, los plazos derivados en agenda, el documento del día, el ticker y la nota metodológica.

#### Escenario: tope de tokens
- CUANDO la sesión supera 450.000 tokens
- ENTONCES cierra con lo que tenga, lo dice en la nota metodológica y en el aviso.

## Requisito: no repetir
Ningún hecho publicado en los siete días anteriores vuelve como noticia; una novedad documentada de las últimas 72 horas sobre un hecho ya cubierto es una pieza nueva que cita la anterior por título y fecha.

## Requisito: verificación y registro
Antes del aviso: la edición, la apertura y el análisis existen; todas las piezas del día tienen estado, fuentes con URL y fecha, kicker, título, subtítulo y los cinco bloques; los enlaces oficiales responden; `featured: 1` solo en una pieza; ningún cuerpo contiene `](#`. Después: línea en `docs/ediciones.md`, hemeroteca y `data/` al día, `git push`, aviso corto.

## Requisito: arranque que avisa (cambio `fin-de-semana-barrido-y-arranque`)
La rutina comprueba al empezar que puede subir a `main` y qué claves tiene, y avisa en ese momento si falta algo. Si no puede subir, deja el trabajo en el buzón del repositorio, que el cron `aplicar_buzon` sube a `main`.

## Requisito: barrido a demanda
El editor jefe y los editores piden «Iniciar barrido de noticias ahora» desde el gestor o el menú de moticias.com. El pedido queda en la base privada (`barridos_pedidos`) y lo atiende la siguiente pasada de la redacción horaria, que avisa siempre del resultado. No hay batidas aparte de fin de semana desde el 22-11-2026: la edición y la redacción trabajan todos los días.

## Requisito: doble comprobación antes de publicar (cambio `doble-comprobacion`, decisión de Rainer, 28-12-2026)
Antes de publicar, un modelo distinto del que escribe abre las fuentes primarias de las licitaciones, las leyes y la regulación (también la europea), las noticias de importancia 4 o 5, el análisis y la apertura. Vale para la edición de la mañana, la redacción horaria y las ediciones extra. El resultado queda en `data/comprobado/AAAA-MM-DD.json` y se cuenta en el aviso al editor jefe, nunca en texto público.

#### Escenario: un dato no coincide con su fuente
- CUANDO el segundo modelo lee en la fuente primaria algo distinto de lo que dice la pieza
- ENTONCES la pieza se corrige, pierde ese dato o no sale; nunca se publica como estaba.

#### Escenario: no hay segundo modelo
- CUANDO el comprobador no arranca, se corta o faltan tokens
- ENTONCES la edición sale con las reglas de siempre, nada se anota como conforme y el aviso empieza por «SIN DOBLE COMPROBACIÓN».

#### Escenario: pieza menor
- CUANDO una noticia tiene importancia 3 o menos y no es licitación ni regulación ni abre la edición
- ENTONCES se publica sin este paso.

### Requirement: Pistas de geopolítica
La edición DEBE leer `data/pistas/geopolitica.json` y tratar cada pista como un titular de los sensores: se abre la fuente y se publica solo con las reglas de siempre (Rainer, 1-1-2027).

#### Scenario: Pista por confirmar
- **WHEN** una pista está `por_confirmar`
- **THEN** no se da por hecha y solo se publica si una fuente original la sostiene

#### Scenario: Sin fichero
- **WHEN** el fichero falta o tiene más de dos días
- **THEN** la edición sale igual, sin él

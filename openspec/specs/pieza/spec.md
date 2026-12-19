# Capacidad: pieza (noticia, análisis, reportaje)

## Requisito: profundidad
Toda pieza publicada tiene `body_md` (noticia cotidiana, sin mínimo de palabras; análisis 900–1.300; reportaje 1.800–2.500), `sources` con `published` y `accessed`, y los cinco bloques de la «Guía rápida». Las piezas de fondo llevan además `key_data` (4–8), `timeline` (4–10) y 6–12 fuentes, al menos 2 oficiales.

#### Escenario: pieza incompleta
- CUANDO una pieza carece de `body_md`, de fuente o de «Guía rápida», o una pieza de fondo carece de `key_data` o `timeline`
- ENTONCES no se publica.

## Requisito: mínimos de la noticia cotidiana (decisión de Rainer, 19-12-2026, cambio `minimos-por-tipo`)
A la noticia cotidiana le basta una fuente primaria o, si no se encuentra ninguna, dos secundarias de confianza que coincidan. Lleva solo las cifras y fechas que haya. El nivel de verificabilidad es el mismo en toda pieza: cada dato se comprueba en una fuente abierta en la sesión, citada con enlace y fecha.

#### Escenario: noticia con una sola nota oficial
- CUANDO una noticia cotidiana se apoya en una fuente primaria y solo tiene una cifra
- ENTONCES se publica con esa fuente y esa cifra, sin relleno.

#### Escenario: dato que no se puede comprobar
- CUANDO un dato de una noticia, por corta que sea, no aparece en ninguna fuente abierta
- ENTONCES no se escribe.

## Requisito: extensión según el tipo (decisión de Rainer, 19-12-2026, cambio `extension-por-tipo`)
Las noticias cotidianas pueden ser mucho más cortas de mil palabras. Las mil palabras solo se exigen a los artículos, reportajes y columnas de fondo.

#### Escenario: noticia cotidiana con pocos hechos
- CUANDO los hechos verificados de una noticia se cuentan en pocas palabras
- ENTONCES se publica con esa extensión, sin relleno, y el aviso al editor jefe no lo señala como un defecto.

## Requisito: estructura y bloques
Título en tres niveles (`kicker`, `title` ≤ 110 caracteres, `subtitle`) y los cinco bloques (`summary` 60–110 palabras, `actors`, `relevance_for`, `why`, `next`) más `key_fact`. El cuerpo abre con el hecho (fecha, lugar, cifra, quién decide) y, en las piezas de fondo, sigue con 5–8 secciones `##` de una a tres palabras y cierra con «Lo que hay que vigilar», sin moraleja; una noticia corta lleva solo las secciones que ayuden a leerla, o ninguna.

## Requisito: «Guía rápida» al principio (decisión de Rainer, 30-11-2026)
Los cinco bloques se publican como «Guía rápida» al principio de la pieza, antes del texto, en todas las piezas, también las más cortas, para que el lector vea de un vistazo si le interesa; su «De qué trata» es la respuesta directa (speakable) y no se repite aparte.

#### Escenario: pieza en moticias.com
- CUANDO se publica o republica una pieza con los cinco bloques
- ENTONCES la «Guía rápida» aparece justo después de la marca de tipo y antes del primer párrafo del cuerpo, y no al final.

## Requisito: voz
Frases cortas, vocabulario institucional exacto, juicio firme y no partidista, incisos con raya; sin las frases prohibidas de `docs/estandar-profundidad.md`, sin exclamaciones, preguntas retóricas, emoticonos ni mención a la inteligencia artificial. Citas textuales solo de documentos primarios, menos de 20 palabras, con atribución; de prensa no se citan más de 15 palabras seguidas.

## Requisito: fechas y frescura
`event_date` comprobado en el documento; `published_at`/`published_time` con la hora real de redacción; hechos de las últimas 72 horas (más de 7 días solo como seguimiento con novedad documentada, dicho en el primer párrafo). Una corrección añade `revised_at` y «Corrección: …» al final.

## Requisito: enlaces
En `body_md` solo URL `https://…`; las piezas anteriores se citan por título y fecha, sin enlace interno.

## Requisito: análisis
`kind: analisis`, firma según `src/firma.py decidir` («Rainer Uphoff, Editor jefe de MOTICIAS» solo si es importante y queda cupo; si no, «G. Jordan, Redactor responsable»), `author_note` con la declaración de intereses (sin nombre si firma la redacción), `scope` del ámbito de rotación; añade `{date, scope}` a `settings/site.recent_scopes` (últimos 30).

## Requisito: firma y aprobación
Toda pieza lleva `author`, `author_role`, `risk` (`rutinaria` | `critica`) y `review_note`. Rutinaria (una fuente oficial, o dos profesionales de confianza coincidentes): firma «G. Jordan, Redactor responsable», publicación directa. Crítica (criterios de `verticals/<id>.json` → `editorial.critical_criteria`) o análisis del editor jefe: publicación directa también (cambio `publicacion-automatica-con-aviso`, 18-12-2026), con la firma que dé `src/firma.py` y aviso inmediato al editor jefe con el motivo y el enlace para retirarla. Ante la duda, crítica: solo añade el aviso.

#### Escenario: pieza que atribuye responsabilidad a una empresa con nombre
- CUANDO una pieza afirma que una empresa o persona con nombre incumplió, causó o es responsable de algo
- ENTONCES se publica como `critica`, firmada por la redacción, y el editor jefe recibe un aviso con el titular, el motivo y el enlace para retirarla.

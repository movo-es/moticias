# Diseño

## De dónde sale cada caso
- Formalizaciones del BOE (sección V-A), por la API de datos abiertos que ya usa `src/boe_sweep.py`.
- Avisos de adjudicación del Diario europeo y los datos abiertos que ya lee Conocimiento (Cataluña y País Vasco).
- Resoluciones del tribunal central de recursos y de los autonómicos que publican el texto.
- Lo que detecten los sensores, solo como pista: se escribe desde la fuente oficial.

## Quién hace qué
- Tarea diaria con Opus (decisión de Rainer, 28-12-2026: «Fable para la puesta en marcha. Opus para los barridos diarios»): busca, lee, resume y propone la valoración. Como mucho tres casos al día.
- Doble comprobación con Fable, como toda licitación (`docs/doble-comprobacion.md`): importe, fechas, número de ofertas y sentido de la resolución, en la fuente. Lo que no coincide no sale.
- La valoración se apoya en las reglas de la biblioteca de Conocimiento y cita el caso. Si no hay regla que aplicar, dice solo lo que pasó.

## Datos
Un JSON por caso en `data/adjudicaciones/`, con `noticia` (id de la pieza), `fuente` (url, fecha de lectura), `resultado`, `ofertas`, `importe`, `errores` y `valoracion`. Lo personal no entra: ni representantes ni firmantes.
La valoración no va en la pieza de Ghost: la sirve `api/iq.py` a quien tiene sesión, como «Para quién es».

## Hacia Conocimiento
`src/adjudicaciones.py exportar` escribe los casos conformes en el formato de `16-ofertas/casos.json`, sin el adjudicatario, y los deja en el buzón del repositorio; el hilo de barridos de Conocimiento los recoge los miércoles como propuesta.

## Descartado
- Publicar la valoración en abierto: es el producto del suscriptor.
- Nombrar a quien perdió o fue excluido: no aporta y expone a empresas pequeñas.
- Puntuar a las empresas o hacer un ranking: no hay datos para sostenerlo.

## Corrección al construir (28-12-2026)

`movo-es/moticias` es un repositorio público. Por eso la valoración, que es de pago, no va en `data/adjudicaciones/`: va en la base privada (`iq_valoraciones`, migración 026) y solo sale por `api/iq.py`, que pide la sesión antes de leerla. En `data/adjudicaciones/` queda solo la parte pública de cada caso, y `validar` rechaza un fichero que lleve `valoracion`, `errores` o `lecciones`. La exportación a Conocimiento se deja en `work/` y se sube como propuesta en su repositorio (privado), no por el buzón de este.

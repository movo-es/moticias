# Adjudicaciones resumidas y valoradas

Petición de Rainer, 28-12-2026: «en moticias no solo saldrán las licitaciones encontradas sino también las adjudicaciones con su resolución resumida y valorada, con valoraciones de lo que los otros podrían haber hecho mejor solo para suscriptores de pago y para aprender tu IA para mejorar nuestro propio proceso».

## Por qué
MOTICIAS cuenta hoy qué concursos se abren y hasta cuándo. No cuenta cómo acaban: quién se lo llevó, por cuánto, cuántos se presentaron, a quién se excluyó y por qué, y qué dijo el tribunal si alguien recurrió. Es justo lo que un operador de autobús necesita para presentarse mejor la siguiente vez, y lo que enseña a nuestro motor de ofertas de MOVO.

## Qué cambia
1. **La noticia, en abierto.** Cada adjudicación o resolución de recurso con peso (importancia 3 o más) sale como noticia corta con las reglas de siempre: fuente oficial, doble comprobación y tres ejes. Dice órgano, objeto, importe, número de ofertas, bajas si se publican, plazo de recurso y, cuando existe, el sentido de la resolución.
2. **La valoración, para suscriptores.** Debajo, en la zona de suscriptores, «Qué enseña este concurso»: qué decidió el resultado, qué error formal, de planteamiento o de números hubo, y qué pudo hacerse mejor. Nunca nombra a quien perdió ni a quien fue excluido: dice «la segunda oferta», «un licitador». Lleva el aviso común: no es asesoría legal ni fiscal.
3. **Lo que aprende el motor.** Cada caso ya comprobado pasa, como propuesta, a la biblioteca de casos de Conocimiento (`16-ofertas/casos.json`), que es de donde MOVO saca sus reglas. Sin nombres de empresas.
4. **Página «Adjudicaciones»** (`moticias.com/adjudicaciones/`), hermana de «Licitaciones abiertas», con el mismo orden del diario.

Nace apagado: `verticals/movilidad.json → adjudicaciones.activa` (la página y las noticias) y `adjudicaciones.valoracion` (la parte del suscriptor), por separado.

## Qué decide Rainer antes de construir
- **Nombres.** La regla de «Licitaciones abiertas» dice «nunca adjudicatarios». En una noticia de adjudicación, quién gana es el dato. Propuesta: el adjudicatario se nombra en la noticia, como dato oficial; la valoración no nombra a nadie más.
- **«De pago».** Hoy la suscripción es gratuita mientras dura la prueba. Propuesta: la valoración va a la zona de suscriptores marcada «Contenido de pago, incluido durante la prueba», para que el día que se cobre no se quite nada a nadie por sorpresa.
- **Encendido**, cuando haya visto tres ejemplos reales.

## Qué no cambia
«Licitaciones abiertas» sigue sin adjudicatarios. No se rastrea la plataforma estatal de contratación: se leen el BOE, el Diario europeo, los tribunales de recursos y los portales que lo permiten. Ninguna IA calcula una cifra: las bajas y los puntos se copian de la fuente.

## Qué verás tú
Antes de encender nada, tres ejemplos reales maquetados en este hilo. Después, https://www.moticias.com/adjudicaciones/ y, con tu cuenta, la valoración en https://app.moticias.com/suscriptores/.

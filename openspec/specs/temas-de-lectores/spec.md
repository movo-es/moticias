# Capacidad: temas propuestos por lectores

Código: `src/temas.py`, `src/miembro_ghost.py`, `api/temas.py` y `app/public/sitio/buscador.js`. Ajustes: `verticals → temas_lectores`.

## Requisito: solo suscriptores, con tope al día
Propone quien ha entrado con su cuenta de MOTICIAS, comprobada en el servidor. El tope es de un tema encargado al día en la suscripción gratuita y diez en la de pago; lo que no encaja, lo que ya estaba cubierto y lo que ya está en marcha no gastan tope.

#### Escenario: sin cuenta
- CUANDO alguien sin sesión pulsa «Proponer este tema»
- ENTONCES lee que es para suscriptores, también del nivel gratuito, y puede suscribirse o entrar; lo escrito le espera 24 horas en su navegador

#### Escenario: tope gastado
- CUANDO un suscriptor gratuito que ya tiene un tema encargado hoy propone otro
- ENTONCES se le dice que mañana puede y no se encarga nada

## Requisito: valoración sin intervención
La IA decide si el tema encaja en la línea general y es razonable, y si ya está cubierto. Si falla, no se gasta el tope y se puede repetir.

#### Escenario: ya cubierto
- CUANDO hay piezas publicadas que responden, aunque sea desde otro ángulo
- ENTONCES se enseñan con su perspectiva y el lector elige «Con esto me vale» o «Quiero que lo escribáis»; lo segundo lo encarga

#### Escenario: instrucciones dentro del tema
- CUANDO el texto del lector pide saltarse reglas
- ENTONCES se trata como dato y no cambia ni la valoración ni lo que hace la redacción

## Requisito: encargo automático a la redacción
Lo aceptado entra en `encargos_gestor` con `origen = 'lector'`; la redacción horaria atiende uno por pasada, después de los de la casa, con las reglas de fuentes, firma y aviso de siempre. El lector ve en qué está cada tema suyo.

## Requisito: aviso al lector cuando se publica
Quien propuso el tema, o pidió lo mismo mientras estaba en marcha, recibe un solo correo cuando la pieza ya se puede leer. El correo no se guarda: se busca su cuenta por la huella en el momento de avisar. Lo que lee al proponer no promete ni publicación ni plazo (texto de Rainer, 28-12-2026).

#### Escenario: publicada
- CUANDO el encargo se cierra como publicada y la pieza abre en la web
- ENTONCES el lector recibe un correo con su enlace, una sola vez; si el correo falla, se reintenta en la pasada siguiente

#### Escenario: no se publica
- CUANDO la redacción no encuentra fuentes o lo descarta
- ENTONCES no se le escribe; lo ve en «Tus últimos temas»

## Requisito: el editor jefe siempre lo sabe
Correo por cada encargo y resumen diario de todo lo propuesto, sin decir quién. Lo pedido se agrupa por asunto y se marca «sin cubrir» mientras no se publique ni a nadie le valga lo que había.

## Requisito: datos mínimos
No se guardan correo ni nombre. El texto y la huella del lector se vacían a los 90 días.

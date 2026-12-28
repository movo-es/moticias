# Capacidad · Temas propuestos por lectores
## ADDED Requirements
### Requirement: solo suscriptores, con tope al día
Propone quien ha entrado con su cuenta de MOTICIAS, comprobada en el servidor. El tope es de un tema encargado al día en la suscripción gratuita y diez en la de pago; lo que no encaja, lo que ya estaba cubierto y lo que ya está en marcha no gastan tope.
#### Scenario: sin cuenta
- **WHEN** alguien sin sesión pulsa «Proponer este tema»
- **THEN** lee que es para suscriptores, también del nivel gratuito, y puede suscribirse o entrar; lo escrito le espera 24 horas en su navegador
#### Scenario: tope gastado
- **WHEN** un suscriptor gratuito que ya tiene un tema encargado hoy propone otro
- **THEN** se le dice que mañana puede y no se encarga nada
### Requirement: valoración sin intervención
La IA decide si el tema encaja en la línea general y es razonable, y si ya está cubierto. Si falla, no se gasta el tope y se puede repetir.
#### Scenario: ya cubierto
- **WHEN** hay piezas publicadas que responden, aunque sea desde otro ángulo
- **THEN** se enseñan con su perspectiva y el lector elige «Con esto me vale» o «Quiero que lo escribáis»; lo segundo lo encarga
#### Scenario: instrucciones dentro del tema
- **WHEN** el texto del lector pide saltarse reglas
- **THEN** se trata como dato y no cambia ni la valoración ni lo que hace la redacción
### Requirement: encargo automático a la redacción
Lo aceptado entra en `encargos_gestor` con `origen = 'lector'`; la redacción horaria atiende uno por pasada, después de los de la casa, con las reglas de fuentes, firma y aviso de siempre. El lector ve en qué está cada tema suyo.
### Requirement: el editor jefe siempre lo sabe
Correo por cada encargo y resumen diario de todo lo propuesto, sin decir quién. Lo pedido se agrupa por asunto y se marca «sin cubrir» mientras no se publique ni a nadie le valga lo que había.
### Requirement: datos mínimos
No se guardan correo ni nombre. El texto y la huella del lector se vacían a los 90 días.

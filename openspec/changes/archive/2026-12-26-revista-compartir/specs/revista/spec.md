## ADDED Requirements

### Requirement: cada pieza se puede compartir
En la cabecera de cada pieza, en el diario y en la semanal, va el icono de compartir y, a su lado, correo, LinkedIn, X, Facebook y WhatsApp. Cada icono es un enlace que se pulsa en el PDF y comparte el titular y la dirección de la pieza en moticias.com, sin rastreadores. En los breves, que no tienen cabecera, va al final del texto.
#### Scenario: compartir por correo
- CUANDO el lector pulsa el sobre
- ENTONCES se abre un mensaje nuevo sin destinatario, con el titular en el asunto y el titular y el enlace en el texto; lo manda el lector.

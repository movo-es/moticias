## ADDED Requirements

### Requisito: cambiar la imagen de una columna (cambio `voz-cambiar-imagen`, 18-12-2026)
El editor jefe puede rechazar la imagen candidata de una columna pendiente o programada, elegir otra entre las alternativas que dejó la redacción o pedir otras con una pista. La rechazada no vuelve a proponerse y la columna nunca se queda sin imagen mientras llegan las nuevas.

#### Escenario: elegir otra
- DADA una columna con imagen candidata y dos alternativas
- CUANDO el editor jefe pulsa «Cambiar imagen» y «Elegir esta» en una alternativa
- ENTONCES esa pasa a ser la imagen de la columna y la anterior queda entre las alternativas

#### Escenario: rechazar y pedir otras
- DADA una columna cuya imagen no le convence
- CUANDO escribe «una gasolinera de Repsol» y pulsa «Rechazar esta y pedir otras»
- ENTONCES la imagen queda anotada como rechazada, la tarjeta dice que ha pedido otras y la redacción deja en su próxima pasada tres imágenes nuevas, ninguna rechazada, para elegir

#### Escenario: alternativa que no existe
- DADA una alternativa cuya foto no está ni en Ghost ni en el repositorio
- CUANDO se abre «Cambiar imagen»
- ENTONCES no se ofrece, y el servidor no deja elegirla

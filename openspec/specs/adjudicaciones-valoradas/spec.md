# Capacidad: adjudicaciones-valoradas

Lo que el sistema hace hoy. Cada bloque dice de qué cambio viene.

<!-- Del cambio `adjudicaciones-valoradas`, archivado el 2026-12-28. Encendida ese día con el sí de Rainer. -->

### Requisito: Cada adjudicación desde su fuente oficial
MOTICIAS SHALL publicar una adjudicación o una resolución de recurso solo desde su fuente oficial, con la doble comprobación de las licitaciones, y SHALL copiar de ella importes, fechas, número de ofertas y sentido, sin calcular ninguno.

#### Escenario: adjudicación conocida por un medio
- **WHEN** una adjudicación se conoce solo por un medio y no se encuentra el anuncio ni la resolución
- **THEN** no se publica como adjudicación valorada

### Requisito: La valoración es del suscriptor y no señala a quien perdió
La valoración «Qué enseña este concurso» SHALL verse solo con sesión de suscriptor, SHALL llevar el aviso de que no es asesoría legal ni fiscal y SHALL NOT nombrar a ninguna empresa que perdiera o fuera excluida.

#### Escenario: lector sin sesión
- **WHEN** alguien abre la noticia sin sesión
- **THEN** ve el resumen de la adjudicación y la invitación a suscribirse, y no recibe el texto de la valoración

#### Escenario: licitador excluido
- **WHEN** la resolución nombra a la empresa excluida
- **THEN** la valoración dice «un licitador» y cuenta el error sin el nombre

### Requisito: Lo aprendido pasa a la biblioteca como propuesta
Cada caso conforme SHALL exportarse a Conocimiento sin nombres de empresas, como propuesta que una persona acepta.

#### Escenario: caso con una cifra que no coincidió
- **WHEN** la doble comprobación no confirma un dato del caso
- **THEN** el caso no se exporta

### Requisito: Se apaga con dos interruptores
La página, las noticias y la valoración SHALL poder apagarse con dos interruptores separados (`activa` y `valoracion`), que solo se encienden con el sí de Rainer (dado el 28-12-2026).

#### Escenario: interruptores apagados
- **WHEN** `adjudicaciones.activa` es falso
- **THEN** no se publica ni se enlaza nada

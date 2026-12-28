## ADDED Requirements

### Requirement: Cada adjudicación desde su fuente oficial
MOTICIAS SHALL publicar una adjudicación o una resolución de recurso solo desde su fuente oficial, con la doble comprobación de las licitaciones, y SHALL copiar de ella importes, fechas, número de ofertas y sentido, sin calcular ninguno.

#### Scenario: adjudicación conocida por un medio
- **WHEN** una adjudicación se conoce solo por un medio y no se encuentra el anuncio ni la resolución
- **THEN** no se publica como adjudicación valorada

### Requirement: La valoración es del suscriptor y no señala a quien perdió
La valoración «Qué enseña este concurso» SHALL verse solo con sesión de suscriptor, SHALL llevar el aviso de que no es asesoría legal ni fiscal y SHALL NOT nombrar a ninguna empresa que perdiera o fuera excluida.

#### Scenario: lector sin sesión
- **WHEN** alguien abre la noticia sin sesión
- **THEN** ve el resumen de la adjudicación y la invitación a suscribirse, y no recibe el texto de la valoración

#### Scenario: licitador excluido
- **WHEN** la resolución nombra a la empresa excluida
- **THEN** la valoración dice «un licitador» y cuenta el error sin el nombre

### Requirement: Lo aprendido pasa a la biblioteca como propuesta
Cada caso conforme SHALL exportarse a Conocimiento sin nombres de empresas, como propuesta que una persona acepta.

#### Scenario: caso con una cifra que no coincidió
- **WHEN** la doble comprobación no confirma un dato del caso
- **THEN** el caso no se exporta

### Requirement: Nace apagado
La página, las noticias y la valoración SHALL estar apagadas hasta el sí de Rainer, con dos interruptores separados.

#### Scenario: interruptores apagados
- **WHEN** `adjudicaciones.activa` es falso
- **THEN** no se publica ni se enlaza nada

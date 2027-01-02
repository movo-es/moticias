# boletin-de-licitaciones

## Purpose
Que cada suscriptor de Transport IQ vea solo lo nuevo en licitaciones de movilidad, transporte y logística, con lo suyo delante y valorado.

## Requirements

### Requirement: Solo novedades y en su orden
El boletín SHALL enseñar las licitaciones de las dos últimas semanas que siguen en plazo, por sector, clase, comunidad, provincia y nivel de quien licita, en el orden que entrega Conocimiento.

#### Scenario: Plazo terminado
- **WHEN** termina el plazo de una licitación
- **THEN** deja de salir en el boletín ese día

### Requirement: Lo de cada empresa, delante
El boletín SHALL poner al principio las licitaciones que encajan con la ficha del suscriptor, cada una con qué es, qué piden, por qué podría encajarle y con quién podría ir, sin nombrar a ninguna empresa.

#### Scenario: Le faltan vehículos
- **WHEN** el contrato pide más vehículos de los que tiene y acepta ir en UTE
- **THEN** sale con cuántos tendría que sumar otro operador

#### Scenario: Una administración
- **WHEN** el suscriptor no se presenta a concursos
- **THEN** ve el boletín sin la parte de su empresa

### Requirement: Según el nivel
La suscripción básica SHALL recibir el aviso y la primera valoración; la premium, además, el enlace para pedir su borrador. El enlace de la casa a MOVO licitaciones SHALL salir solo en la vista previa del gestor.

#### Scenario: Suscripción básica
- **WHEN** abre el boletín
- **THEN** no hay ningún enlace a borradores

### Requirement: Interruptores
La pantalla y el correo SHALL encenderse por separado (`transport_iq.boletin`, `boletin_correo`). El correo SHALL salir una vez por semana y persona, solo a quien pidió novedades, y con enlace de baja.

#### Scenario: Semana sin novedades
- **WHEN** no hay ninguna licitación nueva en siete días
- **THEN** no se manda correo

## ADDED Requirements

### Requirement: Compartir una pieza en LinkedIn desde el gestor
El gestor SHALL ofrecer en cada pieza publicada una publicación de LinkedIn preparada (entradilla, «Suscríbete gratis para seguir leyendo: <enlace>» y firma) que la persona revisa y publica ella misma.

#### Scenario: Pieza publicada
- **WHEN** se abre una pieza publicada en el gestor
- **THEN** aparece «Compartir en LinkedIn» con el texto, su recuento de caracteres (máximo 3000) y el enlace a la pieza con su medición

#### Scenario: Pieza sin publicar
- **WHEN** la pieza está pendiente o retirada
- **THEN** no se ofrece compartir

#### Scenario: Nada sale solo
- **WHEN** se pulsa «Compartir en LinkedIn»
- **THEN** se copia el texto y se abre LinkedIn (o el menú de compartir del móvil); publica la persona

# Capacidad: compartir

Lo que el sistema hace hoy. Cada bloque dice de qué cambio viene.

<!-- Del cambio `compartir-en-linkedin`, archivado el 2026-12-07 -->

### Requisito: Compartir una pieza en LinkedIn desde el gestor
El gestor SHALL ofrecer en cada pieza publicada una publicación de LinkedIn preparada (entradilla, «Suscríbete gratis para seguir leyendo: <enlace>» y firma) que la persona revisa y publica ella misma.

#### Escenario: Pieza publicada
- **WHEN** se abre una pieza publicada en el gestor
- **THEN** aparece «Compartir en LinkedIn» con el texto, su recuento de caracteres (máximo 3000) y el enlace a la pieza con su medición

#### Escenario: Pieza sin publicar
- **WHEN** la pieza está pendiente o retirada
- **THEN** no se ofrece compartir

#### Escenario: Nada sale solo
- **WHEN** se pulsa «Compartir en LinkedIn»
- **THEN** se copia el texto y se abre LinkedIn (o el menú de compartir del móvil); publica la persona

### Requisito: El lector comparte la pieza (25-12-2026)
Cada pieza SHALL ofrecer, bajo el titular y al final, WhatsApp, LinkedIn, correo y copiar el enlace (en el móvil, el menú del propio teléfono), con la procedencia en el enlace y sin guiones de terceros.

#### Escenario: Sin JavaScript
- **WHEN** el navegador no ejecuta guiones
- **THEN** WhatsApp, LinkedIn y correo funcionan y el botón de copiar no se enseña

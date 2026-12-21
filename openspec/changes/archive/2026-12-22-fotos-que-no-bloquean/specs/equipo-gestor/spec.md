## AÑADIDO

### Requisito: cada rol ve lo que puede hacer (22-12-2026)
El inicio y las tarjetas del gestor no ofrecen a un rol lo que el servidor le negaría. Si llega por un enlace, la pantalla dice que no es de su rol y a quién pedírselo.

#### Escenario: la oficina abre un enlace de la cola
- DADO una persona con el rol «oficina»
- CUANDO abre `?vista=cola`
- ENTONCES lee que esa pantalla no es de su rol y que puede pedírsela al editor jefe, y tiene un botón para volver al inicio

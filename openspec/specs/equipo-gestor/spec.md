# Capacidad: equipo-gestor

Lo que el sistema hace hoy. Cada bloque dice de qué cambio viene.

<!-- Del cambio `equipo-gestor`, archivado el 2026-12-07 -->

### Requisito: perfiles y permisos
| Perfil | Piezas (cajas) | Productos | Publicidad | Suscriptores | Equipo |
|---|---|---|---|---|---|
| superadmin | cambia | cambia | cambia | ve (correos completos) | gestiona |
| editor | cambia | ve | ve | ve (correos ocultos) | — |
| comercial | ve | cambia | cambia | ve (correos ocultos) | — |
| oficina | cambia | ve | ve | — | — |
El servidor comprueba el permiso en cada escritura; la página solo oculta o desactiva botones.

### Requisito: alta por invitación
El superadministrador da de alta nombre, correo y perfil; el gestor genera un enlace `…/gestor/?invitacion=<id>.<token>` de un solo uso, válido 7 días; solo se guarda la huella SHA-256 del token. Al abrirlo, la persona crea su contraseña (mínimo 10 caracteres), que se guarda como PBKDF2-SHA256 con sal (210.000 iteraciones), y entra.

#### Escenario: olvido de contraseña
- CUANDO el superadministrador pulsa «Enlace para cambiar la contraseña»
- ENTONCES se genera un enlace nuevo, se cierran las sesiones abiertas de esa persona y, al usarlo, crea una contraseña nueva.

### Requisito: suspensión
Nunca se borra a una persona. «Suspender» cierra sus sesiones al momento (como mucho un minuto de caché) e impide entrar; «Reactivar» la devuelve a su estado anterior. Un superadministrador no puede suspenderse ni quitarse el perfil a sí mismo.

### Requisito: datos personales fuera del repositorio público
`equipo.json` vive en el repositorio privado `EQUIPO_REPO` (por defecto `movo-es/moticias-equipo`). El repositorio público no contiene nombres, correos ni huellas.

### Requisito: suscriptores
La pestaña «Suscriptores» lee de la Admin API de Ghost los totales (todos, gratuitos, de pago, cortesía) y las ocho últimas altas, y enlaza a Ghost para gestionarlos. No guarda copia.

<!-- Del cambio `categorias-de-roles`, archivado el 2026-12-07 -->

### Requisito: categoría común de cada perfil
Cada perfil del gestor pertenece a una categoría común del ecosistema, según la norma de roles del centro de coordinación (`movo-es/centro`, `docs/normas/papeles.md`, versión 1.0.0):

| Perfil | Categoría común |
|---|---|
| superadmin (editor jefe) | 1 · Superadmin de la solución |
| editor | 3 · Equipo |
| comercial | 3 · Equipo |
| oficina | 3 · Equipo |

La categoría es informativa: no da ni quita ningún permiso y no cambia el nombre que se ve en pantalla. Solo se enseña en la pestaña «Equipo», que ve el superadministrador.

#### Escenario: el superadministrador mira su equipo
- DADA una persona con perfil «Editor»
- CUANDO el superadministrador abre la pestaña «Equipo»
- ENTONCES bajo su perfil lee «Categoría común: Editor · Equipo», y sus permisos son los mismos que antes

#### Escenario: perfil nuevo
- CUANDO se añade un perfil nuevo al gestor
- ENTONCES lleva su categoría en el mismo cambio y entra en `datos/papeles.json` del centro; si no, `tests/test_roles.py` falla

<!-- Del cambio `cuenta-siempre-visible`, archivado el 2026-12-07 -->

### Requisito: la cuenta, siempre a mano
Arriba a la derecha del gestor, en todas sus pantallas, un icono de cuenta según la norma común del centro (`docs/normas/cuenta.md`): con cuenta personal, inicial, «nombre · rol», «Contraseña» y «Salir»; con el acceso común, silueta, «Has entrado sin tu cuenta», «Entrar con mi cuenta» y «Salir»; sin sesión, silueta y «Entrar». En el móvil se pliega al icono. No se pinta en moticias.com para lectores.

#### Escenario: acceso común
- DADO que alguien entró con la contraseña común
- CUANDO toca el icono y «Entrar con mi cuenta»
- ENTONCES ve el formulario de entrar con su correo, no la portada del gestor

### Requisito: cambiar la propia contraseña
Quien tiene cuenta personal cambia su contraseña desde «Contraseña» escribiendo la actual y la nueva (mínimo 10 caracteres). Se cierran sus sesiones en otros dispositivos y la actual sigue abierta. Con el acceso común no se puede.

#### Escenario: contraseña actual equivocada
- CUANDO escribe mal la actual
- ENTONCES el gestor dice «la contraseña actual no es correcta» y no cambia nada

### Requisito: cada rol ve lo que puede hacer (22-12-2026)
El inicio y las tarjetas del gestor no ofrecen a un rol lo que el servidor le negaría. Si llega por un enlace, la pantalla dice que no es de su rol y a quién pedírselo.

#### Escenario: la oficina abre un enlace de la cola
- DADO una persona con el rol «oficina»
- CUANDO abre `?vista=cola`
- ENTONCES lee que esa pantalla no es de su rol y que puede pedírsela al editor jefe, y tiene un botón para volver al inicio

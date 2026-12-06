# Capacidad: equipo del gestor (cambio `categorias-de-roles`)

## ADDED Requisito: categoría común de cada perfil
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

# Diseño: categorias-de-papeles

- La categoría es un número (0 a 8) en cada perfil de `PERFILES`, con los nombres de la norma en `CATEGORIAS`. No se guarda en la base: el perfil de cada persona ya está allí y la categoría se deduce del perfil, así que no puede desalinearse.
- `publica()` añade `categoria: {id, nombre}`; la ruta `equipo` envía además `categorias`. Ninguna comprobación de permisos la lee (`api/gestor.py` sigue mirando `permisos`).
- Solo se pinta en la pestaña «Equipo» (superadministrador). Medido a 390 px sin desbordar.
- Si la norma cambia una categoría, se cambia aquí el número y la prueba `tests/test_papeles.py` (que copia la tabla de la norma, versión 1.0.0).

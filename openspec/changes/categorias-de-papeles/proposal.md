# Cambio: categorias-de-papeles

Fecha: 5 de diciembre de 2026. Origen: norma común del centro de coordinación (`movo-es/centro`, `docs/normas/papeles.md`, datos en `datos/papeles.json`; decisión de Rainer, 05-12-2026): cada papel de cada proyecto conserva su nombre en pantalla y pertenece además a una de nueve categorías comunes del ecosistema. Rainer pidió hacerlo ya en MOTICIAS, en paralelo (tarjeta del 05-12-2026).

## Qué cambia

1. Cada perfil del gestor (`src/equipo.py → PERFILES`) lleva su categoría común: superadministrador (editor jefe) → 1 «Superadmin de la solución»; editor, comercial y oficina → 3 «Equipo».
2. La pestaña «Equipo» del gestor, que solo ve el superadministrador, enseña la categoría junto al perfil («Editor · Equipo») y en la lista de perfiles.
3. Una prueba sin red (`tests/test_papeles.py`) fija que cada perfil tiene la categoría de la norma y que los permisos no han cambiado.

## Qué no cambia

Ningún permiso, ningún nombre en pantalla y nada que vean los lectores, los clientes de la sala de prensa ni los organizadores de eventos. Sin migración: los perfiles viven en el código, no en la base.

## Papeles que no son perfiles del gestor

El cliente de la sala de prensa (entra con enlaces firmados para confirmar su nota y ver su informe), el organizador que sube un evento y el suscriptor de moticias.com no son perfiles del gestor. Su categoría, si la norma los recoge, consta solo en el centro, como el viajero de MUFMI.

## Qué verás tú

En https://app.moticias.com/gestor/?vista=equipo, debajo del perfil de cada persona, la línea «Categoría común: Editor · Equipo», y al pie, en «Perfiles», la categoría de cada uno. Nada más cambia.

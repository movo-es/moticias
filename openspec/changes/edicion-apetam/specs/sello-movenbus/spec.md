# Capacidad: sello-movenbus (delta)

## ADDED Requisito: tres sellos con vigencia
«Operador certificado por Movenbus», «Disponible en Movenbus» y «Compatible con Movenbus». Cada uno tiene fecha de inicio, fecha de fin y enlace de verificación; fuera de su vigencia no se pinta. Concesiones, suspensiones y retiradas se apuntan en `operadores_sellos`, de solo añadir.

#### Escenario: sellos apagados
- CUANDO `movenbus.sello_activo` del socio es `false`
- ENTONCES ninguna ficha real enseña sellos; solo las de ejemplo de la maqueta.

## ADDED Requisito: separación de la redacción
Los sellos solo aparecen en el directorio y en Movenbus, nunca en una noticia, y no cambian lo que MOTICIAS publica de una empresa.

## ADDED Requisito: diseño fijo y accesible
Siempre en negativo (fondo oscuro, letra blanca, acento naranja), como imagen con título accesible, generado por `src/operadores.py sello`.

# Capacidad: avisos internos

## Requisito: lo técnico va al buzón de sistema
Los avisos técnicos (copias de seguridad, secciones de la web, pasos del cron y enlaces promocionados caídos) se mandan a `verticals → avisos.sistema`, no al buzón personal del editor jefe. Lo editorial y lo de clientes sigue llegando al editor jefe.

#### Escenario: falta el buzón de sistema
- CUANDO `avisos.sistema` está vacío
- ENTONCES el aviso va a `productos.email`, para que no se pierda.

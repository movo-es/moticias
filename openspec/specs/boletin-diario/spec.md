# Capacidad: boletín diario

Código: `src/ghost_boletin.py`, `verticals/movilidad.json → boletin_diario`.

## Requisito: apagado hasta el sí del editor jefe
Encendido desde el 22-12-2026 (decisión de Rainer). Escribe a personas: con `activo: false` no se envía nada y la web no promete «cada mañana».

## Requisito: uno al día, con la edición del día
#### Escenario: mañana normal
- DADO el boletín encendido y la edición de hoy en la portada
- CUANDO pasa el cron entre las 8:00 y las 11:00 de Madrid
- ENTONCES sale un correo con las piezas de la edición (doce como mucho), y ninguno más ese día.

#### Escenario: no hay edición de hoy
- CUANDO la edición de hoy no está publicada
- ENTONCES no se envía nada.

## Requisito: solo contenido editorial
Nunca lleva comunicados ni contenido patrocinado.

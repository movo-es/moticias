# Publicación automática con aviso (18-12-2026)

## Por qué
La pieza de la huelga indefinida del 15 de enero, escrita el 16-12, llevaba dos días sin salir porque esperaba aprobación. Rainer, 18-12-2026: «Aprueba siempre automáticamente, avisa de la publicación de algo potencialmente crítico para que lo pueda retirar. Esa es la regla.» Por tarjeta, el mismo día: «Todo solo, también columnas» (análisis y columnas con su nombre) y, de las piezas atrasadas, «Solo las vigentes».

## Qué cambia
- Nada espera la aprobación del editor jefe: rutinarias, críticas, análisis con su firma y columnas de «La voz del editor».
- `risk: critica` ya no retiene la pieza: obliga a avisar al publicarla, con titular, motivo y enlace para retirarla.
- Las columnas del sábado y las encargadas quedan programadas en Ghost para el lunes a las 08:00 y se avisa al prepararlas.
- Tocado: `CLAUDE.md`, `verticals/movilidad.json` (`editorial.approval`, `firma_editor_jefe.regla`, `voz_del_editor`), tareas y comandos de la redacción, manual, specs `pieza`, `firma-del-editor-jefe` y `menu-y-voz-del-editor`, y la cabecera de `src/firma.py`. Ningún código cambia de comportamiento: la web ya publica lo que llega con `status: publicado`.

## Qué no cambia
- Lo «sin confirmar», lo que no tiene fuente y lo que no lleva imagen no se publica.
- El cupo de la firma (10 %).
- Los encargos de otros perfiles del equipo (`publicacion = revision`) y las fuentes `no_confianza` siguen quedando pendientes.
- Las columnas que el editor jefe escribe él mismo en el gestor las publica él.

## Qué verás tú
Un aviso en el móvil cada vez que sale algo potencialmente crítico, con el enlace a la pieza en el gestor, donde está «Retirar».

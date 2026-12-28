# Diseño

- **Quitar no borra.** Marca en la fila del destinatario (`quitado_at`, `quitado_por`); volver a marcar la casilla la deja como estaba.
- **Una sola lista de vetos**, `apartadas()` en `src/prensa.py` (No contactar, bajas y devueltas). La usan el borrador, el alta a mano, el envío y `src/prensa_valor.py`.
- **Solo se aparta lo definitivo** (`hardBounces`, `invalid`). Descartado apartar también lo pasajero: se perderían medios buenos por un buzón lleno.
- **El buzón se lee por la API de correo de Hostinger**, con una llave limitada a ese buzón, y solo con peticiones de lectura. Descartado IMAP con contraseña (da acceso completo) y un aviso inmediato (una puerta más que mantener).
- **No se guarda el correo entero**, sino un extracto sin lo citado; lo ajeno a los envíos no se guarda.
- **La primera pasada** solo fija el punto de partida: no trae correo antiguo.
- El botón de enviar manda el número de destinatarios que se veía; si cambió, el servidor para.

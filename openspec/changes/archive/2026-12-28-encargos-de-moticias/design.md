# Diseño
- `prensa_envios.encargo` (jsonb: nombre y datos) y `responder_a` (migración 030). `encargo` y `remite_*` se excluyen: lo decide `preparar_prueba` con el canal, y `planificar` usa siempre el encargo.
- «De cliente» es un envío con cualquiera de los dos (`prensa_cliente.de_cliente`): misma puerta de pruebas en `anadir`, `envio` y `enviar`.
- La etiqueta va en el nombre del «responder a», no en la dirección con «+»: no se ha comprobado que el buzón la admita. La respuesta se casa como hasta ahora, por el mensaje al que contesta. El reenvío automático al cliente no se construye.
- Si las respuestas van al cliente, no pasan por nuestro buzón y el gestor no las ve; se dice en pantalla.
- IA: `reasoning.effort: low` y 9.000 tokens. Hipótesis del fallo: con 3.500 se los gastaba pensando; se confirma en producción con el registro nuevo.
- «Mensaje de una lista de correo» lo pone el servicio de envío en todos los correos; no se cambia desde aquí.

# Diseño

- `src/prensa_cliente.py` reúne las reglas; `prensa_envios` gana `remite_nombre`, `remite_correo` y `nota_id` (migración 029).
- La puerta se comprueba al enviar, no solo en la pantalla: con remitente de cliente y `real: false`, si hay un solo destinatario que no sea de prueba, no sale nada. Vale también para la difusión de notas de clientes.
- Una dirección de prueba no tiene ficha y no está en la base de prensa.
- Las respuestas van a redaccion@moticias.com, que ya se lee, hasta que Rainer decida un buzón para amarantia.net.
- La IA usa `redaccion._token` y `seo.ia`: ninguna llave nueva. El motivo de un fallo va al registro del servidor.
- Los huecos entre corchetes eran intencionados, para no inventar datos, pero parecían un error.

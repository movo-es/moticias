# ADDED

## Requisito: cada cliente, desde su dirección (28-12-2026)
- CUANDO se prepara el envío de la nota de un cliente
- ENTONCES sale con su nombre y desde `prensa.<cliente>@amarantia.net`, o desde su dominio si está autenticado en Brevo; ningún otro dominio vale.
- CUANDO los envíos de clientes están en pruebas y algún destinatario no es una dirección de prueba
- ENTONCES no sale nada y se dice por qué.
- CUANDO se manda la prueba de una nota
- ENTONCES la nota no se publica ni cambia de estado.

## Requisito: el asesor de la sala de prensa se entiende (28-12-2026)
- CUANDO se analiza una nota
- ENTONCES hay una sola recomendación destacada, sin datos vacíos, y las pautas de titular y entradilla llevan un ejemplo marcado como inventado.
- CUANDO la revisión con IA falla
- ENTONCES quien la pide lee que ahora no está disponible y que puede seguir sin ella; el motivo técnico queda en el registro.
- CUANDO la IA propone una cifra que no estaba en la nota
- ENTONCES se avisa para que se compruebe.

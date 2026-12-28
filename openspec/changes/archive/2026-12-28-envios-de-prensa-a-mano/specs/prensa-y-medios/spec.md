# Prensa y medios · ADDED

## Requisito: la lista de un borrador se corrige a mano (28-12-2026)
Mientras un envío está en borrador, quien lo abre en el gestor quita y añade destinatarios. Enviar sigue siendo del editor jefe, o de la oficina en las notas pagadas.
- CUANDO se quita a un destinatario
- ENTONCES no recibe el envío, la fila se conserva con quién lo quitó y se puede devolver a la lista.
- CUANDO se añade un correo que no está en la base
- ENTONCES se pide su medio y el enlace a la página que lo publica, y la persona queda en la base.
- CUANDO se añade una dirección propia como prueba
- ENTONCES recibe el envío y no entra en la base de prensa.
- CUANDO el correo está en «No contactar», se dio de baja o no existe
- ENTONCES no se puede añadir y se dice por qué.
- CUANDO se pulsa enviar y la lista ya no tiene el número de destinatarios que se veía
- ENTONCES no sale nada y se pide repasarla.

## Requisito: direcciones que no existen (28-12-2026)
- CUANDO Brevo da una dirección por inexistente o no válida
- ENTONCES queda apartada de los envíos siguientes, también de los borradores ya preparados y de la selección de las notas de clientes.
- CUANDO la devolución es pasajera (buzón lleno, fallo del servidor)
- ENTONCES la dirección no se aparta.
- CUANDO el editor jefe recupera una dirección
- ENTONCES vuelve a entrar, y solo una devolución posterior la aparta otra vez.

## Requisito: respuestas de los medios (28-12-2026)
Cada hora, de día, `src/prensa_buzon.py` lee el buzón de la redacción. Solo lee: no contesta, mueve, borra ni marca nada.
- CUANDO un correo contesta a un envío (lo enlaza, lo manda un destinatario en los 60 días siguientes o llega de su mismo dominio con el mismo asunto)
- ENTONCES se guarda un extracto, sale en «Respuestas sin ver» de Prensa, en el envío y en la ficha del medio.
- CUANDO un correo no tiene que ver con ningún envío
- ENTONCES no se guarda nada de él.
- CUANDO la respuesta es automática (ausencia, devolución)
- ENTONCES va marcada «Automática» y no cuenta como respuesta del medio.
- CUANDO falta la llave del buzón o el buzón no contesta
- ENTONCES el gestor lo dice y lo demás sigue funcionando.

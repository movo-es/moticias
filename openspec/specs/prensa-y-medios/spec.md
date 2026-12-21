# Prensa y medios

## Requisito: ficha de medio y de periodista
Todo medio es una cuenta `medio` del CRM con ficha en `medios`; todo periodista, una persona del CRM con ficha en `periodistas`. Cada dato de contacto lleva su fuente (`fuentes`) y la fecha de verificación.

#### Escenario: dato sin fuente
- CUANDO la tarea de los miércoles propone un correo, un teléfono o una dirección sin enlace a la página que lo publica
- ENTONCES `src/prensa.py validar` lo rechaza y no se carga.

## Requisito: colaboración vacía hasta el primer contacto
- CUANDO un medio o un periodista no tiene ninguna actividad de contacto ni ningún envío recibido
- ENTONCES su colaboración es vacía («Sin contacto aún»), nunca «poco colaborador».
- CUANDO alguien la fija a mano
- ENTONCES el recálculo no la toca; si la deja vacía, vuelve al cálculo.

## Requisito: envíos con aprobación del editor jefe
- CUANDO un perfil que no es superadministrador pide enviar
- ENTONCES el servidor contesta 403; solo puede crear borradores.
- CUANDO se envía
- ENTONCES cada destinatario recibe un correo propio con enlace de baja firmado; quien tiene «No contactar» no recibe nada, aunque estuviera en el borrador.

## Requisito: invitaciones
- CUANDO el envío es una invitación a suscribirse
- ENTONCES se excluye a los suscriptores de MOTICIAS y a quien recibió otra invitación en los últimos 90 días.

## Requisito: suscriptores de MOTICIAS
- CUANDO un miembro de Ghost tiene el correo de un periodista de la base o un correo del dominio de un medio (no genérico)
- ENTONCES el periodista queda marcado como suscriptor (y, si no existía, se crea en ese medio).

## Requisito: actualización semanal
Los miércoles a las 15:30 (Europe/Madrid) la tarea `/medios-actualizar` verifica, completa y amplía la base y busca coberturas; a las 14:45 UTC el cron de Vercel detecta suscriptores, sincroniza Brevo y recalcula.

## Requisito: notas de Amarantia, solo en ensayo (22-12-2026)
Otro sistema del grupo deposita notas por `api/amarantia.py` con su llave y su clave de repetición. El asesor las valora y se cuentan los destinatarios posibles.
- CUANDO llega una nota en modo «ensayo»
- ENTONCES se guarda aparte de los pedidos de la sala de prensa, no se publica, no se crea ningún envío ni ninguna ficha en el CRM, y se contesta sin nombres de medios, periodistas ni tarifas.
- CUANDO llega en modo «real»
- ENTONCES contesta 403 y no guarda nada.
- CUANDO llega dos veces con la misma clave
- ENTONCES existe una sola nota y la respuesta es la misma; con otro texto, 409.
- CUANDO falta la llave en Vercel
- ENTONCES la puerta está cerrada para todos.

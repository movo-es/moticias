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
- ENTONCES cada destinatario recibe un correo propio con enlace de baja firmado; quien tiene «No contactar» no recibe nada, aunque estuviera en el borrador. El correo va en letra Arial o similar, sin serifas (petición de Rainer, 28-12-2026).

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

## Requisito: puerta de la agencia digital (23-12-2026)
La agencia digital del grupo lee y manda por `api/agencia.py` con su llave, según `docs/prensa/contratos/moticias-agencia.v1.yaml`. Solo para los emisores de `verticals → agencia.emisores` (de momento, los productos del grupo). Nunca salen medios, periodistas, correos ni tarifas. La llave pegada en Vercel vale aunque lleve espacios, saltos de línea o comillas de más.
- CUANDO pide titulares desde un momento
- ENTONCES recibe los que tienen pinta de gran noticia y toda tragedia, por orden de llegada, sin medio ni enlace y sin los medios de fuera (`int-`).
- CUANDO un titular dice que hay dos o más muertos en un hecho, un atentado o una catástrofe
- ENTONCES va marcado «tragedia»; con un solo muerto, un obituario, un aniversario, un juicio o un balance de tráfico, no.
- CUANDO manda una nota
- ENTONCES se guarda en ensayo, se valora y no se publica ni se envía; cualquier otro modo se rechaza.
- CUANDO pide un contenido patrocinado
- ENTONCES queda en el CRM, en la cuenta del emisor, con un siguiente paso para ese día.
- CUANDO repite una petición con la misma clave
- ENTONCES no se crea nada dos veces; con otro contenido, 409.
- CUANDO el emisor no está en la lista
- ENTONCES contesta 403.
- CUANDO falta la llave en Vercel
- ENTONCES la puerta está cerrada para todos.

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

## Requisito: cada cliente, por su puerta (28-12-2026)
- CUANDO se prepara la difusión de una nota recibida en la sala de prensa de MOTICIAS
- ENTONCES sale de MOTICIAS como agencia, por encargo del cliente, y el pie dice su nombre, que responde de la información, sus datos y la referencia del envío; sin datos no se prepara.
- CUANDO el cliente es de gestión reputacional (Amarantia)
- ENTONCES sale con su nombre y desde `prensa.<cliente>@amarantia.net`, o desde su dominio si está autenticado en Brevo; ningún otro dominio vale, y el correo no nombra a MOTICIAS.
- CUANDO el cliente indica un correo para las respuestas
- ENTONCES los medios contestan ahí; si no lo indica, al buzón general con la etiqueta del envío.
- CUANDO los envíos de clientes están en pruebas y algún destinatario no es una dirección de prueba
- ENTONCES no sale nada, por ninguna de las dos puertas, y se dice por qué.
- CUANDO se manda la prueba de una nota
- ENTONCES la nota no se publica ni cambia de estado.

## Requisito: el asesor de la sala de prensa se entiende (28-12-2026)
- CUANDO se analiza una nota
- ENTONCES hay una sola recomendación destacada, sin datos vacíos, y las pautas de titular y entradilla llevan un ejemplo marcado como inventado.
- CUANDO la revisión con IA falla
- ENTONCES quien la pide lee que ahora no está disponible y que puede seguir sin ella; el motivo técnico queda en el registro.
- CUANDO la IA propone una cifra que no estaba en la nota
- ENTONCES se avisa para que se compruebe.

### Requirement: Sala de prensa con la imagen de moticias.com
La sala de prensa para clientes y las páginas que abren sus correos SHALL usar el logotipo, los colores y las tipografías de moticias.com, con las fotos acreditadas.

#### Scenario: Cliente que llega desde moticias.com
- **WHEN** abre app.moticias.com/prensa/ en el móvil o en el ordenador
- **THEN** ve la misma cabecera y el mismo estilo que en moticias.com, sin desplazamiento lateral
- **AND** todo precio dice «+ impuestos»

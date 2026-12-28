# Encargos de MOTICIAS y sala de prensa de Amarantia, separados

## Por qué
Rainer, 28-12-2026: «Amarantia: sala de prensa de clientes de gestión reputacional. Moticias: "Agencia de noticias de movilidad y transporte" para envíos por encargo con un pie claro de que el envío se ha realizado por encargo del cliente xyz que es responsable de la información proporcionada que tiene los datos bbb. Si es posible, poner un reply-to indicado por el cliente o si no lo quiere un buzón genérico con etiqueta identificadora del envío». Y «Revisar con IA» seguía fallando.

## Qué cambia
- Lo que entra por la sala de prensa de MOTICIAS sale de redaccion@moticias.com como «MOTICIAS · Agencia de noticias de movilidad y transporte». El pie dice quién lo encarga, que responde de la información, sus datos y la referencia del envío.
- amarantia.net queda para clientes de gestión reputacional; se elige en el gestor.
- El cliente puede indicar el correo donde quiere las respuestas. Si no, llegan al buzón general con el nombre «… · envío N».
- Los avisos por correo dicen el nombre comercial del plan.
- «Revisar con IA» pide menos esfuerzo al modelo y le deja margen para contestar; si falla, el registro dice por qué.

## Qué no cambia
El freno de pruebas (`remite_cliente.real: false`), que ahora vale para las dos puertas; quién aprueba; bajas y «No contactar».

## Qué verás tú
- https://app.moticias.com/gestor/?vista=prensa → abre una nota recibida → «Mandarte una prueba» → «Quién lo envía».
- https://app.moticias.com/prensa/ → paso 4, «Correo para las respuestas de los medios».

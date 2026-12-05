# Ediciones especiales co-branded: textos del formulario y de la cesión al socio

Borrador del 5-12-2026 (versión `borrador-2026-12-05`), para que lo apruebe el editor jefe. Cambio OpenSpec `ediciones-co-branded`.
Mientras no esté aprobado, `verticals/movilidad.json → ediciones_especiales → lista[] → cesion.activa` sigue en `false`: la casilla
de la cesión no sale y nadie cede nada. La suscripción a MOTICIAS funciona igual.

## Cómo está hecho, en llano

- **Dos decisiones, separadas.** Suscribirse a MOTICIAS es una cosa; dejar que entreguemos los datos al socio (Feriabus) es otra,
  con su propia casilla, desmarcada y opcional. Quien no la marca se suscribe igual (art. 7.4 RGPD: no se condiciona un servicio
  a un consentimiento que no hace falta para prestarlo).
- **Poco que rellenar.** Solo el correo es obligatorio. Nombre, empresa e intereses, si quiere.
- **Confirmación por correo.** Ghost manda un enlace; hasta que la persona no lo pulsa no es suscriptora y no sale en ninguna
  base, tampoco en la del socio.
- **Prueba guardada.** Cada envío queda en la base privada (`ediciones_altas`, migración 018): qué marcó, qué texto vio
  (versión), cuándo y desde qué página. No se corrige ni se borra a mano; un cambio de opinión es una fila nueva.
- **Procedencia.** El suscriptor queda en Ghost con la etiqueta `origen:<edición>` (p. ej. `origen:feriabus2027`) y sus intereses
  (`interes:feriabus2027-visitar`…): MOTICIAS sabe que le interesan los productos para operadores de autobús.
- **Base del socio.** Se descarga desde el gestor (CSV para Excel) y solo trae a quien: confirmó su suscripción, marcó la casilla
  de la cesión en su último envío y sigue hoy con la etiqueta `cesion:<edición>`. Cada descarga queda apuntada en el registro.
- **Conservación.** La prueba se guarda 36 meses; después se vacían nombre, correo y empresa y queda la fila con las cifras.

## Texto del formulario (lo ve todo el mundo)

> **Recibe Noticias Feriabus.** Gratis. Las noticias de esta edición en los boletines de MOTICIAS. Te das de baja en cada correo.
>
> [Nombre] [Correo electrónico *] [Empresa (opcional)]
>
> ¿Qué te interesa? (opcional) ☐ Visitar Feriabus 2027 ☐ Exponer en Feriabus 2027 ☐ Productos y servicios para operadores
> (tecnología, taller, financiación, servicios) ☐ Autobuses y autocares nuevos
>
> Al suscribirte, Avionline S.L., editora de MOTICIAS, trata tu correo y lo que marques para mandarte los boletines y saber qué te
> interesa. No cedemos tus datos a nadie salvo que marques la casilla de la cesión. Puedes acceder, corregir o borrar tus datos
> escribiendo a privacidad@moticias.com. Política de privacidad.

## Casilla de la cesión (solo con `cesion.activa: true`)

> ☐ Además, quiero que MOTICIAS entregue mi nombre, empresa, correo e intereses a **los organizadores de Feriabus: APETAM
> (Asociación del Transporte de Málaga) y FEDINTRA** para **enviarte información de Feriabus y de sus expositores sobre los
> intereses que marques**. *Opcional.*

Lo que va en negrita sale de la configuración (`destinatario` y `finalidad`); cambiarlo es cambiar la versión (`version`), y los
consentimientos dados con un texto anterior siguen valiendo para lo que decían.

## Lo que hay que añadir a la política de privacidad de moticias.com

> **Ediciones especiales con socios.** Algunas ediciones de MOTICIAS se hacen con la marca de un socio (por ejemplo, «Noticias
> Feriabus» con Feriabus). Si te suscribes desde una de ellas, apuntamos de qué edición vienes y lo que marcaste, para mandarte
> lo que te interesa. Solo si marcas la casilla correspondiente entregamos tu nombre, empresa, correo e intereses al socio de esa
> edición, que desde ese momento es responsable de lo que haga con ellos y te informa en su propia política. Guardamos la prueba
> de tu consentimiento 36 meses. Puedes retirarlo cuando quieras escribiendo a privacidad@moticias.com; se lo comunicaremos al
> socio, pero lo que ya recibió lo tienes que pedir también a él.

## Lo que debe firmar el socio (antes de la primera descarga)

Un acuerdo corto de cesión: quién recibe (razón social y CIF), para qué (la finalidad de arriba y ninguna otra), que no lo cede
a terceros, que atiende los derechos de las personas y que da de baja a quien se lo pida. Plantilla pendiente; la decide Rainer.

## Pendiente de Rainer

1. Aprobar estos textos (o cambiarlos).
2. Confirmar quién recibe los datos de Feriabus: ¿APETAM, FEDINTRA, las dos o una sociedad de Antonio? Razón social y CIF.
3. Cuando esté, encender `cesion.activa`.

## Aprobación

Texto aprobado por Rainer el 05-12-2026. La casilla se enciende (`cesion.activa: true`) cuando se sepa la razón social y el NIF del destinatario, que Rainer pregunta a Antonio.

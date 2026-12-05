# Directorio de operadores socios y uso por Movenbus: protección de datos

Borrador del 5 de diciembre de 2026 (cambio OpenSpec `edicion-apetam`). **Pendiente de revisión jurídica y de la aprobación de Rainer.** Responsable del tratamiento: Avionline S.L. (MOTICIAS).

## Lo que se trata y por qué

| Qué | De quién | Para qué | Base legal | Cuánto tiempo |
|---|---|---|---|---|
| Datos de la empresa (razón social, sede, flota, servicios, web, teléfono y correo generales) | La empresa socia | Publicar su ficha | Su permiso de publicación (casilla) | Mientras la ficha esté publicada; retirada, se guarda 2 años como prueba de lo publicado |
| Nombre, cargo, correo y teléfono de quien rellena | Persona de la empresa | Preparar la ficha y que la apruebe | Consentimiento (casilla obligatoria de tratamiento) | 2 años desde el último contacto |
| Datos privados de la empresa (tecnología, capacidad libre, intereses) | La empresa | Conocer el sector y ofrecer servicios del grupo | Consentimiento (casilla «Movenbus») | Hasta que retire el permiso |
| Recuentos agregados (cuántas empresas hacen escolar, cuántos autocares hay en una comarca) | Ninguna empresa en concreto | Estudiar el mercado | Interés legítimo; nunca grupos de menos de 5 empresas | Indefinido (no identifica a nadie) |

## Reglas para que sea legal sin ser pesado

- **Un formulario, cuatro casillas, ninguna marcada de antemano.** Solo la de tratamiento es obligatoria; las otras tres (publicar, Movenbus, boletín) son independientes y se pueden quitar después con un correo.
- **Autónomos**: si el socio es una persona física, su ficha es un dato personal. Solo se publica con su permiso expreso, sin domicilio particular y con el nombre comercial si lo tiene.
- **Nunca en público**: nombres de personas, correos o teléfonos personales, DNI, domicilios.
- **Cesión a Movenbus**: solo de las empresas que marcaron su casilla (vista `operadores_para_movenbus`). Sin ella, Movenbus solo ve recuentos de 5 empresas o más (`operadores_agregado`).
- **APETAM no recibe** los datos de quien rellena ni los privados. Puede ver lo mismo que cualquiera: las fichas publicadas.
- **Derechos**: acceso, corrección, retirada y baja respondiendo a cualquier correo o escribiendo a la dirección de privacidad de MOTICIAS. Se contesta en menos de un mes.
- **Historial de permisos de solo añadir** (`operadores_permisos`): cada casilla, con su texto exacto, quién y cuándo.

## Texto corto para el formulario (ya en `verticals/socios/apetam.json → formulario.permisos`)

- Obligatoria: «He leído la información sobre protección de datos y acepto que MOTICIAS (Avionline S.L.) trate estos datos para preparar y publicar la ficha de mi empresa.»
- «Autorizo publicar la ficha de mi empresa en moticias.com/apetam/socios/ cuando la haya revisado. Puedo corregirla o retirarla cuando quiera.»
- «Acepto que MOTICIAS comunique los datos de esta ficha a Movenbus para que me haga llegar propuestas de servicio y analice el mercado del transporte en autobús. Puedo retirarlo cuando quiera.»
- «Quiero recibir la edición "Moticias Apetam" por correo.»

## Preguntas para la asesoría

1. ¿Basta el consentimiento de quien rellena para ceder a Movenbus los datos de la empresa, o hace falta que lo firme un representante legal?
2. ¿Qué entidad es Movenbus a efectos de la cesión (sociedad y NIF)? Hay que nombrarla en el texto.
3. (Resuelta: el sello dice «verificado», no «certificado»; decisión de Rainer, 05-12-2026.)

# Sellos de Movenbus: reglas propuestas

Propuesta del 5 de diciembre de 2026 (cambio OpenSpec `edicion-apetam`). **Pendiente de la aprobación de Rainer.** Hasta entonces los sellos están apagados (`verticals/socios/apetam.json → movenbus.sello_activo: false`) y no se pinta ninguno en una ficha real; solo salen en las fichas de ejemplo.

## En una frase

Un sello de Movenbus dice **qué ha comprobado Movenbus de un operador o de un proveedor, cuándo y hasta cuándo**, y enlaza a una página donde cualquiera puede comprobarlo. No es una opinión de MOTICIAS ni una recomendación.

## Los tres sellos

| Sello | Para quién | Qué significa | Qué hace falta |
|---|---|---|---|
| **Operador verificado por Movenbus** | Empresas de autobús y autocar | Movenbus ha comprobado sus papeles, sus seguros y su flota | Lista de comprobación de abajo, entera |
| **Disponible en Movenbus** | Empresas de autobús y autocar | Se le puede pedir presupuesto o reservar a través de Movenbus | Acuerdo firmado con Movenbus y ficha activa allí |
| **Compatible con Movenbus** | Proveedores: tecnología, talleres, seguros, financiación, combustible y energía | Su producto funciona con Movenbus o está probado con operadores de Movenbus | Prueba técnica superada (tecnología) o acuerdo de servicio (resto) |

Se pueden tener varios a la vez. «Disponible» no exige «Verificado», pero la ficha de Movenbus dirá si lo está.

## Lista de comprobación de «Operador verificado»

Cada punto se comprueba en una fuente que se pueda citar (registro público o documento enseñado por la empresa), se apunta con su fecha y quién lo comprobó, y **no se guarda copia del documento**, solo la referencia.

1. Autorización de transporte de viajeros en vigor (registro de empresas y actividades de transporte, ROTT).
2. Seguro obligatorio de viajeros y de responsabilidad civil en vigor para toda la flota declarada.
3. Flota declarada: matrículas existentes y con la inspección técnica (ITV) en vigor.
4. Al corriente con Hacienda y con la Seguridad Social (certificados de menos de 6 meses).
5. Al menos una forma de contacto de la empresa que funciona (se prueba).
6. Sin sanciones muy graves firmes en los últimos 24 meses que la propia empresa no haya declarado. Si las hay, decide una persona de Movenbus y lo deja escrito.

## Reglas comunes

- **Vigencia de 12 meses.** Se renueva repitiendo las comprobaciones. Un mes antes se avisa a la empresa.
- **Se puede suspender o retirar** si un dato deja de ser cierto (seguro caducado, autorización retirada, queja grave comprobada). Se apunta el motivo; nunca se borra el historial (tabla `operadores_sellos`, de solo añadir).
- **Página de verificación pública** por sello: nombre de la empresa, sello, fechas, qué se comprobó (sin documentos). El sello de la ficha enlaza a ella.
- **Gratis para los socios de APETAM durante 2027** (decisión de Rainer, 05-12-2026). Después, el sello «Verificado» podría tener una cuota que cubra el trabajo de comprobación; «Disponible» y «Compatible» van con el acuerdo comercial.
- **Separación de la redacción.** Los sellos solo aparecen en el directorio de operadores y en Movenbus, nunca en una noticia. Tener o no un sello no cambia lo que MOTICIAS publica de una empresa. Movenbus es del mismo grupo que MOTICIAS y la página de verificación lo dice.
- **Diseño.** Siempre en negativo (fondo oscuro, letra blanca, acento naranja de Movenbus), sin cambiar colores ni proporciones. El fichero sale de `python3 -I src/operadores.py sello verificado|disponible|compatible`.
- **Nadie lo usa sin tenerlo.** Si una empresa pone el sello sin tenerlo, se le pide que lo quite y, si no lo hace, se dice en la página de verificación.

## Lo que hace falta antes de encenderlos

1. Que Rainer apruebe estas reglas (o las cambie).
2. Que Movenbus tenga quién haga las comprobaciones y su página de verificación (hoy no tiene repositorio: mientras tanto, la verificación puede ser la propia ficha del directorio).
3. Decidido: el sello dice «Operador verificado por Movenbus», no «certificado», para que no se confunda con una certificación oficial (decisión de Rainer, 05-12-2026).

# Capacidad: suscriptores (Transport IQ by movo)

Lo que el sistema hace hoy. Cada bloque dice de qué cambio viene.

<!-- Del cambio `transport-iq-suscriptores`, archivado el 2026-12-23 -->

## Requisito: se enciende y se apaga en un sitio
Con `verticals/movilidad.json → transport_iq.activo` en `false` no hay recuadro, menú, página pública, apartado de privacidad ni altas. Solo se recibe la lectura diaria.

#### Escenario: vista previa del editor jefe
- CUANDO el editor jefe abre `moticias.com/?previa=iq` con su sesión del gestor
- ENTONCES ve el recuadro y el menú; nadie más los ve.

## Requisito: si la lectura del día no llega, se avisa
Con la sección encendida, si a las 17:00, hora peninsular, la última lectura no es de hoy, sale un correo al buzón de sistema; uno por día.

## Requisito: recuadro en la portada
Con `portada` activa, el primer elemento de la columna derecha de la portada es el recuadro «Nuevo: Transport IQ by movo», con «Licitaciones», «Nuevas regulaciones», «Informes», «Datos», «Actualización diaria», «¡Suscríbete!» y «Prueba gratuita sin necesidad de tarjeta». En el móvil va justo debajo de la apertura. No es un hueco de publicidad ni desplaza ninguno.

## Requisito: alta con datos de la persona y de la empresa
El alta exige nombre, correo, teléfono, cargo, área, empresa, NIF, tipo de empresa, tamaño, provincia, al menos un segmento y un interés, y la flota si es operador. «Me gustaría encontrar aquí…» y la web son voluntarios. La casilla de novedades va aparte y desmarcada.

#### Escenario: correo de otro
- CUANDO alguien se da de alta con un correo que no es suyo
- ENTONCES la cuenta no se abre hasta que el dueño del correo usa el enlace de un solo uso y elige la contraseña.

#### Escenario: la cuenta ya existe
- CUANDO se pide el alta o la contraseña con un correo que ya tiene cuenta
- ENTONCES la pantalla responde lo mismo que si no la tuviera.

## Requisito: se dice que es una prueba
La página pública, el alta y el panel dicen que la suscripción es gratuita y sin tarjeta solo mientras dure la prueba, y que se avisará antes de que deje de serlo.

## Requisito: cada cifra con su fuente y su fecha
Todo indicador, concurso, norma y modelo enseña de dónde sale y de qué día es. Lo calculado se dice calculado. Un modelo en laboratorio no llega al suscriptor.

<!-- Del cambio `para-quien-es-cada-concurso`, archivado el 2026-12-24 -->

## Requisito: para quién es cada concurso
La lectura diaria trae de cada concurso para qué tipo de empresa es y cuántas ofertas suelen recibir los parecidos, sin nombrar a ninguna empresa. El suscriptor lo ve solo con `verticals/movilidad.json → transport_iq.para_quien` en `true`; apagado, el servidor lo quita antes de responder. Encendido desde el 24-12-2026 (decisión de Rainer).

#### Escenario: encendido
- CUANDO un suscriptor abre «Concursos» y el concurso trae el dato
- ENTONCES ve «Para quién es» bajo ese concurso, sin el nombre de ninguna empresa.

#### Escenario: apagado
- CUANDO un suscriptor abre «Concursos» y `para_quien` está en `false`
- ENTONCES la respuesta no contiene ese dato, ni en pantalla ni por dentro.

## Requisito: la lectura solo entra de Conocimiento
`api/iq?a=recibir` acepta el paquete solo con la identidad firmada del flujo de `movo-es/conocimiento` en `main`.

#### Escenario: paquete incompleto
- CUANDO llega un paquete con menos indicadores de los acordados o de otra versión
- ENTONCES se rechaza y se sigue sirviendo el último bueno.

## Requisito: informe semanal
Los miércoles por la tarde sale al editor jefe un correo con altas, confirmadas, bajas, cuentas activas, lo más abierto y los deseos nuevos. Apagada la sección, no sale.

## Requisito: los datos se borran
A los 30 días de la baja, o de un alta sin confirmar, se vacían nombre, correo, teléfono, cargo, empresa, NIF, web y contraseña. Los recuentos se quedan.

## Requisito: noticias propias
Con la sección encendida, la lectura semanal de tendencias mira la última lectura de Transport IQ y propone como mucho un tema por semana a la cola del editor, con la fuente oficial del dato y un enlace a la sección al final.

## Requisito: las pruebas del equipo no cuentan
Un alta hecha desde `app.moticias.com/suscriptores/?de=prueba` funciona como cualquier otra, pero ni ella, ni su uso, ni lo que pida entran en el informe semanal.

## Requisito: Para ti (perfilador de oportunidades; encendido el 28-12-2026, y su correo, el 29-12-2026)
Con `transport_iq.para_ti` encendido, el sistema DEBE enseñar a cada operador o consultora los concursos y ayudas abiertos que encajan con su empresa, con el porqué y lo que tiene que mirar, por reglas fijas y sin IA (`src/perfilador.py`). Lo lejano solo sale si suele presentarse una sola empresa y el lote es grande; lo que no cabe en su flota, solo si ha dicho que va en UTE. NO DEBE decir con quién ir ni si otra empresa mira lo mismo. Lo que el anuncio no dice sale como duda, nunca como cero.

#### Escenario: No tiene vehículos suficientes
- CUANDO un concurso de Barcelona pide 20 autobuses y la empresa, de Barcelona, tiene 8
- ENTONCES no le sale, salvo que haya dicho que va en UTE; entonces lee cuántos le faltan

#### Escenario: Corrige su perfil
- CUANDO la empresa cambia sus vehículos, provincias, actividades, adaptados o UTE y guarda
- ENTONCES la lista se rehace con sus datos nuevos

#### Escenario: Avisos por correo
- CUANDO `para_ti_correo` está encendido y la persona tiene dada su casilla de novedades
- ENTONCES recibe como mucho un correo al día, de lunes a viernes, solo con lo nuevo y con cinco días o más de plazo, y con un enlace que quita los avisos sin entrar; lo avisado no se repite

#### Escenario: Correo en pruebas
- CUANDO `para_ti_correo` vale «prueba»
- ENTONCES solo reciben avisos las altas hechas con origen «prueba»

#### Escenario: Apagado
- CUANDO `para_ti` está apagado
- ENTONCES ni la lista ni los datos del encaje llegan al navegador, y solo el superadministrador los ve en su vista previa

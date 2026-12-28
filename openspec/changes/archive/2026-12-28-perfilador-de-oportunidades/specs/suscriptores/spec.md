## ADDED Requirements

## Requisito: Para ti (perfilador de oportunidades; apagado hasta el sí de Rainer)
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

#### Escenario: Apagado
- CUANDO `para_ti` está apagado
- ENTONCES ni la lista ni los datos del encaje llegan al navegador, y solo el superadministrador los ve en su vista previa

# perfilador-de-oportunidades

## Por qué
Petición de Rainer (28-12-2026): un perfilador automático que diga «qué oportunidad puede ser adecuada para quien» y que al suscriptor gratuito le avise. Que un contrato de 20 autobuses en Barcelona no le salga a una empresa de Málaga, salvo que sea muy rentable, ni a una de Barcelona con menos vehículos, salvo que vaya habitualmente en UTE.

## Qué cambia
- `src/perfilador.py`: compara lo que la empresa hace, dónde, con cuántos vehículos y si va en UTE con lo que pide cada concurso o ayuda (`necesita`, que ya manda Conocimiento). Reglas fijas, sin IA. Los casos de `tests/datos/perfilador-casos.json` son comunes con MOVO.
- «Para ti» en la zona de suscriptores: lo que encaja, con el porqué y lo que hay que mirar; y el perfil de la empresa, que ella corrige.
- Avisos por correo de lunes a viernes, uno como mucho al día, solo a quien marcó su casilla de novedades, sin repetir y con un enlace para dejarlos sin entrar.
- Migración 025: tres datos de la empresa y la lista de lo ya avisado.
- **Todo apagado** (`transport_iq.para_ti` y `para_ti_correo`). Con el sí de Rainer, y en el mismo cambio que lo encienda, el apartado «Si te suscribes a Transport IQ» de la privacidad añade: «dónde trabajas, si tienes vehículos adaptados y si vas con otras empresas, para enseñarte y, si lo pides, avisarte de los concursos y ayudas que encajan contigo. Lo decide una regla fija y no tiene ninguna consecuencia para ti».

## Lo que se descarta
Que lo decida una IA: no daría el mismo resultado dos veces ni podría explicarlo, y costaría dinero por cada empresa y cada día. Decir con quién ir en UTE: nunca se cuenta a una empresa lo que mira otra.

## Qué verás tú
Con tu sesión del gestor abierta: https://app.moticias.com/suscriptores/?previa=1#parati, con una empresa inventada de Granada de 6 a 20 vehículos.

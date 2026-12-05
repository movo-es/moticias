# Capacidad: perfiles-de-operadores (delta)

## ADDED Requisito: ficha con datos públicos o aprobada por la empresa
Una ficha de `data/operadores/<socio>/` se publica en estado «publicado» con sus fuentes, sin esperar a la empresa (decisión de Rainer, 05-12-2026): dice que la hizo la redacción con datos públicos y ofrece a la empresa corregirla, completarla o pedir que se retire. Si la empresa la aprueba, constan la fecha de aprobación y la de su permiso de publicación, y la ficha lo dice. Una ficha de un autónomo necesita siempre su permiso expreso. Las fichas «ejemplo» nunca se publican.

#### Escenario: alta desde el formulario
- CUANDO una empresa envía «Crea la ficha de tu empresa» con el permiso de tratamiento
- ENTONCES queda en `operadores_envios` como «recibido», con el texto exacto de cada casilla, y no se publica nada.

#### Escenario: sin permiso de tratamiento
- CUANDO falta la casilla obligatoria
- ENTONCES no se guarda nada y el formulario lo dice.

## ADDED Requisito: ningún dato personal en público
La ficha pública solo admite los campos de `directorio.campos_publicos`; nunca nombres de personas, correos o teléfonos personales, DNI ni domicilios. Lo privado (tecnología, capacidad libre, intereses, persona de contacto) va a la base privada.

## ADDED Requisito: uso por Movenbus con permiso
Movenbus ve los datos privados de una empresa solo si su último apunte del permiso «movenbus» es «dado». Sin él, solo recuentos de 5 empresas o más. Los permisos se apuntan sin borrar ni cambiar nada.

## ADDED Requisito: páginas para buscadores y asistentes
Directorio y ficha abren con una respuesta directa, llevan ItemList y Organization (con `memberOf` del socio) y se ven sin desbordar a 390 px.

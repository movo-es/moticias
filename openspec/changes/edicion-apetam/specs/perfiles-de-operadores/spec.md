# Capacidad: perfiles-de-operadores (delta)

## ADDED Requisito: ficha aprobada por la empresa
Una ficha de `data/operadores/<socio>/` solo se publica en estado «publicado», con la fecha de aprobación de la empresa, la de su permiso de publicación y sus fuentes. Una ficha de un autónomo necesita además su permiso expreso. Las fichas «ejemplo» nunca se publican.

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

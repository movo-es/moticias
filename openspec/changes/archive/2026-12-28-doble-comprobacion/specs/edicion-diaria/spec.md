# Cambios en edicion-diaria

La edición arranca a las 06:05 en vez de a las 07:05; el cierre no cambia.

## ADDED · Requisito: doble comprobación antes de publicar (cambio `doble-comprobacion`, decisión de Rainer, 28-12-2026)
Antes de publicar, un modelo distinto del que escribe abre las fuentes primarias de las licitaciones, las leyes y la regulación (también la europea), las noticias de importancia 4 o 5, el análisis y la apertura. Vale para la edición de la mañana, la redacción horaria y las ediciones extra. El resultado queda en `data/comprobado/AAAA-MM-DD.json` y se cuenta en el aviso al editor jefe, nunca en texto público.

#### Escenario: un dato no coincide con su fuente
- CUANDO el segundo modelo lee en la fuente primaria algo distinto de lo que dice la pieza
- ENTONCES la pieza se corrige, pierde ese dato o no sale; nunca se publica como estaba.

#### Escenario: no hay segundo modelo
- CUANDO el comprobador no arranca, se corta o faltan tokens
- ENTONCES la edición sale con las reglas de siempre, nada se anota como conforme y el aviso empieza por «SIN DOBLE COMPROBACIÓN».

#### Escenario: pieza menor
- CUANDO una noticia tiene importancia 3 o menos y no es licitación ni regulación ni abre la edición
- ENTONCES se publica sin este paso.

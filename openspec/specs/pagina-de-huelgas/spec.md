# Capacidad: pagina-de-huelgas

Lo que el sistema hace hoy. Cada bloque dice de qué cambio viene.

<!-- Del cambio `pagina-de-huelgas`, archivado el 2026-12-25 -->

### Requisito: Una dirección fija con las huelgas del transporte (25-12-2026)
El sistema SHALL publicar en `moticias.com/huelgas/` cada huelga conocida con su estado, sus días, quién convoca, sus servicios mínimos con enlace, sus fuentes y la fecha en que se comprobó. Ninguna ficha SHALL publicarse sin fuente ni fecha de comprobación.

#### Escenario: Faltan datos
- **WHEN** una ficha no tiene fuente, tiene fechas que no cuadran o servicios mínimos sin enlace
- **THEN** la página no se publica con ese fichero y sigue la anterior

### Requisito: El estado no se adelanta a los hechos
Una huelga convocada SHALL pasar sola a «En marcha» y a «Terminada» con sus fechas. Una sin ratificar o en suspenso SHALL seguir así hasta que alguien lo compruebe.

#### Escenario: Llega el día y no consta la ratificación
- **WHEN** es la fecha de inicio de una huelga «sin ratificar»
- **THEN** la página la sigue enseñando como «Sin ratificar»

### Requisito: Revisión diaria
La primera pasada de la redacción SHALL revisar cada día las listas del Ministerio y la fuente de cada huelga viva. Si a las 13 h de Madrid no consta la revisión, el sistema SHALL avisar por correo técnico; si pasa más de un día, la página SHALL decirlo al lector.

Si las listas del Ministerio no se abren, la revisión SHALL hacerse con cada resolución, quien convoca y la prensa, y la página SHALL decir al lector qué lista no se abría.

#### Escenario: Una huelga desconvocada conserva su resolución
- **WHEN** la única fuente de una huelga viva es la resolución de servicios mínimos del Ministerio
- **THEN** los datos no valen hasta que se añade una fuente de quien convoca o de la prensa

#### Escenario: Nadie la revisa
- **WHEN** la última revisión es de anteayer
- **THEN** la página enseña un aviso rojo que pide comprobar la fuente antes de viajar

### Requisito: Nada se borra
Una huelga terminada o desconvocada SHALL pasar a «Las que ya no siguen», con su fuente.

#### Escenario: Termina una huelga
- **WHEN** pasa su último día
- **THEN** deja el calendario y las fichas y queda en la lista del final

<!-- Del cambio `huelgas-que-afectan`, archivado el 2026-12-30 -->

### Requisito: Cada huelga dice a quién toca (30-12-2026)
Cada huelga que siga viva SHALL llevar en `afecta` los servicios, los lugares con sus coordenadas (o toda España) y la gravedad de 1 a 3, para que el calendario de imprevistos de Conocimiento sepa a quién avisar. Si está mal puesto, los datos no valen; si falta, la página se publica igual y la validación lo dice.

#### Escenario: Falta decir a quién toca
- **WHEN** se añade una huelga sin `afecta`
- **THEN** la página se publica y `validar` nombra la huelga

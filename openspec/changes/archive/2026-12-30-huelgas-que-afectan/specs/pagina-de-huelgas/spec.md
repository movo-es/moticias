## ADDED Requirements

### Requisito: Cada huelga dice a quién toca (30-12-2026)
Cada huelga que siga viva SHALL llevar en `afecta` los servicios, los lugares con sus coordenadas (o toda España) y la gravedad de 1 a 3, para que el calendario de imprevistos de Conocimiento sepa a quién avisar. Si está mal puesto, los datos no valen; si falta, la página se publica igual y la validación lo dice.

#### Escenario: Falta decir a quién toca
- **WHEN** se añade una huelga sin `afecta`
- **THEN** la página se publica y `validar` nombra la huelga

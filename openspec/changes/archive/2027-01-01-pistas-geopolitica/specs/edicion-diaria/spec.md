## ADDED Requirements

### Requirement: Pistas de geopolítica
La edición DEBE leer `data/pistas/geopolitica.json` y tratar cada pista como un titular de los sensores: se abre la fuente y se publica solo con las reglas de siempre (Rainer, 1-1-2027).

#### Scenario: Pista por confirmar
- **WHEN** una pista está `por_confirmar`
- **THEN** no se da por hecha y solo se publica si una fuente original la sostiene

#### Scenario: Sin fichero
- **WHEN** el fichero falta o tiene más de dos días
- **THEN** la edición sale igual, sin él

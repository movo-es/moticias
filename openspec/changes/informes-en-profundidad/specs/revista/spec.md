## ADDED Requirements

### Requirement: Informe en profundidad por edición
El sistema MUST componer un informe por edición (Tierra, Mar, Aire y Logística con todos los modos juntos), en PDF y en EPUB, sin máximo de páginas, con el tema investigado y las noticias publicadas del mes.

#### Scenario: Una cifra sin fuente
- **WHEN** una línea del informe lleva una cifra y ninguna fuente
- **THEN** el programa se detiene, dice qué línea es y no hace el PDF

#### Scenario: Noticias de logística
- **WHEN** se compone el informe de Tierra, Mar o Aire
- **THEN** las noticias de mercancías no salen en él, sino en el de Logística

#### Scenario: Entrega
- **WHEN** el informe está hecho
- **THEN** se entrega solo a quien lo ha pedido y no se publica en la web

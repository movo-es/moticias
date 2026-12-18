## AÑADIDO

#### Escenario: los temas se confirman solos (18-12-2026)
- DADO un tema «nuevo» con fiabilidad primaria o secundaria (del agente o del propio editor jefe)
- CUANDO pasa el cron `web_reintentos` (cada 20 minutos)
- ENTONCES se crea su encargo para la redacción horaria como si el editor jefe hubiera pulsado «Confirmar», queda en el historial «Confirmación automática (regla del editor jefe, 18-12-2026)» y la pieza sale con las reglas de siempre, avisando de lo crítico para poder retirarlo; lo que proponen otros perfiles sigue esperando su «Confirmar»

# Diseño

- **HTML y Chromium a PDF**, con maquetador propio (`maqueta.js`). Se descarta una herramienta de maquetación externa: costaría dinero y sacaría el contenido fuera. El texto se reparte por medida real y todo lo que no cabe avisa.
- **Plan por número en JSON.** La selección es una decisión editorial y queda escrita; el generador solo compone y comprueba.
- **Cifras de los gráficos escritas en el plan** y comprobadas contra la pieza. No se calculan.
- **Sin envío en el código**: el repositorio es público y la dirección de quien lo recibe no puede estar aquí.
- **Festivos**: solo los de toda España, calculados sin red.

## Más adelante: ediciones personalizadas
Mismo diseño y mismas piezas; cambia la selección. Un perfil (los de `data/perfiles/`) diría qué medios, temas y regiones pesan más, y saldría un plan por perfil. Condiciones: ningún texto se reescribe por perfil, cada edición pasa las mismas comprobaciones y la portada y La voz del editor son comunes. Encaja con las suscripciones, que se diseñan aparte.

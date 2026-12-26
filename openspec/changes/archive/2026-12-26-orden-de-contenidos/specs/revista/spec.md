## ADDED Requirements

## Requisito: el mismo orden en la tabla de contenidos y en las piezas
Diario y semanal, en PDF y en EPUB, siguen el orden de `src/orden.py`: tierra, mar y aire; dentro de cada medio, transporte de personas y después logística; por modo; dentro del modo, infraestructura, servicios, gestión y resto; a igualdad, primero lo más importante. Al final, lo común a todos los medios, el documento del día, las cifras, los breves y la agenda. La apertura del diario sigue en portada y La voz del editor, al principio de la semanal. Un apartado sin noticias no se enseña.
#### Escenario: un plan con los artículos desordenados
- CUANDO el plan de un número trae un artículo de aire antes que uno de tierra
- ENTONCES la revista sale con el de tierra delante, también en el sumario.

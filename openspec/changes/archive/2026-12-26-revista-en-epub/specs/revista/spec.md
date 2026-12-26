# Capacidad: revista

## ADDED Requirements

## Requisito: la misma edición, en EPUB
`src/revista_epub.py` hace, con la misma selección que el PDF, un EPUB 3 de texto adaptable que vale para cualquier lector de libros. La portada es la primera página. Al principio dice qué es MOTICIAS, con enlace a moticias.com. Cada pieza lleva en su cabecera «Volver al índice» y los enlaces de compartir. No envía ni publica nada.
#### Escenario: un gráfico sin versión para una columna
- CUANDO el plan trae un tipo de gráfico que el EPUB no sabe redibujar
- ENTONCES el EPUB no se genera y lo dice.
#### Escenario: demasiadas fotos
- CUANDO el fichero pasa de 7 MB, que el correo no admite
- ENTONCES las fotos se encogen por igual y, si aun así no cabe, no se genera y lo dice.

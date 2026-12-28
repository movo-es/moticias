# Lupa en la cabecera

## Por qué
La spec `buscador-web` describe un buscador que entiende y el índice se publica cada día, pero en www.moticias.com no hay ninguna lupa: el lector no puede buscar (hallazgo MOT-003 de la auditoría del 28-12-2026).

## Qué cambia
- Un botón de buscar en la cabecera de todas las páginas: campo ancho junto al logotipo en el ordenador y lupa junto a «Suscríbete» en el móvil.
- Un cuadro de búsqueda con lo que pide la spec: sinónimos del sector, lugar como filtro, comunidades vecinas, erratas y aviso si el índice falla. La búsqueda ocurre en el navegador: lo que se escribe no se envía ni se guarda.
- Lo primero, las noticias que llevan en el titular lo que se ha escrito; con tres o más que lo tratan todo, no se enseñan las que solo tocan una palabra.
- Erratas más prudentes que en la spec: con la regla anterior, «Movenbus» se convertía en «Monbus».
- Sin resultados, «Proponer este tema» abre un correo a la redacción con la búsqueda escrita. La spec decía «Pídela: la investigamos y la escribimos» y un formulario que no existe en la web; prometer en público escribir por encargo es una decisión de Rainer.

## Alternativa descartada
La búsqueda propia de Ghost: ya está cargada, pero solo mira palabras del titular y no entiende sinónimos, lugares ni erratas. Queda de reserva si el índice falla.

## Qué verás tú
En https://www.moticias.com/, arriba, la lupa. Prueba «licitaciones de autobús», «tranvía Melilla» y «aerpuerto».

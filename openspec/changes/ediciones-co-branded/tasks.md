# Tareas

- [x] 1. Pieza común `src/ediciones_especiales.py` (validar, fases, filtro, página, huella, publicar, altas, CSV) — `python3 -I tests/test_ediciones.py` en verde.
- [x] 2. Entrada `feriabus2027` y fondo `negativo` en el vertical — `validar` en orden; 27 piezas del sector.
- [x] 3. Índice y `tipos.json` con las ediciones (`src/export_search_index.py`).
- [x] 4. `m.js`: menú, reparto, negativo con logo, formulario con etiquetas y alta — comprobado en Chromium con datos de prueba, sin desbordar a 390 px.
- [x] 5. `api/gestor.py`: anuncios con logo y reparto, `edicion_alta`, `edicion_resumen`, `edicion_exportar` y pasada en `ghost_al_dia`.
- [x] 6. Migración 018 `ediciones_altas` con RLS y purga.
- [x] 7. Anuncios de Movenbus y Feriabus en negativo, reparto `feriabus2027`.
- [x] 8. Paso «1 ter» en la edición diaria; textos legales en borrador; instrucciones para la web de Feriabus.
- [ ] 9. Aplicar la migración 018 en Supabase «moticias».
- [ ] 10. Rainer aprueba el texto de cesión y da el titular de los datos; entonces `cesion.activa: true`.
- [ ] 11. Comprobar la página publicada y el menú en moticias.com tras la fusión.
- [ ] 12. Archivar.

## 6. Portada de revista (petición de Rainer, 5-12-2026: «muy muy visual, con imágenes e infografías»)

- [x] 6.1 La página va como una sola tarjeta HTML de Ghost (kg-card): sin ella Ghost quitaba el estilo y las fotos. Datos estructurados y CSS que oculta la cabecera del tema, en la inyección de la página. Comprobado con `tests/test_ediciones.py`.
- [x] 6.2 Portada: foto grande con la pieza que abre, cuenta atrás, dos destacadas con la ficha del evento, infografía «La edición en cifras» (con «© año Avionline S.L. y moticias.com»), rejilla de tarjetas y suscripción en banda oscura. Color propio por edición (`color`). Medido a 390 y 1.280 px sin desbordar.
- [x] 6.3 Portada de moticias.com: «La infografía del día» (cifras con fuente de la pieza que abre y la semana por medio) y el mapa, subidos bajo la apertura (`src/ghost_edicion.py`, `m.js` apartado 0 ter). El cron rehace la portada al cambiar `FORMATO_PORTADA`.
- [x] 6.4 Fotos en todas las tarjetas (6-12-2026): las fotos de `portal/img` se resuelven con `ghost-urls.json` también en Vercel (índice y ediciones); la pieza sin foto, o con una foto ya usada en la página, lleva una ilustración propia de estilo homogéneo (fondo del medio, pictograma, modo y la cifra del titular o su tema). Prueba en `tests/test_ediciones.py`.
- [x] 6.5 Fotos que no cargan (6-12-2026): las miniaturas de Wikimedia se piden en un ancho estándar (`ghost_publish.miniatura_estandar`, y `m.js` apartado 0 quater en lo que ya está en Ghost); si una foto falla, `m.js` la oculta sin dejar su texto alternativo ni su crédito encima del titular y deja el fondo de la marca.

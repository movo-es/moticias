# Tareas: edicion-apetam

## 1. Edición
- [x] 1.1 `verticals/socios/apetam.json` con marca, filtro, secciones y fuentes diarias. Verificación: JSON válido.
- [x] 1.2 Selector por los tres ejes y resumen con ejes. Verificación: `python3 -I tests/test_operadores.py` (Edicion).
- [x] 1.3 Perfil `data/perfiles/apetam.json` y feed `app/public/feed/apetam.json` (8 piezas el 05-12-2026). Verificación: widget pintado en una página de prueba a 390 px.
- [x] 1.4 Párrafo «Ediciones de socios» en la edición diaria, apagado mientras el socio esté en «propuesta».
- [x] 1.5 Entrada «apetam» en `verticals/movilidad.json → ediciones_especiales` (formato de `ediciones-co-branded`). Verificación: `python3 -I src/ediciones_especiales.py validar` y `… piezas apetam` (20 piezas el 05-12-2026).
- [ ] 1.6 Publicar `/apetam/` (lo hace solo el cron `ghost_al_dia` cuando la rama llegue a `main`).

## 2. Directorio
- [x] 2.1 Fichas, plantilla y dos ejemplos inventados. Verificación: `python3 -I src/operadores.py validar`.
- [x] 2.2 Páginas directorio, ficha y alta; maqueta. Verificación: sin desbordar a 390 y 1.200 px.
- [x] 2.3 Formulario `api/socios.py`. Verificación: pruebas del formulario con base falsa.
- [x] 2.4 Migración 019. Verificación: aplicada dos veces en un Postgres local; permisos y sellos no se pueden cambiar ni borrar.
- [x] 2.5 Rutas de Ghost.
- [ ] 2.6 Aplicar la 019 en Supabase «moticias» (SQL para pegar, tras el sí de Rainer).
- [ ] 2.7 Subir las rutas a Ghost y publicar páginas (`python3 -I src/operadores.py publicar`).
- [ ] 2.8 Pestaña «Socios» del gestor: cola de envíos, enviar la ficha a la empresa para que la apruebe, publicar y retirar (cambio aparte).

## 3. Sellos y legal
- [x] 3.1 Reglas propuestas (`docs/movenbus/sello.md`) y SVG en negativo. Verificación: pruebas de accesibilidad y vigencia.
- [x] 3.2 Borrador legal (`docs/legal/socios-perfiles-y-movenbus.md`).
- [ ] 3.3 Aprobación de Rainer y revisión de la asesoría.

## 4. APETAM
- [x] 4.1 Instrucciones para apetam.org (`docs/clientes/apetam/instrucciones-web.md`).
- [ ] 4.2 Logo en blanco y color de APETAM.

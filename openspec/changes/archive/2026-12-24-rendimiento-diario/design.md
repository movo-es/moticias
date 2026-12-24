# Decisiones técnicas
- **Contar en casa.** La estadística de Ghost no se puede leer con la clave de integración. `m.js` manda un aviso por página vista y la base solo suma: ni IP, ni cookie, ni identificador. La política de privacidad («Al leer la web») ya lo dice.
- **Comparar con cuidado.** Siete días completos contra los siete anteriores; mientras no haya tantos, los que haya (al menos dos y dos). El primer día, a medias, no cuenta. Una noticia de más de tres días que baja se marca como normal y no se propone tocarla.
- **Bing da páginas y búsquedas por semanas**; el total, por días. Google, por días y con dos o tres de retraso. Sin biblioteca de cifrado en el servidor, la firma de la cuenta de servicio se calcula con la biblioteca estándar y se prueba contra `openssl`.
- **Qué toca el repaso** lo eligen reglas fijas (`elegir_arreglos`); la IA solo redacta títulos y descripciones, sin cifras nuevas y sin cortar frases. Un commit por día. No toca lo deshecho, lo editado a mano ni lo de hace menos de 28 días.
- **Subir a Ghost conserva el destacado** para no devolver piezas viejas a la portada.
- **El destinatario del correo es un dato de persona**: vive en `seo_ajustes`, en la base privada.
- Descartado: una herramienta externa de analítica (otro proveedor, cookies y otra pantalla).

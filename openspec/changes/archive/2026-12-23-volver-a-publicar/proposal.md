# Volver a publicar no se cancela solo

Tras añadir una variable en Vercel hay que volver a publicar para que cuente. La regla que ahorra construcciones (`vercel.json → ignoreCommand`) lo cancelaba porque el código era el mismo. Ahora, si se vuelve a publicar la misma versión, se construye siempre; lo que solo cambia `openspec/` sigue sin construir.

## Qué verás tú
En https://vercel.com/movo2/moticias-app/deployments, un «Redeploy» termina en «Ready» y no en «Canceled».

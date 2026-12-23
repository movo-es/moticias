# Puerta de la agencia digital

La agencia digital del grupo necesita leer de MOTICIAS tres cosas y mandar dos (contrato `docs/prensa/contratos/moticias-agencia.v1.yaml`), y no había puerta.

- `app.moticias.com/api/v1/agencia/`: titulares de los sensores, huella en los asistentes de IA, repercusión comprobada, notas de prensa en ensayo y peticiones de contenido patrocinado (oportunidad en el CRM).
- **Tragedia** (decisión de Rainer, 23-12-2026: «Varios muertos, atentado o catástrofe»): para 24 horas la publicidad de todos los clientes de la agencia. Regla fija, sin IA (`src/tragedia.py`). Un solo muerto no cuenta.
- **Emisores** (decisión de Rainer, 23-12-2026): primero, solo los productos del grupo (`verticals → agencia.emisores`).
- No se devuelve ningún medio, tampoco el enlace del titular, porque su dirección lo delata: `url` va vacía (el contrato lo admite).
- No publica ni envía nada. La llave, `MOXO_LLAVE`, solo en Vercel; sin ella la puerta está cerrada.

## Qué verás tú
En https://app.moticias.com/gestor/?vista=prensa, «Notas de otros sistemas, en ensayo»; las peticiones de patrocinio, en el CRM con un siguiente paso para ese día.

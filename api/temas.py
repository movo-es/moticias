"""MOTICIAS · API de «Proponer un tema» (función de Vercel, Python, solo biblioteca estándar). Cambio `proponer-tema`, 28-12-2026.
La lógica está en src/temas.py y quién es el suscriptor lo dice src/miembro_ghost.py. Sin galletas: la sesión de Ghost viaja firmada
en `Authorization`, solo desde www.moticias.com.

  POST /api/temas?a=yo                      cuántos temas le quedan hoy y en qué están los últimos
  POST /api/temas?a=proponer  {texto}       la valoración y, si procede, el encargo a la redacción
  POST /api/temas?a=generar   {id}          ha visto lo que ya hay y quiere su pieza
  POST /api/temas?a=vale      {id}          lo que ya hay le vale
  GET  /api/temas?a=avisos                  el cron de cada hora: correo a quien propuso un tema que ya está publicado
  GET  /api/temas?a=resumen                 el cron diario: qué han propuesto los lectores, al editor jefe

Variables de entorno: las de src/bd.py, GHOST_URL, GHOST_ADMIN_KEY, BREVO_API_KEY, CRON_SECRET y la IA (AI_GATEWAY_API_KEY o el token de Vercel).
"""
import datetime
import hmac
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import bd as BD  # noqa: E402
import ghost_publish as G  # noqa: E402
import menciones as M  # noqa: E402
import miembro_ghost as MG  # noqa: E402
import seo  # noqa: E402
import temas as T  # noqa: E402

ORIGENES = ("https://www.moticias.com", "https://moticias.com")


def al_editor(asunto, cuerpo):
    v = T.vertical()
    return M.enviar_correo(asunto, cuerpo, v["productos"]["email"], M.remitentes_avisos(v))


def al_lector(correo, asunto, cuerpo):
    return M.enviar_correo(asunto, cuerpo, [correo], [x for x in M.remitentes_avisos(T.vertical()) if x[0].endswith("@moticias.com")])


def ghost():
    url, llave = os.environ.get("GHOST_URL"), os.environ.get("GHOST_ADMIN_KEY")
    if not url or not llave:
        raise RuntimeError("faltan GHOST_URL o GHOST_ADMIN_KEY")
    return G.admin_base(url.rstrip("/")), lambda: G.ghost_token(llave)


def correos_por_huella():
    return {T.huella(uuid): correo for uuid, correo in MG.todos(*ghost())}


def se_puede_leer(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers={"User-Agent": G.UA}), timeout=10) as r:
            return r.status == 200
    except (urllib.error.URLError, OSError):
        return False


class handler(BaseHTTPRequestHandler):
    def _enviar(self, estado, obj=None):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8") if obj is not None else b""
        self.send_response(estado)
        origen = self.headers.get("Origin") or ""
        if origen in ORIGENES:
            self.send_header("Access-Control-Allow-Origin", origen)
            self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
            self.send_header("Access-Control-Allow-Methods", "POST")
            self.send_header("Access-Control-Max-Age", "3600")
        self.send_header("Vary", "Origin")
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Robots-Tag", "noindex")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _atender(self, hacer):
        try:
            hacer(urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("a", [""])[0])
        except T.Error as e:
            self._enviar(e.estado, {"error": e.texto, "codigo": e.codigo})
        except (BD.ErrorBD, RuntimeError, OSError) as e:
            print("temas:", type(e).__name__, str(e)[:300])
            self._enviar(503, {"error": "Esto no está disponible ahora mismo. Prueba dentro de unos minutos.", "codigo": "fallo"})

    def do_OPTIONS(self):
        self._enviar(204)

    def do_GET(self):
        self._atender(self._get)

    def do_POST(self):
        self._atender(self._post)

    def _get(self, a):
        if a not in ("resumen", "avisos"):
            raise T.Error(404, "Eso no existe.")
        sec = os.environ.get("CRON_SECRET")
        if not sec or not hmac.compare_digest(self.headers.get("Authorization") or "", "Bearer " + sec):
            raise T.Error(401, "Solo el cron.")
        if a == "avisos":
            r = T.avisar(correos_por_huella, al_lector, se_puede_leer, datetime.datetime.now(datetime.timezone.utc).isoformat())
            return self._enviar(502 if r["fallidos"] else 200, dict(r, ok=not r["fallidos"]))
        r = T.resumen()
        if not r:
            return self._enviar(200, {"ok": True, "nota": "nadie ha propuesto nada"})
        ok, detalle = al_editor(r[0], r[1])
        if ok:  # si el correo falla, mañana se vuelve a contar
            T.resumido(r[2], datetime.datetime.now(datetime.timezone.utc).isoformat())
        self._enviar(200 if ok else 502, {"ok": ok, "propuestas": len(r[2]), "detalle": detalle[:200]})

    def _lector(self):
        try:
            correo = MG.correo_de((self.headers.get("Authorization") or "").removeprefix("Bearer ").strip())
        except MG.NoValido as e:
            print("temas · sesión no válida:", e)
            raise T.Error(401, "Entra con tu cuenta de MOTICIAS.", "sesion")
        base, token = ghost()
        m = MG.ficha(correo, base, token())
        if not m:
            raise T.Error(401, "Entra con tu cuenta de MOTICIAS.", "sesion")
        return {"lector": T.huella(m["uuid"]), "plan": m["plan"]}

    def _post(self, a):
        c = T.config()
        if not c["activo"]:
            raise T.Error(503, "Proponer temas todavía no está abierto.", "apagado")
        if (self.headers.get("Content-Type") or "").split(";")[0] != "application/json":
            raise T.Error(415, "Datos no válidos.")
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if not 0 <= n <= 5000:
                raise T.Error(413, "Demasiado grande.")
            d = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            raise T.Error(400, "Datos no válidos.")
        if not isinstance(d, dict):
            raise T.Error(400, "Datos no válidos.")
        if a not in ("yo", "proponer", "generar", "vale"):
            raise T.Error(404, "Eso no existe.")
        l = self._lector()
        if a == "yo":
            return self._enviar(200, T.mis_temas(l, c))
        if a == "vale":
            return self._enviar(200, T.le_vale(l, d.get("id")))
        r = T.proponer(l, d.get("texto"), c, seo._clave({k.lower(): v for k, v in self.headers.items()})) if a == "proponer" else T.generar(l, d.get("id"), c)
        if r["estado"] == "encargado" and not r.pop("repetido", False):
            # Aviso al momento. Si falla, el tema sigue encargado y sale en el resumen del día siguiente.
            try:
                ok, detalle = al_editor(*T.correo_encargo(r["id"]))
            except Exception as e:
                ok, detalle = False, str(e)
            if not ok:
                print("temas · aviso no enviado:", detalle[:200])
        self._enviar(200, r)

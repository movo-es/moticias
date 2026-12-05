"""MOTICIAS · API pública del directorio de operadores socios (función de Vercel, Python, solo biblioteca estándar).
Cambio OpenSpec `edicion-apetam` (05-12-2026).

  POST /api/socios?a=alta&socio=apetam   formulario «Crear la ficha» → base privada (operadores_envios), nunca publica

La revisión y la publicación de las fichas se hacen en el gestor (pestaña «Socios», tarea pendiente del cambio).
Variables de entorno: las de src/bd.py.
"""
import json, os, re, sys, urllib.parse
from http.server import BaseHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import operadores as OP  # noqa: E402

ORIGENES = ("https://www.moticias.com", "https://moticias.com", "https://moticias.ghost.io")


class handler(BaseHTTPRequestHandler):
    def _enviar(self, st, obj):
        b = obj.encode("utf-8") if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(st)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        o = self.headers.get("Origin") or ""
        if o in ORIGENES:
            self.send_header("Access-Control-Allow-Origin", o)
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Vary", "Origin")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Robots-Tag", "noindex")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _q(self):
        return {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).items()}

    def do_OPTIONS(self):
        self._enviar(204, "")

    def do_POST(self):
        q = self._q()
        socio = q.get("socio", "")
        if q.get("a") != "alta" or not re.fullmatch(r"[a-z][a-z0-9-]{1,30}", socio) or not os.path.exists(os.path.join(ROOT, "verticals", "socios", socio + ".json")):
            return self._enviar(404, {"error": "acción desconocida"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(min(n, 60000)) if n else b""
            if (self.headers.get("Content-Type") or "").startswith("application/x-www-form-urlencoded"):
                d = {}
                for k, v in urllib.parse.parse_qs(raw.decode("utf-8", "replace")).items():
                    d[k] = v if k in ("servicios", "certificados") else v[0]
                d["t"] = 999  # sin JavaScript no hay cronómetro; el campo trampa y el límite por origen siguen valiendo
            else:
                d = json.loads(raw or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self._enviar(400, {"error": "Datos no válidos"})
        ip = (self.headers.get("x-forwarded-for") or "").split(",")[0].strip()
        st, r = OP.recibir(d, ip, socio)
        return self._enviar(st, r)

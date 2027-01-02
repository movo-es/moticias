"""MOTICIAS · API de Transport IQ, la sección «Suscriptores» (función de Vercel, Python, solo biblioteca estándar).
Cambio OpenSpec `transport-iq-suscriptores` (22-12-2026). La lógica está en src/iq.py.

  POST /api/iq?a=recibir     la lectura diaria de Conocimiento, firmada por GitHub (sin contraseña compartida)
  GET  /api/iq?a=muestra     tres cifras y los recuentos, sin cuenta (página pública y recuadro de la portada)
  GET  /api/iq?a=formulario  opciones del alta y textos de los permisos
  POST /api/iq?a=alta · entrar · enlace · usar
  GET  /api/iq?a=yo · paquete                       con sesión (el paquete lleva las adjudicaciones valoradas si están encendidas)
  POST /api/iq?a=evento · deseo · perfil · salir · baja      con sesión
  POST /api/iq?a=sinavisos   quitar los avisos desde el enlace del correo, sin sesión
  GET  /api/iq?a=avisos      el cron de los avisos de oportunidades (apagado: `transport_iq.para_ti_correo`)
  GET  /api/iq?a=semanal     el cron de los miércoles: informe de altas, uso y deseos al editor jefe

Con `transport_iq.activo` apagado solo contestan `recibir` y `semanal`.
Variables de entorno: las de src/bd.py, BREVO_API_KEY y CRON_SECRET.
"""
import hmac
import json
import os
import sys
import urllib.parse
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import bd as BD  # noqa: E402
import iq as IQ  # noqa: E402

ORIGENES = ("https://www.moticias.com", "https://moticias.com", "https://moticias.ghost.io")


class handler(BaseHTTPRequestHandler):
    def _enviar(self, estado, obj, galleta=None, guardar=0):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        origen = self.headers.get("Origin") or ""
        if origen in ORIGENES:      # solo lee la muestra: sin galletas, no hay sesión que robar
            self.send_header("Access-Control-Allow-Origin", origen)
            self.send_header("Vary", "Origin")
        self.send_header("Cache-Control", "public, max-age=%d" % guardar if guardar else "no-store")
        self.send_header("X-Robots-Tag", "noindex")
        if galleta:
            self.send_header("Set-Cookie", galleta)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _accion(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        return q.get("a", [""])[0]

    def _cuerpo(self, tope):
        n = int(self.headers.get("Content-Length") or 0)
        if n > tope:
            raise IQ.Error(413, "Demasiado grande.")
        try:
            d = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            raise IQ.Error(400, "Datos no válidos.")
        if not isinstance(d, dict):
            raise IQ.Error(400, "Datos no válidos.")
        return d

    def _sesion(self):
        try:
            c = SimpleCookie(self.headers.get("Cookie") or "")
        except CookieError:
            c = {}
        s = IQ.sesion(c[IQ.COOKIE].value) if IQ.COOKIE in c else None
        if not s:
            raise IQ.Error(401, "Entra con tu cuenta.")
        return s

    def _atender(self, hacer):
        try:
            hacer()
        except IQ.Error as e:
            self._enviar(e.estado, {"error": e.texto})
        except BD.ErrorBD as e:
            print("transport-iq · base:", e)
            self._enviar(503, {"error": "Transport IQ no está disponible ahora mismo. Prueba dentro de unos minutos."})

    def do_GET(self):
        self._atender(self._get)

    def do_POST(self):
        self._atender(self._post)

    def _get(self):
        a, c = self._accion(), IQ.config()
        if a in ("semanal", "avisos"):
            sec = os.environ.get("CRON_SECRET")
            if not sec or not hmac.compare_digest(self.headers.get("Authorization") or "", "Bearer " + sec):
                raise IQ.Error(401, "Solo el cron.")
        if a == "avisos":
            r, b = IQ.avisar(c), IQ.enviar_boletin(c)
            return self._enviar(502 if r.get("fallos") or b.get("fallos") else 200, dict(r, boletin=b))
        if a == "semanal":
            if not IQ.activo(c):
                return self._enviar(200, {"ok": True, "nota": "apagado"})
            import menciones as M
            v = IQ.vertical()
            asunto, cuerpo = IQ.informe_semanal(IQ.semana(), c)
            ok, detalle = M.enviar_correo(asunto, cuerpo, v["productos"]["email"], M.remitentes_avisos(v))
            return self._enviar(200 if ok else 502, {"ok": ok, "detalle": detalle[:200]})
        if not IQ.activo(c):
            raise IQ.Error(503, "Transport IQ todavía no está abierto.")
        if a == "muestra":
            return self._enviar(200, IQ.muestra(IQ.paquete()), guardar=900)
        if a == "formulario":
            return self._enviar(200, IQ.formulario(c), guardar=900)
        if a == "yo":
            return self._enviar(200, {"yo": IQ.mis_datos(self._sesion()), "formulario": IQ.formulario(c), "aviso_prueba": c["aviso_prueba"]})
        if a == "paquete":
            s = self._sesion()      # primero la sesión: sin ella no se lee nada, tampoco la valoración
            q = IQ.para_suscriptor(IQ.paquete(), c, s)
            import adjudicaciones as AD
            ad = AD.para_suscriptor()
            if ad:
                q["adjudicaciones"] = ad
            return self._enviar(200, q)
        raise IQ.Error(404, "Eso no existe.")

    def _post(self):
        a, c = self._accion(), IQ.config()
        if a == "recibir":
            token = (self.headers.get("Authorization") or "").removeprefix("Bearer ").strip()
            return self._enviar(200, IQ.recibir(token, self._cuerpo(4_000_000), c))
        if not IQ.activo(c):
            raise IQ.Error(503, "Transport IQ todavía no está abierto.")
        if (self.headers.get("Content-Type") or "").split(";")[0] != "application/json":
            raise IQ.Error(415, "Datos no válidos.")
        d = self._cuerpo(20_000)
        if a == "alta":
            ip = (self.headers.get("x-forwarded-for") or "").split(",")[0].strip()
            return self._enviar(200, IQ.alta(d, ip, c))
        if a == "entrar":
            return self._enviar(200, {"ok": True}, IQ.galleta(IQ.entrar(d.get("correo"), d.get("clave"))))
        if a == "enlace":
            return self._enviar(200, IQ.pedir_enlace(d.get("correo"), "clave" if d.get("para") == "clave" else "entrar", c))
        if a == "usar":
            s, r = IQ.usar_enlace(str(d.get("enlace") or ""), d.get("clave"))
            return self._enviar(200, r, IQ.galleta(s) if s else None)
        if a == "sinavisos":
            return self._enviar(200, IQ.sin_avisos(str(d.get("enlace") or ""), c))
        if a == "salir":
            return self._enviar(200, {"ok": True}, IQ.galleta())
        s = self._sesion()
        if a == "evento":
            return self._enviar(200, IQ.evento(s, d.get("tipo"), d.get("objeto")))
        if a == "deseo":
            return self._enviar(200, IQ.deseo(s, d.get("texto")))
        if a == "perfil":
            return self._enviar(200, IQ.guardar_perfil(s, d, c))
        if a == "baja":
            return self._enviar(200, IQ.baja(s), IQ.galleta())
        raise IQ.Error(404, "Eso no existe.")

"""MOTICIAS · Mapa de noticias para Google: https://app.moticias.com/noticias.xml (función de Vercel, solo lectura y pública).
Cambio `mas-visitas` (25-12-2026). Todo está en src/mapa_noticias.py. Se guarda diez minutos en la red de Vercel; si Ghost no
contesta, 503 (Google lo reintenta), nunca un mapa vacío que parezca bueno."""
import datetime, os, sys
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import mapa_noticias as MN  # noqa: E402


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            v, ahora = MN.vertical(), datetime.datetime.now(datetime.timezone.utc)
            st, cuerpo, tipo, cache = 200, MN.xml(MN.leer(v, ahora), ahora), "application/xml", "public, max-age=0, s-maxage=600, stale-while-revalidate=3600"
        except Exception as e:  # noqa: BLE001
            print("mapa de noticias:", str(e)[:200])
            st, cuerpo, tipo, cache = 503, "El mapa de noticias no está disponible ahora.\n", "text/plain", "no-store"
        datos = cuerpo.encode("utf-8")
        self.send_response(st)
        self.send_header("Content-Type", tipo + "; charset=utf-8")
        self.send_header("Cache-Control", cache)
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

"""Pruebas sin red del aviso a Bing (cambio OpenSpec `aviso-a-buscadores`, 16-12-2026).

  python3 -I tests/test_buscadores.py
"""
import datetime, json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import buscadores as BU  # noqa: E402

V = json.load(open(os.path.join(ROOT, "verticals", "movilidad.json"), encoding="utf-8"))
UTC = datetime.timezone.utc
AHORA = datetime.datetime(2026, 12, 16, 11, 0, tzinfo=UTC)
MAPA = ('<?xml version="1.0"?><urlset>'
        '<url><loc>https://www.moticias.com/nueva/</loc><lastmod>2026-12-16T07:00:13.000Z</lastmod></url>'
        '<url><loc>https://www.moticias.com/ayer/</loc><lastmod>2026-12-15T09:00:00.000Z</lastmod></url>'
        '<url><loc>https://www.moticias.com/vieja/</loc><lastmod>2026-12-01T09:00:00.000Z</lastmod></url>'
        '<url><loc>https://otro.example/x/</loc><lastmod>2026-12-16T08:00:00.000Z</lastmod></url>'
        '<url><loc>https://www.moticias.com/sin-fecha/</loc></url></urlset>')


class Aviso(unittest.TestCase):
    def test_lee_el_mapa(self):
        filas = BU.leer_mapa(MAPA)
        self.assertEqual(len(filas), 5)
        self.assertEqual(filas[0][1], datetime.datetime(2026, 12, 16, 7, 0, 13, tzinfo=UTC))
        self.assertIsNone(filas[4][1])

    def test_elige_recientes_del_sitio_mas_nuevas_primero(self):
        r = BU.elegir(BU.leer_mapa(MAPA), set(), AHORA)
        self.assertEqual([u for u, _ in r], ["https://www.moticias.com/nueva/", "https://www.moticias.com/ayer/"])

    def test_no_repite_lo_avisado(self):
        filas = BU.leer_mapa(MAPA)
        ya = {BU.huella(u, c) for u, c in filas if u.endswith("/nueva/")}
        self.assertEqual([u for u, _ in BU.elegir(filas, ya, AHORA)], ["https://www.moticias.com/ayer/"])

    def test_una_republicacion_se_vuelve_a_avisar(self):
        viejo = {BU.huella("https://www.moticias.com/nueva/", datetime.datetime(2026, 12, 15, 7, 0, tzinfo=UTC))}
        self.assertIn("https://www.moticias.com/nueva/", [u for u, _ in BU.elegir(BU.leer_mapa(MAPA), viejo, AHORA)])

    def test_tope(self):
        self.assertEqual(len(BU.elegir(BU.leer_mapa(MAPA), set(), AHORA, maximo=1)), 1)
        self.assertEqual(BU.elegir(BU.leer_mapa(MAPA), set(), AHORA, maximo=0), [])

    def test_ajustes_del_vertical(self):
        a = BU.ajustes(V)
        self.assertTrue(a["activo"])
        self.assertEqual(a["sitio"], "https://www.moticias.com/")
        self.assertLessEqual(a["por_pasada"], a["por_dia"])

    def test_la_clave_no_sale_en_los_errores(self):
        import urllib.request
        orig = urllib.request.urlopen
        def falla(req, timeout=0):
            raise urllib.error.URLError("sin red para " + req.full_url)
        urllib.request.urlopen = falla
        try:
            ok, det = BU.enviar_bing("CLAVE-SECRETA", "https://www.moticias.com/", ["https://www.moticias.com/x/"])
        finally:
            urllib.request.urlopen = orig
        self.assertFalse(ok)
        self.assertNotIn("CLAVE-SECRETA", det)


if __name__ == "__main__":
    unittest.main()

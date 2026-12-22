"""Páginas legales y boletín diario: apagados mientras no lo diga Rainer, y sin poder mandar dos veces (22-12-2026)."""
import copy
import datetime
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import ghost_boletin as B  # noqa: E402
import ghost_legales as L  # noqa: E402

V = B.vertical()


def pieza(i, **k):
    return dict({"id": "p%d" % i, "title": "Título %d" % i, "subtitle": "Sub", "summary": "Resumen", "status": "publicado", "image": {"src": "x"},
                 "tipo_contenido": "noticia", "kind": "noticia", "medio": "mar", "importancia": 2, "published_at": "2026-12-21T07:%02d:00+01:00" % i}, **k)


class Ghost:
    """Ghost de mentira: apunta las llamadas."""
    def __init__(self, hay=404, estado="sent"):
        self.hay, self.estado, self.llamadas = hay, estado, []

    def admin_base(self, u): return u

    def ghost_token(self, k): return "t"

    def api(self, m, url, tok, body=None):
        self.llamadas.append((m, url, body))
        if m == "GET":
            return self.hay, {"posts": [{"id": "1", "status": self.estado}]} if self.hay == 200 else {}
        return 200, {"posts": [{"id": "1", "updated_at": "x"}]}


class Boletin(unittest.TestCase):
    ahora = datetime.datetime(2026, 12, 21, 8, 15, tzinfo=B.TZ)

    def encendido(self):
        v = copy.deepcopy(V); v["boletin_diario"]["activo"] = True
        return v

    def test_apagado_no_llama_a_nadie(self):
        v = copy.deepcopy(V); v["boletin_diario"]["activo"] = False
        g = Ghost()
        self.assertTrue(B.al_dia("https://x", "a:b", v, self.ahora, g)["apagado"])
        self.assertEqual(g.llamadas, [])

    def test_encendido_manda_una_vez(self):
        g = Ghost()
        self.assertTrue(B.al_dia("https://x", "a:b", self.encendido(), self.ahora, g)["enviado"])
        self.assertEqual([m for m, _, _ in g.llamadas], ["GET", "POST", "PUT"])
        self.assertIn("newsletter=default-newsletter", g.llamadas[2][1])
        self.assertTrue(g.llamadas[1][2]["posts"][0]["email_only"])

    def test_si_ya_existe_o_ghost_duda_no_manda(self):
        for g in (Ghost(200), Ghost(200, "draft"), Ghost(500), Ghost(429)):
            B.al_dia("https://x", "a:b", self.encendido(), self.ahora, g)
            self.assertEqual([m for m, _, _ in g.llamadas], ["GET"])

    def test_fuera_de_hora(self):
        g = Ghost()
        self.assertTrue(B.al_dia("https://x", "a:b", self.encendido(), self.ahora.replace(hour=13), g)["fuera_de_hora"])
        self.assertEqual(g.llamadas, [])

    def test_solo_lo_visible_y_editorial(self):
        arts = [pieza(1), pieza(2, tipo_contenido="nota_de_prensa"), pieza(3, tipo_contenido="patrocinado"), pieza(4, status="borrador"),
                pieza(5, image=None), pieza(6, published_at="2026-12-21T09:00:00+01:00"), pieza(7, published_at="2026-12-20T08:00:00+01:00")]
        self.assertEqual([a["id"] for a in B.piezas_de(self.ahora, arts, V)], ["p1"])

    def test_tope_y_apertura(self):
        ps = [pieza(i) for i in range(1, 21)]
        r = B.construir({"date": "2026-12-21", "lead_id": "p9"}, ps, V)
        self.assertEqual(r["title"], "Título 9")
        self.assertEqual(r["html"].count("utm_campaign=diario"), 13)
        self.assertIn("Ver 8 noticias más", r["html"])
        self.assertIsNone(B.construir({"date": "2026-12-21"}, [], V))


class Legales(unittest.TestCase):
    def test_textos_completos(self):
        c = L.cfg(V)
        for p in c["paginas"]:
            pag = L.construir(p, c)
            self.assertNotIn("fecha de publicación", pag["html"])
            self.assertNotIn("[", pag["html"])
            self.assertNotIn("**", pag["html"])

    def test_el_pie_enlaza_solo_si_estan_publicadas(self):
        v = copy.deepcopy(V)
        v["paginas_legales"]["activo"] = False
        self.assertEqual(L.enlaces(v), [])
        self.assertTrue(L.al_dia("https://x", "a:b", v)["apagadas"])
        v["paginas_legales"]["activo"] = True
        self.assertEqual(len(L.enlaces(v)), 4)


class PasosDelCron(unittest.TestCase):
    def test_avisa_a_la_tercera_y_una_vez(self):
        sys.path.insert(0, os.path.join(ROOT, "api"))
        import gestor as GE
        filas, correos = [], []
        class BD:  # noqa: E306
            configurada = staticmethod(lambda: True)
            leer = staticmethod(lambda *a, **k: list(filas))
            registrar = staticmethod(lambda *a: filas.append(a))
        antes = GE.BD, GE.M.enviar_correo
        GE.BD, GE.M.enviar_correo = BD, lambda *a, **k: correos.append(a) or (True, "")
        try:
            for _ in range(5):
                GE.pasos_vigilar({"agenda": {"ok": False, "error": "x"}, "socios": {"ok": True}})
        finally:
            GE.BD, GE.M.enviar_correo = antes
        self.assertEqual((len(filas), len(correos)), (3, 1))
        self.assertEqual(correos[0][2], ["sistema@avionline.es"])  # lo técnico, nunca al buzón personal
        self.assertEqual(GE._fallo_de({"ok": True, "paginas": {"a": {"ok": False, "error": "e"}}}), "e")

    def test_sin_buzon_de_sistema_no_se_pierde_el_aviso(self):
        import menciones as M
        self.assertEqual(M.para_sistema({"productos": {"email": ["a@b.es"]}}), ["a@b.es"])
        self.assertEqual(M.para_sistema(V), ["sistema@avionline.es"])

    def test_vercel_lleva_lo_que_el_cron_lee(self):
        """El mapa de la agenda no viajaba a Vercel y la agenda estuvo congelada del 30-11 al 22-12-2026."""
        with open(os.path.join(ROOT, ".vercelignore")) as f:
            t = f.read().split()
        for r in ("!portal/spain.js", "!portal/data", "!docs/legal"):
            self.assertIn(r, t)
        self.assertNotIn("portal/", t)
        self.assertNotIn("docs/", t)


if __name__ == "__main__":
    unittest.main()

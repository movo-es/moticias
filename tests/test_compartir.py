"""Pruebas sin red de «Compartir en LinkedIn» (cambio OpenSpec `compartir-en-linkedin`, 07-12-2026).

  python3 -I tests/test_compartir.py
"""
import glob, json, os, sys, unittest, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import compartir as CP  # noqa: E402
from ghost_publish import extracto  # noqa: E402

V = json.load(open(os.path.join(ROOT, "verticals", "movilidad.json"), encoding="utf-8"))


class Linkedin(unittest.TestCase):
    def pieza(self, **k):
        a = {"id": "prueba-pieza", "title": "Titular", "summary": "Primera frase de la pieza. Segunda frase con más contexto.", "status": "publicado"}
        a.update(k)
        return a

    def test_texto_entradilla_enlace_y_firma(self):
        r = CP.linkedin(self.pieza(), V)
        self.assertTrue(r["texto"].startswith(extracto(self.pieza()["summary"])))
        self.assertIn("Suscríbete gratis para seguir leyendo: https://www.moticias.com/prueba-pieza/?utm_source=linkedin", r["texto"])
        self.assertTrue(r["texto"].endswith("moticias.com - Noticias con M de Movilidad y Transportes"))
        self.assertTrue(r["abrir"].startswith("https://www.linkedin.com/feed/?shareActive=true&text="))
        self.assertEqual(urllib.parse.unquote(r["abrir"].split("text=", 1)[1]), r["texto"])

    def test_solo_publicadas(self):
        self.assertIsNone(CP.linkedin(self.pieza(status="pendiente"), V))
        self.assertIsNone(CP.linkedin(self.pieza(status="retirada"), V))

    def test_apagado(self):
        v = json.loads(json.dumps(V)); v["redes"]["linkedin"]["activo"] = False
        self.assertIsNone(CP.linkedin(self.pieza(), v))

    def test_todas_las_piezas_caben(self):
        for f in glob.glob(os.path.join(ROOT, "data", "articles", "*.json")):
            r = CP.linkedin(json.load(open(f, encoding="utf-8")), V)
            if r:
                self.assertLessEqual(len(r["texto"]), CP.MAX_LINKEDIN, f)
                self.assertNotIn("{", r["texto"], f)


class Pantallas(unittest.TestCase):
    def test_gestor_y_menu(self):
        self.assertIn("function cajaLinkedin", open(os.path.join(ROOT, "app/public/gestor/index.html"), encoding="utf-8").read())
        self.assertIn('enlace(m[1], "linkedin")', open(os.path.join(ROOT, "app/public/sitio/m.js"), encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main()

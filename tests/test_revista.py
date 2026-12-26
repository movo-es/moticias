"""Pruebas sin red de la revista en PDF (cambio OpenSpec `revista-en-pdf`).

  python3 -I tests/test_revista.py
"""
import datetime, glob, json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import revista as R  # noqa: E402

D = datetime.date


class Revista(unittest.TestCase):
    def test_el_diario_no_sale_en_festivo_ni_fin_de_semana(self):
        for d in (D(2026, 12, 25), D(2027, 1, 1), D(2027, 1, 6), D(2027, 3, 26), D(2026, 12, 26), D(2026, 12, 27)):
            self.assertFalse(R.laborable(d), d)
        for d in (D(2026, 12, 23), D(2026, 12, 24), D(2026, 12, 28), D(2027, 3, 25)):
            self.assertTrue(R.laborable(d), d)

    def test_un_numero_que_no_esta_en_la_pieza_no_entra_en_un_grafico(self):
        a = {"id": "x", "title": "Obras por 523,2 millones", "body_md": "Suman 1.008 millones."}
        self.assertEqual(R.comprobar_graficos({"datos": [{"valor": 523.2}, {"valor": 1008}]}, a), [])
        self.assertEqual(len(R.comprobar_graficos({"datos": [{"valor": 523}, {"valor": 999}]}, a)), 2)

    def test_comunicados_y_patrocinado_quedan_fuera(self):
        ini, fin = (datetime.datetime(2026, 1, 1, tzinfo=R.T_Z), datetime.datetime(2026, 12, 23, 23, tzinfo=R.T_Z))
        piezas = R.publicadas(R.GE_vertical(), ini, fin)
        self.assertTrue(piezas)
        self.assertFalse([a["id"] for a in piezas if a.get("tipo_contenido") in ("nota_de_prensa", "patrocinado") or a.get("status") == "retirada"])

    def test_cada_numero_tiene_su_portada_y_abre_con_la_voz(self):
        for f in glob.glob(os.path.join(ROOT, "revista", "numeros", "*.json")):
            n = json.load(open(f, encoding="utf-8"))
            self.assertTrue(os.path.exists(os.path.join(ROOT, "revista", "portadas", n["portada"]["ilustracion"])))
            self.assertEqual([p["tipo"] for p in n["paginas"]][:2], ["sumario", "voz"], f)

    def test_la_marca_es_la_de_la_web(self):
        self.assertIn("#0033A1", R.MARCA)
        self.assertIn("#8FD0FF", R.MARCA_NEG)
        for f in glob.glob(os.path.join(ROOT, "revista", "*.css")) + glob.glob(os.path.join(ROOT, "revista", "portadas", "*.svg")) + [os.path.join(ROOT, "src", "revista.py")]:
            self.assertIsNone(re.search(r"#(e9b532|0f1f33|2b7a8c|c8452d)", open(f, encoding="utf-8").read(), re.I), f)

    def test_cada_pieza_se_puede_compartir_por_correo_linkedin_y_redes(self):
        a = {"id": "x", "title": "Un 25 % más & «obras»", "slug": "x"}
        e = dict(R.enlaces_compartir(a))
        self.assertEqual(list(e), ["Correo", "LinkedIn", "X", "Facebook", "WhatsApp"])
        self.assertTrue(e["Correo"].startswith("mailto:?subject="))  # sin destinatario: lo pone quien comparte
        from urllib.parse import quote
        for h in e.values():
            self.assertIn(quote(R.url(a), safe=""), h)
            self.assertNotRegex(h, r"[\s«»]|%(?![0-9A-F]{2})")
        self.assertEqual(R.compartir(a).count("<a "), 5)

    def test_ninguna_direccion_de_correo_en_la_revista(self):
        fs = glob.glob(os.path.join(ROOT, "revista", "*.*")) + glob.glob(os.path.join(ROOT, "revista", "numeros", "*"))
        for f in fs + [os.path.join(ROOT, "src", "revista.py"), os.path.join(ROOT, ".claude", "commands", "revista.md")]:
            self.assertIsNone(re.search(r"[\w.]+@[\w-]+\.\w{2,}", open(f, encoding="utf-8").read()), f)


if __name__ == "__main__":
    unittest.main()

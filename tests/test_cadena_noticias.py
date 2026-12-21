"""La cadena titular → cola → redacción → foto → publicación, sin red (cambio `fotos-que-no-bloquean`, 22-12-2026).

  python3 -I tests/test_cadena_noticias.py
"""
import json, os, pathlib, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import cola as CO  # noqa: E402
import fotos as FO  # noqa: E402


class Cola(unittest.TestCase):
    def test_mismo_hecho_otras_palabras(self):
        a = CO.clave_hecho("Los sindicatos convocan huelga indefinida de conductores profesionales en enero")
        b = CO.clave_hecho("Todos los sindicatos convocan huelga indefinida en el transporte por carretera a partir de enero")
        otra = CO.clave_hecho("Los sindicatos de transporte convocan una huelga estatal de autobuses a partir del 15 de enero")
        self.assertEqual(CO.clave_parecida(b, [a]), a)
        self.assertEqual(CO.clave_parecida(otra, [a]), otra)   # otra huelga: tema aparte
        self.assertEqual(CO.clave_parecida(b, []), b)

    def test_respeta_los_modos_que_vienen_puestos(self):
        t = CO.normalizar({"titulo": "Carga aérea: la tasa de tres euros a los paquetes", "modos": ["carga-aerea"], "avisos": []}, rutina="tendencias")
        self.assertEqual(t["modos"], ["carga-aerea"])

    def test_sql_suma_el_aviso_al_tema_abierto(self):
        f = CO.normalizar({"titulo": "Un hecho cualquiera del sector del autobús", "avisos": [{"texto": "aviso", "url": "https://e.es/a"}]}, rutina="batida")
        sql = CO.sql_insertar([f])
        self.assertIn("clave_hecho", sql)
        self.assertIn("update cola_temas", sql.lower())


class Fotos(unittest.TestCase):
    def test_licencias(self):
        self.assertEqual(FO.licencia_admitida("CC BY-SA 4.0"), "CC BY-SA 4.0")
        for mala in ("CC BY-NC 2.0", "CC BY-ND 4.0", "GFDL", ""):
            self.assertIsNone(FO.licencia_admitida(mala), mala)

    def test_ninguna_pieza_publicada_usa_una_foto_que_no_existe(self):
        cred = json.loads(pathlib.Path(os.path.join(ROOT, "portal", "img", "credits.json")).read_text(encoding="utf-8"))
        ghost = json.loads(pathlib.Path(os.path.join(ROOT, "portal", "img", "ghost-urls.json")).read_text(encoding="utf-8"))
        texto = json.dumps(ghost)
        malas = []
        for n in os.listdir(os.path.join(ROOT, "data", "articles")):
            a = json.loads(pathlib.Path(os.path.join(ROOT, "data", "articles", n)).read_text(encoding="utf-8"))
            src = (a.get("image") or {}).get("src", "") if isinstance(a.get("image"), dict) else ""
            if a.get("status") == "publicado" and src.startswith("img/"):
                f = os.path.basename(src)
                if not os.path.exists(os.path.join(ROOT, "portal", "img", f)) and f not in texto and f[:-4] not in texto:
                    malas.append((n, src))
        self.assertEqual(malas, [])
        self.assertTrue(cred)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""El asesor de la sala de prensa recomienda una sola cosa, y sus frases no llevan códigos ni plurales con paréntesis."""
import contextlib, io, json, os, re, sys, unittest

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, "src"))
import prensa_asesor as A  # noqa: E402


def recs(puntos=81, dest=62, medios=49, terr=("andalucia",), objetivo="noticia", tipo="noticia"):
    an = {"puntuacion": puntos, "tipo": tipo, "ejes": {"submodo": "autobus", "modo": "tierra", "territorios": list(terr), "temas": []}}
    return A.recomendar(an, None if dest is None else {"individual": dest, "medios": medios}, [], None, objetivo)


class Recomendacion(unittest.TestCase):
    def test_siempre_una_sola(self):
        for p in (30, 60, 72, 81, 95):
            for d, m in ((None, 0), (0, 0), (1, 1), (12, 1), (62, 49)):
                for t in (("andalucia",), ("estado",), ("andalucia", "murcia")):
                    for o in ("noticia", "lanzamiento", "marca", "venta"):
                        with self.subTest(p=p, d=d, m=m, t=t, o=o):
                            r = recs(p, d, m, t, o)
                            self.assertEqual(sum(1 for x in r if x["recomendado"]), 1)
                            self.assertNotRegex(" ".join(x["porque"] for x in r), r"\(s\)|\(es\)|None|undefined")

    def test_la_nota_de_la_captura(self):
        r = {x["id"]: x for x in recs()}
        self.assertTrue(r["difusion"]["recomendado"])
        self.assertIn("62 periodistas y redacciones", r["difusion"]["porque"])
        self.assertIn("49 medios", r["difusion"]["porque"])
        self.assertIn("Andalucía", r["difusion-plus"]["porque"])
        self.assertNotIn("andalucia", r["difusion-plus"]["porque"])

    def test_la_pagina_solo_usa_datos_que_llegan(self):
        h = open(os.path.join(R, "app", "public", "prensa", "index.html"), encoding="utf-8").read()
        api = open(os.path.join(R, "api", "prensa.py"), encoding="utf-8").read()
        manda = set(re.findall(r'"(\w+)": aud\["', api))
        self.assertTrue(manda)
        self.assertLessEqual(set(re.findall(r"\bau\.(\w+)", h)), manda)


class RevisionConIA(unittest.TestCase):
    NOTA = {"titulo": "Autocares Prueba abre una línea", "subtitulo": "", "organizacion": "Autocares Prueba",
            "cuerpo": "Autocares Prueba abre el 12 de enero una línea entre Granada y Guadix con 6 salidas diarias. " * 3}

    def pasa(self, clave="x", pide=None):
        with contextlib.redirect_stderr(io.StringIO()) as e:
            r = A.ia(self.NOTA, A.analizar(self.NOTA), clave, pide)
        self.registro = e.getvalue()
        return r

    def test_un_fallo_no_ensena_nada_tecnico(self):
        def cae(*a):
            raise OSError("HTTP 401 token")
        for clave, pide in ((None, None), ("x", cae), ("x", lambda *a: ("no es json", {})), ("x", lambda *a: ('{"titulares": []}', {}))):
            r = self.pasa(clave, pide)
            self.assertEqual(r, {"error": A.CAIDA})
            self.assertNotRegex(r["error"], r"[A-Z]{3,}|_|\d")
            self.assertIn("revisión con IA", self.registro)

    def test_piensa_poco_y_el_registro_dice_por_que_fallo(self):
        visto = []
        self.pasa(pide=lambda *a: (visto.append(a), ("", {"choices": [{"finish_reason": "length"}], "usage": {"completion_tokens": 9000}}))[1])
        self.assertEqual(visto[0][-1], "low")
        self.assertIn("length", self.registro)

    def test_avisa_de_las_cifras_que_no_estaban(self):
        sale = {"titulares": ["Autocares Prueba une Granada y Guadix con 6 salidas"], "entradilla": "Desde el 12 de enero.", "recortada": "Llevará a 900 viajeros.",
                "preguntas_periodista": ["¿Cuánto cuesta?"], "riesgos": []}
        r = self.pasa(pide=lambda *a: ("```json\n%s\n```" % json.dumps(sale), {}))
        self.assertEqual(r["cifras_nuevas"], ["900"])
        self.assertEqual(r["titulares"], sale["titulares"])

    def test_las_pautas_no_llevan_huecos_entre_corchetes(self):
        p = A.analizar(self.NOTA)["propuestas"]
        self.assertNotRegex(json.dumps(p, ensure_ascii=False).replace("[\"", "").replace("[]", ""), r"\[[A-ZÁÉÍÓÚa-z]")
        self.assertIn("quién (Autocares Prueba)", p["entradilla_partes"])
        self.assertIn("dónde (Andalucía)", p["entradilla_partes"])


if __name__ == "__main__":
    unittest.main()

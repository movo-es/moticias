#!/usr/bin/env python3
"""Pruebas sin red del rendimiento, el repaso diario y el correo semanal (cambio rendimiento-diario). python3 -I tests/test_rendimiento.py"""
import base64, datetime, json, os, re, subprocess, sys, tempfile, unittest
from unittest import mock
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [os.path.join(RAIZ, "src"), os.path.join(RAIZ, "api")]
import rendimiento as RE
import gestor as GE

HOY = datetime.date(2026, 12, 24)
AJ = RE.ajustes({})


def pieza(i, **k):
    return {"id": i, "title": "Título de " + i, "status": "publicado", "kind": "noticia", "date": "2026-12-01", "importancia": 3, "tags": ["Metro", "Obras", "Madrid"],
            "modo": "ferroviario", "temas": ["inversion"], "territorios": ["madrid"], "summary": "Resumen", **k}


def dia(n):
    return (HOY - datetime.timedelta(days=n)).isoformat()


def visitas(p, ahora, antes, o="google"):
    return [[dia(1 + i), p, o, ahora] for i in range(7)] + [[dia(8 + i), p, o, antes] for i in range(7)]


class Rendimiento(unittest.TestCase):
    def test_origen_y_pagina(self):
        for pr, o in {"google.es": "google", "com.google.android.gm": "google", "chatgpt.com": "chatgpt", "gemini.google.com": "gemini", "www.bing.com": "bing", "copilot.microsoft.com": "copilot",
                      "t.co": "x", "lnkd.in": "linkedin", "": "directo", None: "directo", "interno": "interno", "abc.es": "otra-web", "expotren.com": "otra-web"}.items():
            self.assertEqual(RE.origen(pr), o, pr)
            self.assertRegex(RE.origen(pr), r"^[a-z-]{1,20}$")
        self.assertEqual(RE.pagina("/Una-Pieza?x=1"), "/una-pieza/")
        self.assertIsNone(RE.pagina("/<script>"))
        self.assertIsNone(RE.pagina("//otra.com/x"[1:] + "//y"))

    def test_robots_no_cuentan(self):
        with mock.patch.object(RE.BD, "configurada", return_value=True), mock.patch.object(RE.BD, "peticion") as p:
            self.assertFalse(RE.visita({"p": "/a/"}, "Googlebot/2.1"))
            self.assertTrue(RE.visita({"p": "/a/", "pr": "bing.com"}, "Mozilla/5.0"))
            self.assertEqual(p.call_args[1]["cuerpo"], {"p_pagina": "/a/", "p_origen": "bing"})

    def test_bing(self):
        self.assertEqual(RE.fecha_bing("/Date(1399100400000-0700)/"), datetime.date(2014, 5, 3))
        f = RE.filas_bing("pagina", {"d": [{"Date": "/Date(1399100400000)/", "Query": "https://www.moticias.com/a/", "Clicks": 1, "Impressions": 10, "AvgImpressionPosition": 4},
                                           {"Date": "/Date(1399100400000)/", "Query": "https://www.moticias.com/a", "Clicks": 1, "Impressions": 30, "AvgImpressionPosition": 8}]})
        self.assertEqual((len(f), f[0]["clave"], f[0]["clics"], f[0]["apariciones"], f[0]["posicion"]), (1, "/a/", 2, 40, 7))

    def test_la_clave_no_sale_en_los_errores(self):
        with mock.patch.object(RE.urllib.request, "urlopen", side_effect=OSError("fallo en apikey=SECRETA")):
            with self.assertRaises(RuntimeError) as e:
                RE.leer_bing("SECRETA", "https://www.moticias.com/")
        self.assertNotIn("SECRETA", str(e.exception))

    def test_firma_de_google(self):
        with tempfile.TemporaryDirectory() as t:
            k, p, m, s = (os.path.join(t, x) for x in "kpms")
            subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-out", k], check=True, capture_output=True)
            subprocess.run(["openssl", "pkey", "-in", k, "-pubout", "-out", p], check=True, capture_output=True)
            open(m, "wb").write(b"hola")
            for pem in (open(k).read(), open(k).read().replace("\n", "\\n")):  # tal cual o como sale en el JSON de Google
                open(s, "wb").write(RE.firmar_rs256(b"hola", pem))
                self.assertEqual(subprocess.run(["openssl", "dgst", "-sha256", "-verify", p, "-signature", s, m], capture_output=True).returncode, 0)

    def foto(self, vis, bus=(), arts=None, primer=30):
        return RE.calcular({"primer_dia": dia(primer), "visitas": vis, "buscadores": list(bus)}, arts, AJ, HOY)

    def test_sube_cae_y_caida_normal(self):
        arts = {a["id"]: a for a in (pieza("sube"), pieza("noticia"), pieza("guia", kind="analisis"), pieza("igual"))}
        r = self.foto(visitas("/sube/", 9, 2) + visitas("/noticia/", 1, 9) + visitas("/guia/", 1, 5) + visitas("/igual/", 5, 5, "chatgpt.com" and "chatgpt"), arts=arts)
        self.assertEqual(r["dias_comparados"], 7)
        self.assertEqual([f["pieza"] for f in r["suben"]], ["sube"])
        self.assertEqual([(f["pieza"], f["normal"]) for f in r["caen"]], [("guia", False), ("noticia", True)])
        self.assertEqual((r["lecturas"], r["lecturas_antes"], r["ia_lecturas"]), (112, 147, 35))
        self.assertTrue(r["recomendaciones"][0]["enlace"].endswith("?pieza=guia&accion=ia"))
        self.assertFalse(any("noticia»" in x["titulo"] for x in r["recomendaciones"]))

    def test_sin_historia_no_se_inventa_una_caida(self):
        r = self.foto([[dia(0), "/a/", "google", 5]], arts={"a": pieza("a")}, primer=0)
        self.assertEqual((r["dias_comparados"], r["lecturas"], r["pct"], r["caen"], r["suben"]), (0, 5, None, [], []))
        self.assertEqual(self.foto([], arts={}, primer=5)["dias_comparados"], 2)
        vacio = RE.calcular({"primer_dia": None, "visitas": [], "buscadores": []}, {}, AJ, HOY)
        self.assertEqual(vacio["lecturas"], 0)
        RE.correo_semanal(vacio, [])

    def test_buscadores_por_semanas(self):
        bus = [["bing", "sitio", dia(i), "sitio", 1, 10, None] for i in range(2, 16)] + [
            ["bing", "pagina", "2026-12-19", "/a/", 0, 20, 5], ["bing", "pagina", "2026-12-12", "/a/", 3, 80, 4], ["bing", "consulta", "2026-12-19", "nap 2026", 0, 40, 15]]
        r = self.foto([], bus, {"a": pieza("a")})
        self.assertEqual((r["buscadores"]["bing"]["clics"], r["buscadores"]["bing"]["clics_antes"]), (7, 7))
        self.assertEqual(r["buscadores"]["bing"]["caen"][0]["pieza"], "a")
        self.assertTrue(any("nap 2026" in x["titulo"] for x in r["recomendaciones"]))

    def test_arreglos(self):
        largo = "Un titular larguísimo que no cabe entero en un resultado de Google porque pasa de sesenta"
        arts = {"p%d00" % i: pieza("p%d00" % i, title=largo) for i in range(8)}
        arts["opi"] = pieza("opi", kind="opinion", title=largo)
        r = self.foto(visitas("/p000/", 9, 1), arts=arts)
        cambios = [{"pieza": "p100", "tipo": "seo_title", "estado": "deshecho", "nota": None, "creado_at": "2026-01-01"},
                   {"pieza": "p200", "tipo": "seo_title", "estado": "aplicado", "nota": "x", "creado_at": dia(5)},
                   {"pieza": "p300", "tipo": "seo_title", "estado": "aplicado", "nota": "x", "creado_at": dia(60)}]
        plan = RE.elegir_arreglos(arts, r, cambios, AJ, HOY)
        claves = [(x["pieza"], x["tipo"]) for x in plan]
        self.assertEqual(len(claves), len(set(claves)))
        self.assertNotIn(("p100", "seo_title"), claves)
        self.assertNotIn(("p200", "seo_title"), claves)
        self.assertFalse(any(p == "opi" for p, _ in claves))
        self.assertLessEqual(sum(t != "relacionadas" for _, t in claves), AJ["textos_dia"])
        self.assertIn(("p000", "seo_title"), claves)  # la más leída, la primera
        refuerzos = [x for x in plan if x.get("valor") and x["valor"][0]["id"] == "p000"]
        self.assertTrue(refuerzos)
        for x in plan:
            if x.get("valor"):
                self.assertNotIn(x["pieza"], [y["id"] for y in x["valor"]])
                self.assertLessEqual(len(x["valor"]), 3)

    def test_no_cambia_un_titulo_pensado_que_casi_cabe(self):
        arts = {"a": pieza("a", title="Titular", seo_title="x" * 61), "b": pieza("b", title="Titular", seo_title="x" * 90)}
        claves = [(x["pieza"], x["tipo"]) for x in RE.elegir_arreglos(arts, self.foto([], arts=arts), [], AJ, HOY)]
        self.assertNotIn(("a", "seo_title"), claves)
        self.assertIn(("b", "seo_title"), claves)

    def test_correo(self):
        arts = {"guia": pieza("guia", kind="analisis", title='<b>"Guía"</b>')}
        r = self.foto(visitas("/guia/", 200, 500), arts=arts)
        asunto, h = RE.correo_semanal(r, [{"id": 7, "pieza": "guia", "tipo": "seo_title", "despues": "Nuevo", "titulo": "Guía"}])
        self.assertIn("1.400 lecturas (-60 %)", asunto)
        self.assertNotIn("<b>\"Guía", h)
        self.assertIn("?vista=seo&amp;cambio=7", h)
        for u in re.findall(r'href="([^"]+)"', h):
            self.assertTrue(u.startswith((RE.GESTOR, RE.SITIO)), u)

    def test_numeros(self):
        self.assertEqual([RE._num(x) for x in (1234567, 4.5, 3.0, None)], ["1.234.567", "4,5", "3", "—"])

    def test_el_repaso_entero(self):
        """Con una base, un GitHub y un Ghost de mentira: arregla, guarda en un solo commit, sube y deja el informe; a la segunda, nada."""
        arts = {"aaa": pieza("aaa", summary="x" * 200), "bbb": pieza("bbb")}
        t, commits, subidas = {"seo_informes": [], "seo_cambios": []}, [], []

        def leer(tabla, **q):
            return [dict(f, creado_at="2026-12-24T05:00:00+00:00") for f in t.get(tabla, [])] if tabla == "seo_informes" else []

        def insertar(tabla, filas):
            filas = filas if isinstance(filas, list) else [filas]
            t[tabla] += [dict({"estado": "en_curso"}, id=len(t[tabla]) + i + 1, **f) if "estado" not in f else dict(f, id=len(t[tabla]) + i + 1) for i, f in enumerate(filas)]
            return t[tabla][-len(filas):]
        B = GE.BD
        with mock.patch.object(B, "leer", leer), mock.patch.object(B, "insertar", insertar), \
                mock.patch.object(B, "actualizar", lambda tabla, f, c: t[tabla][0].update(c)), \
                mock.patch.object(B, "peticion", lambda *a, **k: {"primer_dia": None, "visitas": [], "buscadores": []}), \
                mock.patch.object(GE.SEO, "articulos", lambda: arts), mock.patch.object(GE, "leer", lambda r: (dict(arts[r[14:-5]]), "sha")), \
                mock.patch.object(GE, "_commit_lote", lambda f, *a, **k: (commits.append(f) or True, "c")), \
                mock.patch.object(GE, "_subir", lambda a, v, **k: (subidas.append((a["id"], k)) or True, "ok")), \
                mock.patch.object(GE.SEO, "proponer_ia", lambda a, tipo, clave: "Propuesta"), mock.patch.object(GE.SEO, "_clave", lambda cab=None: "x"), \
                mock.patch.dict(os.environ, {"BING_WEBMASTER_KEY": "", "GSC_CLIENT_EMAIL": ""}):
            r = GE.repaso_diario({})
            self.assertTrue(r["ok"], r)
            self.assertGreaterEqual(r["arreglos"], 2)
            self.assertEqual(len(commits), 1)
            self.assertTrue(all(k == {"conservar_destacado": True} for _, k in subidas))
            self.assertEqual(json.loads(commits[0][0]["texto"])["summary"], arts[commits[0][0]["ruta"][14:-5]]["summary"])
            self.assertEqual(t["seo_informes"][0]["estado"], "hecho")
            json.dumps(t["seo_informes"][0]["datos"])
            self.assertIn("nada", GE.repaso_diario({}))
            self.assertEqual(len(commits), 1)

    def test_semanal(self):
        t = {"semanal_para": ["alguien@example.com"], "semanal_pedido": False}
        envios, hechos = [], []
        with mock.patch.object(GE, "_ajuste", t.get), mock.patch.object(GE.BD, "leer", lambda tabla, **q: hechos if tabla == "seo_informes" else []), \
                mock.patch.object(GE.BD, "peticion", lambda *a, **k: {"primer_dia": None, "visitas": [], "buscadores": []}), \
                mock.patch.object(GE.BD, "actualizar", lambda tabla, f, c: t.update(semanal_pedido=c["valor"])), \
                mock.patch.object(GE.BD, "upsert", lambda tabla, f, c: hechos.append(f)), \
                mock.patch.object(GE.M, "enviar_correo", lambda a, h, para, de: envios.append(para) or (True, "ok")):
            mie, jue = datetime.datetime(2026, 12, 23, 15, 35, tzinfo=datetime.timezone.utc), datetime.datetime(2026, 12, 24, 15, 35, tzinfo=datetime.timezone.utc)
            GE.informe_semanal(jue)
            GE.informe_semanal(mie.replace(hour=9))
            self.assertEqual(envios, [])
            GE.informe_semanal(mie)
            GE.informe_semanal(mie)
            self.assertEqual(envios, [["alguien@example.com"]])
            t["semanal_pedido"] = True
            GE.informe_semanal(jue)
            GE.informe_semanal(jue)
            self.assertEqual(len(envios), 2)

    def test_bateria_repartida(self):
        cfg = {"seo": {"preguntas": ["a", "b", "c"], "modelos": [{"id": "x"}, {"id": "y"}]}}
        filas = [{"modelo": "x", "pregunta_n": 1, "error": None}] + [{"modelo": "y", "pregunta_n": 1, "error": "no"}] * 3
        nuevas = []
        with mock.patch.object(GE, "vertical", lambda: cfg), mock.patch.object(GE.BD, "configurada", lambda: True), mock.patch.object(GE.BD, "leer", lambda *a, **k: filas), \
                mock.patch.object(GE.BD, "insertar", lambda t, f: nuevas.extend(f)), \
                mock.patch.object(GE.SEO, "bateria", lambda c, r, m, q, guardar: guardar({"ronda": r, "modelo": m[0]["id"], "pregunta_n": 1, "pregunta": q[0], **({"error": "e"} if q == ["c"] else {})})):
            GE.bateria_diaria("k", 3)
        self.assertEqual([(f["modelo"], f["pregunta_n"]) for f in nuevas], [("x", 2), ("y", 2), ("x", 3)])
        self.assertEqual(len({tuple(sorted(f)) for f in nuevas}), 1)


if __name__ == "__main__":
    unittest.main()

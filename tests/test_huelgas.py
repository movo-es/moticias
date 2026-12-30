"""Pruebas sin red de la página fija de huelgas (cambio OpenSpec `pagina-de-huelgas`, 25-12-2026).

  python3 -I tests/test_huelgas.py
"""
import copy, datetime, json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import ghost_huelgas as HU  # noqa: E402

D = datetime.date
HOY = D(2026, 12, 25)
F = [{"nombre": "Fuente", "url": "https://ejemplo.es/a", "tipo": "oficial"}]


def h(**k):
    x = {"id": "x", "nombre": "Autobús", "lugar": "Soria", "medio": "tierra", "estado": "convocada", "inicio": "2026-12-28", "fin": "2027-01-10",
         "cuando": "Del 28 al 10", "para": "La plantilla", "convocan": "El comité", "fuentes": F, "comprobada_el": "2026-12-25"}
    x.update(k)
    return x


def datos(*hs, rev="2026-12-25"):
    return {"revisada_el": rev, "huelgas": list(hs)}


class Datos(unittest.TestCase):
    def test_los_datos_publicados_valen(self):
        self.assertEqual(HU.validar(HU.leer()), [])

    def test_lo_que_no_cuadra_no_se_publica(self):
        for mal in (h(fuentes=[]), h(comprobada_el=None), h(comprobada_el="2026-12-26"), h(fin="2026-12-01"), h(dias=["2027-02-01"]), h(estado="otra"), h(medio="espacio"),
                    h(inicio="28-12-2026"), h(estado="anunciada"), h(inicio=None, fin=None), h(minimos={"texto": "50 %", "fuente": "X"}), h(pieza="no-existe"),
                    h(fuentes=[{"nombre": "X", "url": "javascript:alert(1)", "tipo": "prensa"}]), h(convocan="")):
            self.assertTrue(HU.validar(datos(mal), HOY), mal)
        self.assertEqual(HU.validar(datos(h()), HOY), [])
        self.assertTrue(HU.validar(datos(h(), h()), HOY), "id repetido")
        self.assertTrue(HU.validar(datos(h(), rev="2026-12-27"), HOY))


class Afecta(unittest.TestCase):
    def test_todas_dicen_a_quien_tocan(self):
        self.assertEqual(HU.sin_afecta(HU.leer()), [])

    def test_mal_puesto_no_vale_y_sin_poner_no_para_la_pagina(self):
        sitio = {"nombre": "Soria", "lat": 41.76, "lon": -2.46, "radio_km": 12}
        bien = {"servicios": ["autobus_urbano"], "gravedad": 2, "lugares": [sitio]}
        self.assertEqual(HU.validar(datos(h(afecta=bien)), HOY), [])
        self.assertEqual(HU.validar(datos(h()), HOY), [])
        self.assertEqual(HU.sin_afecta(datos(h())), ["x"])
        for mal in ({}, dict(bien, servicios=["cohete"]), dict(bien, gravedad=4), dict(bien, todo="espana"), dict(bien, lugares=[]), dict(bien, lugares=[dict(sitio, lat="41")])):
            self.assertTrue(HU.validar(datos(h(afecta=mal)), HOY), mal)


class Estados(unittest.TestCase):
    def test_la_resolucion_sola_no_prueba_que_siga(self):
        r = [{"nombre": "Resolución", "tipo": "oficial", "url": "https://cdn.transportes.gob.es/x.pdf"}]
        self.assertIn("no prueba", " ".join(HU.validar(datos(h(fuentes=r)), HOY)))
        self.assertEqual(HU.validar(datos(h(fuentes=r + F)), HOY), [])
        self.assertEqual(HU.validar(datos(h(fuentes=r, estado="desconvocada")), HOY), [])

    def test_dice_si_una_lista_no_se_abria(self):
        d = datos(h())
        self.assertNotIn("no se abrían", HU.construir(d, HOY)["html"])
        d["notas"] = {"fuentes": "Las listas no se abrían."}
        self.assertIn("Las listas no se abrían.", HU.construir(d, HOY)["html"])

    def test_avanza_solo_con_la_fecha(self):
        self.assertEqual([HU.estado(h(), x) for x in (HOY, D(2026, 12, 28), D(2027, 1, 10), D(2027, 1, 11))], ["convocada", "en_marcha", "en_marcha", "terminada"])

    def test_sin_ratificar_o_en_suspenso_no_se_da_por_hecha(self):
        for e in ("pendiente", "suspenso"):
            self.assertEqual(HU.estado(h(estado=e), D(2026, 12, 30)), e)
        self.assertEqual(HU.estado(h(estado="desconvocada"), HOY), "desconvocada")

    def test_dias_con_paro(self):
        x = h(dias=["2026-12-28", "2027-01-02"])
        self.assertEqual([HU.para_el(x, D(2026, 12, n)) for n in (27, 28, 29)], [False, True, False])
        self.assertEqual([HU.para_el(h(dias_semana=[0]), D(2026, 12, n)) for n in (28, 29)], [True, False])
        self.assertTrue(HU.para_el(h(fin=None), D(2028, 1, 1)))
        self.assertFalse(HU.para_el(h(estado="desconvocada"), D(2026, 12, 28)))


class Pagina(unittest.TestCase):
    def test_respuesta_directa_corta_y_con_fecha(self):
        d = HU.leer()
        hoy = D.fromisoformat(d["revisada_el"])
        p = HU.construir(d, hoy)
        r = json.loads(re.search(r'ld\+json">(.*?)</script>', p["codeinjection_head"], re.S).group(1))["description"]
        self.assertIn(HU.fecha_larga(hoy.isoformat()), r)
        self.assertTrue(30 <= len(r.split()) <= 65, len(r.split()))
        self.assertLessEqual(len(p["custom_excerpt"]), 300)
        self.assertLessEqual(len(p["meta_title"]), 60)
        self.assertLessEqual(len(p["meta_description"]), 160)

    def test_cada_huelga_viva_lleva_su_fuente(self):
        d = HU.leer()
        html = HU.construir(d, D.fromisoformat(d["revisada_el"]))["html"]
        for x in d["huelgas"]:
            self.assertIn(x["fuentes"][0]["url"].replace("&", "&amp;"), html)
        self.assertIsNone(re.search(r"\bNone\b|<dd>\s*</dd>", html))

    def test_escapa_lo_que_viene_de_los_datos(self):
        self.assertNotIn("<img src=x", HU.construir(datos(h(nombre="<img src=x>")), HOY)["html"])

    def test_una_terminada_baja_y_no_se_borra(self):
        html = HU.construir(datos(h(), h(id="y", nombre="Metro", inicio="2026-12-01", fin="2026-12-02")), HOY)["html"]
        self.assertIn("Terminadas y desconvocadas (1)", html)
        self.assertNotIn('<article id="y"', html)

    def test_sin_ninguna_viva_lo_dice(self):
        self.assertIn("no consta ninguna", HU.construir(datos(h(estado="desconvocada")), HOY)["html"])

    def test_la_huella_cambia_cada_dia(self):
        self.assertNotEqual(HU.construir(datos(h()), HOY)["_huella"], HU.construir(datos(h()), D(2026, 12, 26))["_huella"])
        self.assertEqual(HU.construir(datos(h()), HOY)["_huella"], HU.construir(copy.deepcopy(datos(h())), HOY)["_huella"])

    def test_minimos_caducados_se_dicen(self):
        m = {"texto": "50 %.", "url": "https://ejemplo.es/r.pdf", "fuente": "Ministerio", "oficial": True, "hasta": "2026-12-20"}
        self.assertIn("Ese plazo ya ha pasado", HU.construir(datos(h(minimos=m)), HOY)["html"])


class Revision(unittest.TestCase):
    def test_avisa_si_nadie_la_revisa(self):
        t = datetime.datetime
        self.assertIsNone(HU.sin_revisar(datos(h()), t(2026, 12, 25, 20)))
        self.assertIsNone(HU.sin_revisar(datos(h()), t(2026, 12, 26, 9)))
        self.assertTrue(HU.sin_revisar(datos(h()), t(2026, 12, 26, 14)))
        self.assertTrue(HU.sin_revisar(datos(h()), t(2026, 12, 27, 8)))

    def test_el_lector_ve_que_esta_vieja(self):
        self.assertNotIn('class="h-ojo"', HU.construir(datos(h()), D(2026, 12, 26))["html"])
        self.assertIn('class="h-ojo"', HU.construir(datos(h()), D(2026, 12, 27))["html"])

    def test_el_cron_la_publica_y_la_vigila(self):
        s = open(os.path.join(ROOT, "api", "gestor.py"), encoding="utf-8").read()
        self.assertIn('("huelgas", huelgas_al_dia)', s)
        self.assertIn('"huelgas": "la página de huelgas"', s)


if __name__ == "__main__":
    unittest.main()

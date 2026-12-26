"""Pruebas sin red de la página de licitaciones abiertas (cambio OpenSpec `licitaciones-abiertas`, 26-12-2026).

  python3 -I tests/test_licitaciones.py
"""
import copy, datetime, json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import export_search_index as X  # noqa: E402
import ghost_licitaciones as LI  # noqa: E402

HOY = datetime.date(2026, 12, 26)
BOE = "https://www.boe.es/diario_boe/txt.php?id=BOE-B-2026-1"
C = LI.config()


def plazo(**k):
    return dict({"id": "p", "kind": "plazo", "date": "2027-01-10", "title": "Fin de ofertas de la vía del corredor", "authority": "Adif", "mode": "tierra", "url": BOE, "amount_eur": 100}, **k)


def concurso(**k):
    return dict({"titulo": "Transporte escolar de Soria", "organo": "Diputación de Soria", "comunidad": "Castilla y León", "cierre": "2027-01-12", "importe": 5000.0,
                 "url": "https://contrataciondelestado.es/wps/poc?x=1&y=2", "segmento": "escolar"}, **k)


def reunir(cs=(), ag=(), noticias=None):
    return LI.reunir(list(cs), HOY, C, list(ag), noticias or {})


class Lista(unittest.TestCase):
    def test_solo_lo_que_sigue_abierto(self):
        items, _ = reunir([concurso(cierre="2026-12-25"), concurso(cierre="2026-12-26")], [plazo(date="2026-12-25")])
        self.assertEqual([y["cierre"] for y in items], ["2026-12-26"])

    def test_el_orden_del_diario(self):
        ag = [plazo(id="a", title="Fin de ofertas del aeropuerto de Vigo", mode="aire", url=BOE + "1"), plazo(id="m", title="Fin de ofertas del dragado del puerto", mode="mar", url=BOE + "2"),
              plazo(id="t", url=BOE + "3")]
        items, _ = reunir([concurso()], ag)
        self.assertEqual([y["medio"] for y in items], ["tierra", "tierra", "mar", "aire"])
        self.assertEqual([y["modos"] for y in items][1], ["autobus"])  # el tren va antes

    def test_a_igualdad_cierra_antes_y_luego_mas_importe(self):
        cs = [concurso(titulo="Uno", importe=1.0), concurso(titulo="Dos", importe=9.0), concurso(titulo="Tres", cierre="2027-01-02")]
        self.assertEqual([y["titulo"] for y in reunir(cs)[0]], ["Tres", "Dos", "Uno"])

    def test_solo_se_enlaza_a_webs_oficiales(self):
        items, fuera = reunir([concurso(url="https://contrataciondelestado.es.malo.com/x"), concurso(url="javascript:alert(1)")], [plazo(url="https://www.periodico.com/x")])
        self.assertEqual((items, len(fuera)), ([], 3))

    def test_el_mismo_concurso_en_ted_y_en_la_plataforma_sale_una_vez(self):
        ted = concurso(url="https://ted.europa.eu/es/notice/-/detail/1-2026", importe=None)
        self.assertEqual([y["importe"] for y in reunir([ted, concurso()])[0]], [5000.0])
        self.assertEqual(len(reunir([ted, concurso(segmento="discrecional")])[0]), 2)
        self.assertEqual(len(reunir([concurso(titulo="Lote 1"), concurso(titulo="Lote 2")])[0]), 2)

    def test_un_importe_que_falta_se_dice(self):
        self.assertEqual(LI.euros(None), "No consta")
        self.assertEqual(LI.euros(1490), "1.490 €")
        self.assertEqual(LI.euros(660300000), "660,3 M€")


class Pagina(unittest.TestCase):
    def pagina(self, ad=None, cs=None):
        return LI.construir(reunir(cs or [concurso()], [plazo()])[0], HOY, None, C, ad)["html"]

    def test_lo_que_llega_de_fuera_se_escapa(self):
        h = self.pagina(cs=[concurso(titulo="<img src=x onerror=alert(1)>", organo="</script><b>")])
        self.assertNotIn("<img src=x", h)
        self.assertNotIn("</script><b>", h)

    def test_no_sale_lo_que_es_del_suscriptor(self):
        h = self.pagina(cs=[concurso(para_quien="SOLO-SUSCRIPTOR", parecidos=["SOLO-SUSCRIPTOR"])])
        self.assertNotIn("SOLO-SUSCRIPTOR", h)

    def test_la_respuesta_mide_lo_que_debe(self):
        items = reunir([concurso()], [plazo()])[0]
        n = len(LI.respuesta(items, LI._secciones(items), HOY).split())
        self.assertTrue(40 <= n <= 70, n)
        self.assertIn("ninguna licitación", LI.construir([], HOY, None, C)["html"])

    def test_el_anuncio_solo_en_servicios_de_viajeros_y_con_su_etiqueta(self):
        ad = json.load(open(os.path.join(ROOT, "data", "ads", C["anuncio"] + ".json"), encoding="utf-8"))
        self.assertNotIn("movo.es/ofertas", self.pagina())
        h = self.pagina(ad)
        self.assertEqual(h.count("https://movo.es/ofertas/licitacion"), 1)  # la obra de Adif no lo lleva
        fila = re.search(r"<details><summary>¿Te interesa.*?</details>", h).group(0)
        self.assertIn("Contenido patrocinado", fila)
        self.assertIn('rel="sponsored noopener"', fila)
        self.assertIn("u=https%3A%2F%2Fcontrataciondelestado.es%2Fwps%2Fpoc%3Fx%3D1%26y%3D2", fila)


class ImporteNoFiable(unittest.TestCase):
    def test_de_un_portal_que_ensena_solo_el_iva_no_se_da_la_cifra(self):
        x = {"titulo": "Transporte de deportistas", "organo": "Consejería de Cultura", "segmento": "discrecional", "comunidad": "Andalucía",
             "cierre": "2027-01-15", "url": "https://www.juntadeandalucia.es/perfiles/detalle?id=1", "importe": 3207.84}
        items, _ = LI.reunir([x], HOY, C, agenda=[], noticias={})
        h = LI.construir(items, HOY, None, C)["html"]
        self.assertIsNone(items[0]["importe"])
        self.assertIn("Ver anuncio", h)
        self.assertNotIn("3.20", h)


class Interruptores(unittest.TestCase):
    def test_apagada_no_hace_nada_y_no_sale_en_el_menu(self):
        c = dict(C, activa=False)
        self.assertEqual(LI.al_dia("https://x", "k", c=c), {"ok": True, "apagada": True})

    def test_sin_la_lectura_del_dia_no_se_rehace(self):
        original = LI.IQ.paquete
        def falla(bd):
            raise LI.IQ.Error(503, "sin lectura")
        LI.IQ.paquete = falla
        try:
            self.assertFalse(LI.al_dia("https://x", "k", c=dict(C, activa=True), hoy=HOY)["ok"])
        finally:
            LI.IQ.paquete = original

    def test_el_anuncio_vale_y_cabe_en_el_gestor(self):
        a = json.load(open(os.path.join(ROOT, "data", "ads", C["anuncio"] + ".json"), encoding="utf-8"))
        v = json.load(open(os.path.join(ROOT, "verticals", "movilidad.json"), encoding="utf-8"))
        self.assertTrue(set(a["slots"]) <= set(v["publicidad"]["huecos"]))
        self.assertTrue(len(a["headline"]) <= 140 and len(a["text"]) <= 400 and len(a["cta"]) <= 60)
        self.assertEqual((a["type"], a["tipo_contenido"], a["label"]), ("grupo", "patrocinado", "Contenido patrocinado"))


if __name__ == "__main__":
    unittest.main()

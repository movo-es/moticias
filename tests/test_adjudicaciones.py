"""Pruebas sin red de las adjudicaciones valoradas (cambio OpenSpec `adjudicaciones-valoradas`, 28-12-2026).

  python3 -I tests/test_adjudicaciones.py
"""
import copy, datetime, glob, json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import adjudicaciones as AD  # noqa: E402
import ghost_adjudicaciones as GA  # noqa: E402

HOY = datetime.date(2026, 12, 28)
C = dict(AD.config(), activa=False, valoracion=False)  # las pruebas parten de apagado; en producción, encendido el 28-12-2026
ENCENDIDA = dict(C, activa=True, valoracion=False)
ENTERA = dict(C, activa=True, valoracion=True)


def caso(**k):
    return dict({"id": "2026-12-01-urbano-de-soria", "clase": "adjudicacion", "fecha": "2026-12-01", "titulo": "Adjudicado el autobús urbano de Soria", "organo": "Ayuntamiento de Soria",
                 "territorio": "Castilla y León", "medio": "tierra", "modo": "autobus", "objeto": "Servicio de transporte urbano de viajeros", "resultado": "Adjudicado por diez años, con dos ofertas",
                 "adjudicatario": "Autocares Numancia", "importe": 1250000, "ofertas": 2, "resumen": ["El Ayuntamiento adjudica el servicio urbano por diez años a la oferta mejor puntuada."],
                 "fuente": {"url": "https://www.boe.es/diario_boe/txt.php?id=BOE-B-2026-1", "nombre": "Boletín Oficial del Estado", "leida": "2026-12-27"},
                 "comprobado": {"por": "fable", "dia": "2026-12-27", "resultado": "conforme"}}, **k)


def valoracion(**k):
    return dict({"ensena": ["Con solo dos ofertas, la parte técnica decidió el concurso y no el precio."],
                 "errores": [{"tipo": "tecnico", "que": "La oferta que perdió no detalló el plan de renovación de la flota que pedía el pliego."}],
                 "mejor": ["Presentar el calendario de renovación vehículo a vehículo, que era lo que más puntuaba."],
                 "lecciones": {"preparar": "Cuando el pliego da puntos por un plan, se entrega el plan con fechas, no una declaración de intenciones."}}, **k)


class Base:
    def __init__(self, filas=()):
        self.t = {AD.TABLA: list(filas)}

    def leer(self, tabla, **p):
        return [dict(f) for f in self.t[tabla]]

    def upsert(self, tabla, filas, conflicto="id"):
        for f in filas:
            self.t[tabla] = [x for x in self.t[tabla] if x[conflicto] != f[conflicto]] + [dict(f)]


class Reglas(unittest.TestCase):
    def test_apagado_no_ensena_nada(self):
        self.assertFalse(AD.activa(C))
        self.assertFalse(AD.con_valoracion(dict(C, valoracion=True)), "sin la página, la valoración no se enciende sola")
        self.assertFalse(AD.activa(dict(C, activa="si")), "solo true enciende")
        self.assertIsNone(AD.para_suscriptor(C, Base(), [caso()], HOY))

    def test_un_caso_bueno_pasa(self):
        self.assertEqual(AD.validar(caso(), C, HOY), [])

    def test_sin_fuente_oficial_no_sale(self):
        for url in ("http://www.boe.es/x", "https://un-periodico.example/noticia", "https://boe.es.falso.example/x", "", None):
            k = caso(fuente={"url": url, "nombre": "x", "leida": "2026-12-27"})
            self.assertTrue(any("fuente.url" in f for f in AD.validar(k, C, HOY)), url)
        self.assertTrue(AD.validar(caso(fuente={"url": "https://www.boe.es/x", "nombre": "BOE"}), C, HOY), "sin el día de lectura")

    def test_sin_segunda_comprobacion_no_sale(self):
        for co in (None, {}, {"por": "fable", "dia": "2026-12-27", "resultado": "no coincide"}, {"resultado": "conforme"}):
            self.assertTrue(any("comprobado" in f for f in AD.validar(caso(comprobado=co), C, HOY)), co)
        self.assertEqual(AD.publicables([caso(comprobado=None)], C, HOY), [])

    def test_nada_inventado(self):
        self.assertTrue(AD.validar(caso(fecha="2027-01-05"), C, HOY), "fecha futura")
        self.assertTrue(AD.validar(caso(importe=0), C, HOY))
        self.assertTrue(AD.validar(caso(importe="1.250.000"), C, HOY))
        self.assertTrue(AD.validar(caso(adjudicatario=""), C, HOY), "una adjudicación dice a quién")
        self.assertEqual(AD.validar(caso(clase="recurso", adjudicatario=None, importe=None, ofertas=None), C, HOY), [], "un recurso puede no tener nada de eso")

    def test_la_valoracion_no_entra_en_el_repositorio(self):
        self.assertTrue(any("público" in f for f in AD.validar(caso(valoracion=valoracion()), C, HOY)))
        for ruta in glob.glob(os.path.join(AD.CARPETA, "*.json")):
            with open(ruta, encoding="utf-8") as f:
                d = json.load(f)
            self.assertFalse({"valoracion", "errores", "lecciones", "ensena", "mejor"} & set(d), ruta)

    def test_retirado_no_sale_pero_no_se_borra(self):
        self.assertEqual(AD.validar(caso(estado="retirado"), C, HOY), [])
        self.assertEqual(AD.publicables([caso(estado="retirado")], C, HOY), [])

    def test_los_casos_del_repositorio_son_validos(self):
        casos, rotos = AD.leer()
        self.assertEqual(rotos, [])
        for k in casos:
            self.assertEqual(AD.validar(k, C, HOY), [], k.get("id"))
        self.assertEqual(len({k["id"] for k in casos}), len(casos))


class Valoracion(unittest.TestCase):
    def test_buena(self):
        self.assertEqual(AD.validar_valoracion(valoracion(), caso(), C), [])

    def test_no_nombra_al_adjudicatario_ni_a_nadie(self):
        k = caso(no_nombrar=["Transportes del Duero"])
        for frase in ("Autocares Numancia presentó el mejor plan de flota del concurso.", "La oferta de AUTOCARES NUMANCIA fue la más barata de las dos.",
                      "Transportes del Duero no justificó su baja a tiempo.", "La empresa Buses del Norte, S.L. se quedó fuera por un papel.", "Ganó una S.A.U. con experiencia en la zona y flota nueva."):
            f = AD.validar_valoracion(valoracion(ensena=[frase]), k, C)
            self.assertTrue(any("nombra" in x for x in f), frase)

    def test_sin_cifras_de_dinero(self):
        self.assertTrue(any("importe" in x for x in AD.validar_valoracion(valoracion(mejor=["Haber bajado el precio hasta los 900.000 € habría bastado."]), caso(), C)))

    def test_forma(self):
        self.assertTrue(AD.validar_valoracion(valoracion(ensena=[]), caso(), C))
        self.assertTrue(AD.validar_valoracion(valoracion(errores=[{"tipo": "moral", "que": "Algo que no es un tipo de error de los tres que hay."}]), caso(), C))
        self.assertTrue(AD.validar_valoracion(valoracion(lecciones={}), caso(), C))
        self.assertTrue(AD.validar_valoracion(valoracion(lecciones={"presumir": "Una lección que no es de ninguno de los cuatro usos."}), caso(), C))

    def test_guardar(self):
        bd = Base()
        self.assertTrue(AD.guardar_valoracion(caso(comprobado=None), valoracion(), bd, C, HOY), "un caso que no puede salir no se valora")
        self.assertTrue(AD.guardar_valoracion(caso(), valoracion(ensena=["Autocares Numancia lo hizo muy bien en la parte técnica."]), bd, C, HOY))
        self.assertEqual(bd.t[AD.TABLA], [])
        self.assertEqual(AD.guardar_valoracion(caso(), valoracion(), bd, C, HOY), [])
        self.assertEqual(AD.guardar_valoracion(caso(), valoracion(mejor=[]), bd, C, HOY), [])
        self.assertEqual(len(bd.t[AD.TABLA]), 1, "guardar dos veces no duplica")
        self.assertNotIn("mejor", bd.t[AD.TABLA][0]["cuerpo"])


class Suscriptor(unittest.TestCase):
    def setUp(self):
        self.bd = Base([{"caso": "2026-12-01-urbano-de-soria", "cuerpo": valoracion()}])

    def test_pagina_encendida_valoracion_apagada(self):
        r = AD.para_suscriptor(ENCENDIDA, self.bd, [caso()], HOY)
        self.assertEqual(len(r["casos"]), 1)
        self.assertIs(r["valoracion"], False)
        self.assertNotIn("valoracion", r["casos"][0])
        self.assertNotIn("Cuando el pliego", json.dumps(r, ensure_ascii=False))

    def test_todo_encendido(self):
        r = AD.para_suscriptor(ENTERA, self.bd, [caso(), caso(id="2026-11-01-otro-caso", fecha="2026-11-01")], HOY)
        self.assertEqual(r["casos"][0]["valoracion"]["lecciones"]["preparar"][:6], "Cuando")
        self.assertNotIn("valoracion", r["casos"][1], "un caso sin valoración sale sin ella")
        self.assertIn("incluido durante la prueba", r["aviso_pago"])
        self.assertIn("No somos asesoría legal ni fiscal", r["aviso_legal"])

    def test_la_ficha_no_lleva_nada_interno(self):
        f = AD.ficha(caso(no_nombrar=["Transportes del Duero"], notas="interno"))
        self.assertNotIn("comprobado", f)
        self.assertNotIn("no_nombrar", f)
        self.assertNotIn("notas", f)

    def test_la_api_pide_sesion_antes_de_leer(self):
        with open(os.path.join(ROOT, "api", "iq.py"), encoding="utf-8") as f:
            codigo = f.read()
        tramo = codigo[codigo.index('if a == "paquete":'):codigo.index('raise IQ.Error(404', codigo.index('if a == "paquete":'))]
        self.assertLess(tramo.index("self._sesion()"), tramo.index("AD.para_suscriptor"), "primero la sesión, después la valoración")
        self.assertEqual(codigo.count("AD.para_suscriptor"), 1, "la valoración solo sale por la puerta con sesión")
        self.assertNotIn("adjudicaciones", codigo[codigo.index('if a == "muestra":'):codigo.index('if a == "yo":')], "la muestra sin cuenta no las lleva")


class Pagina(unittest.TestCase):
    def pagina(self, c=ENCENDIDA, casos=None):
        return GA.construir([AD.ficha(k) for k in AD.publicables(casos if casos is not None else [caso()], c, HOY)], HOY, c)

    def test_apagada_no_publica(self):
        self.assertEqual(GA.al_dia("https://x", "a:b", HOY, C, [caso()]), {"ok": True, "apagada": True})
        self.assertEqual(GA.al_dia("https://x", "a:b", HOY, ENCENDIDA, []), {"ok": True, "vacia": True})

    def test_la_noticia_lleva_ganador_importe_y_fuente(self):
        h = self.pagina()["html"]
        for t in ("Autocares Numancia", "1.250.000 €", "Ayuntamiento de Soria", "https://www.boe.es/diario_boe/txt.php?id=BOE-B-2026-1", "Leída el 27 de diciembre de 2026", "1 de diciembre de 2026"):
            self.assertIn(t, h)
        self.assertIn('data-huella="%s"' % self.pagina()["_huella"], h)

    def test_la_valoracion_nunca_va_en_la_pagina(self):
        k = caso(valoracion=None)
        k.pop("valoracion")
        for c in (ENCENDIDA, ENTERA):
            h = self.pagina(c, [k])["html"]
            self.assertNotIn("Cuando el pliego", h)
            self.assertNotIn("plan de renovación", h)
        self.assertNotIn("app.moticias.com/suscriptores/#adjudicaciones", self.pagina(ENCENDIDA)["html"], "sin valoración encendida no se anuncia")
        self.assertIn("app.moticias.com/suscriptores/#adjudicaciones", self.pagina(ENTERA)["html"])

    def test_respuesta_directa_y_cifras_sin_calcular_importes(self):
        r = GA.respuesta([AD.ficha(caso()), AD.ficha(caso(id="2026-11-02-recurso", clase="recurso", fecha="2026-11-02"))], HOY)
        self.assertTrue(40 <= len(r.split()) <= 70, len(r.split()))
        self.assertIn("1 adjudicación y 1 recurso o sentencia", r)
        self.assertNotIn("€", r)
        self.assertEqual(GA.euros(2100000), "2.100.000 €")
        self.assertEqual(GA.euros(1197.9), "1.197,90 €")

    def test_escapa(self):
        h = self.pagina(casos=[caso(titulo="Adjudicado <script>alert(1)</script> el urbano")])["html"]
        self.assertNotIn("<script>alert", h)

    def test_el_cron_la_tiene_y_la_funcion_lleva_los_casos(self):
        with open(os.path.join(ROOT, "api", "gestor.py"), encoding="utf-8") as f:
            g = f.read()
        self.assertIn('("adjudicaciones", adjudicaciones_al_dia)', g)
        with open(os.path.join(ROOT, "vercel.json"), encoding="utf-8") as f:
            self.assertIn("data/adjudicaciones", json.load(f)["functions"]["api/iq.py"]["includeFiles"])


class Biblioteca(unittest.TestCase):
    def test_exporta_sin_adjudicatario(self):
        van, fuera = AD.exportar({"2026-12-01-urbano-de-soria": valoracion()}, [caso(), caso(id="2026-11-01-sin-valorar", fecha="2026-11-01")], C, HOY)
        self.assertEqual([x[0] for x in fuera], ["2026-11-01-sin-valorar"])
        self.assertEqual(len(van), 1)
        b = van[0]
        self.assertNotIn("Numancia", json.dumps(b, ensure_ascii=False))
        self.assertEqual(b["fuente"], {"url": "https://www.boe.es/diario_boe/txt.php?id=BOE-B-2026-1", "tipo": "oficial", "leida": "2026-12-27"})
        self.assertEqual(b["valor"], 1250000)
        self.assertEqual(b["errores"][0]["tipo"], "tecnico")
        self.assertEqual(set(b), {"id", "fecha", "tribunal", "contratante", "territorio", "modo", "contrato", "fase", "resultado", "valor", "mercado", "paso", "errores", "lecciones", "fuente", "nota"})

    def test_una_valoracion_que_nombra_no_se_exporta(self):
        van, fuera = AD.exportar({"2026-12-01-urbano-de-soria": valoracion(ensena=["Autocares Numancia ganó por la parte técnica del concurso."])}, [caso()], C, HOY)
        self.assertEqual(van, [])
        self.assertIn("nombra", fuera[0][1])


if __name__ == "__main__":
    unittest.main()

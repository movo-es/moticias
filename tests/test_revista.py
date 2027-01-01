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
            pt = n["portada"] = R.elige_portada(n["portada"])
            self.assertTrue(os.path.exists(os.path.join(ROOT, "revista", "portadas", pt["foto"]["src"] if pt["estilo"] == "sangre" else pt["ilustracion"])))
            self.assertEqual([p["tipo"] for p in n["paginas"]][:2], ["sumario", "voz"], f)

    def test_portada_a_sangre_y_vuelta_al_estilo_antiguo(self):
        self.assertIn(R.GE_vertical()["revista"]["portada"], R.ESTILOS)
        n = json.load(open(os.path.join(ROOT, "revista", "numeros", "2026-s53.json"), encoding="utf-8"))["portada"]
        self.assertEqual(R.elige_portada(n)["estilo"], "ilustrada")  # lo entregado sale como salió
        antigua = R.portada(R.elige_portada(n), "x", "y", n["ilustracion"])
        self.assertIn("<svg", antigua)
        self.assertNotIn("gran-foto", antigua)
        nueva = R.elige_portada(dict(n, estilo="sangre"))
        self.assertEqual(nueva["credito"], n["foto"]["credito"])
        h = R.portada(nueva, "x", "y", None)
        self.assertIn('class="pag portada gran-foto"', h)
        self.assertIn("portadas/2026-s53.jpg", h)
        for mala in ({}, dict(n["foto"], credito="")):  # sin foto o sin crédito no hay portada
            with self.assertRaises(SystemExit):
                R.elige_portada(dict(n, estilo="sangre", foto=mala))
        minimo, R.FOTO_MIN = R.FOTO_MIN, (9000, 9000)
        try:
            with self.assertRaises(SystemExit):
                R.elige_portada(dict(n, estilo="sangre"))
        finally:
            R.FOTO_MIN = minimo

    def test_recorte_vertical_y_portadas_sin_datos_ocultos(self):
        import portada_foto as P
        self.assertEqual(P.caja(4032, 3024, 0), (0, 0, 2138, 3024))
        self.assertEqual(P.caja(4032, 3024, 1), (1894, 0, 4032, 3024))
        i, j, k, l = P.caja(3024, 4032)
        self.assertAlmostEqual((l - j) / (k - i), 297 / 210, 2)
        for f in glob.glob(os.path.join(ROOT, "revista", "portadas", "*.jpg")):
            b = open(f, "rb").read()
            self.assertNotIn(b"Exif\x00", b[:70000], f)  # la ubicación de la foto no se publica
            self.assertGreaterEqual(R.medidas_jpeg(f), R.FOTO_MIN, f)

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

    def test_la_portada_del_diario_sigue_el_modelo(self):
        """Noticia del día con texto a dos columnas, cuatro llamadas con su página, el análisis en caja oscura y tres cifras (Rainer, 1-1-2027)."""
        visto = {}
        pdf, foto = R.a_pdf, R.foto
        R.a_pdf = lambda nombre, titulo, cuerpo: visto.update(h=cuerpo) or 0
        R.foto = lambda a: None  # sin red
        try:
            self.assertEqual(R.diario(datetime.date(2026, 12, 30), datetime.time(7, 45)), 0)
        finally:
            R.a_pdf, R.foto = pdf, foto
        p1 = visto["h"].split('<section class="pag diario">')[1]
        self.assertIn('<div class="pmod">', p1)
        self.assertIn('<div class="ptx"><p>', p1)
        self.assertEqual(p1.count('<a class="ll" '), 4)
        self.assertEqual(p1.count('<a class="ll osc" '), 1)
        self.assertEqual(p1.count("data-pg="), 5)
        self.assertEqual(p1.split('<div class="tira tres">')[1].split("</nav>")[0].count('class="cifra"'), 3)
        self.assertLess(p1.index('class="pmod"'), p1.index('class="tira tres"'))
        self.assertLess(p1.index('class="tira tres"'), p1.index('class="hoy"'))
        for i in re.findall(r'data-pg="([^"]+)"', p1):  # cada llamada es una noticia que va en el diario
            self.assertIn('data-id="%s"' % i, visto["h"])
        js = open(os.path.join(ROOT, "revista", "maqueta.js"), encoding="utf-8").read()
        self.assertIn("[data-pg]", js)
        self.assertIn("En moticias.com", js)

    def test_el_diario_lleva_el_numero_de_la_web_y_remite_a_moticias(self):
        for f in glob.glob(os.path.join(ROOT, "data", "editions", "*.json")):
            ed = json.load(open(f, encoding="utf-8"))
            self.assertEqual(R.numero_diario(ed), "MOTICIAS · Diario n.º %d" % ed["number"])
        with self.assertRaises(SystemExit):
            R.numero_diario({})
        self.assertIn('<a href="https://www.moticias.com/">Más información en moticias.com</a>', R.pie("x"))

    def test_la_semanal_lleva_la_semana_del_ano(self):
        self.assertEqual([R.semana(D(*d)) for d in ((2026, 12, 28), (2027, 1, 3), (2027, 1, 4))], ["2026-s53", "2026-s53", "2027-s01"])
        self.assertEqual(R.rotulo_semana("2027-s01"), "Semana 1 · 2027")
        for f in glob.glob(os.path.join(ROOT, "revista", "numeros", "*.json")):
            R.plan_semanal(os.path.basename(f)[:-5])

    def test_ninguna_direccion_de_correo_en_la_revista(self):
        fs = glob.glob(os.path.join(ROOT, "revista", "*.*")) + glob.glob(os.path.join(ROOT, "revista", "numeros", "*"))
        for f in fs + [os.path.join(ROOT, "src", "revista.py"), os.path.join(ROOT, ".claude", "commands", "revista.md")]:
            self.assertIsNone(re.search(r"[\w.]+@[\w-]+\.\w{2,}", open(f, encoding="utf-8").read()), f)

    def test_el_orden_es_tierra_mar_aire_personas_y_logistica(self):
        z = lambda i, medio, modos, temas=(), imp=3: {"id": i, "medio": medio, "modos": list(modos), "temas": list(temas), "importancia": imp, "title": ""}  # noqa: E731
        with open(os.path.join(ROOT, "verticals", "movilidad.json"), encoding="utf-8") as f:
            o = {m["id"]: m for m in json.load(f)["taxonomia"]["orden"]["medios"]}
        q = [z("1", "tierra", o["tierra"]["personas"][:1], ["infraestructuras"]), z("2", "tierra", o["tierra"]["personas"][:1], ["regulacion"], 5),
             z("3", "tierra", o["tierra"]["personas"][:1], ["regulacion"], 2), z("4", "tierra", o["tierra"]["personas"][1:2]), z("5", "tierra", o["tierra"]["logistica"][:1], imp=5),
             z("6", "mar", o["mar"]["personas"][:1]), z("7", "mar", o["mar"]["logistica"][:1]), z("8", "aire", o["aire"]["personas"][:1], imp=5), z("9", "varios", [], imp=5)]
        self.assertEqual([a["id"] for a in R.ordenar(q[::-1])], list("123456789"))
        self.assertEqual(R.apartado({})["medio"]["id"], "varios")  # sin campos no falla: va al final

    def test_la_semanal_ordena_aunque_el_plan_no(self):
        arts = {i: {"id": i, "medio": i} for i in ("aire", "tierra", "mar")}
        pg = lambda t, i=None: {"tipo": t, "pieza": i}  # noqa: E731
        q = R.en_orden({"paginas": [pg("sumario"), pg("voz", "mar"), pg("cifras"), pg("articulo", "aire"), pg("articulo", "mar"), pg("articulo", "tierra"), pg("agenda"), pg("contra")]}, arts)
        self.assertEqual([p["pieza"] or p["tipo"] for p in q], ["sumario", "mar", "tierra", "mar", "aire", "cifras", "agenda", "contra"])

    def test_el_epub_sabe_redibujar_todos_los_graficos(self):
        import revista_epub as X
        d = {"etiqueta": "a", "valor": 2, "meses": 3, "fecha": "2026-12-28", "texto": "t", "titulo": "T", "rotulo": "r", "lon": -3.7, "lat": 40.4}
        for t in R.GRAFICOS:
            g = {"tipo": t, "titulo": "G", "centro": "c", "centro_nota": "n", "datos": [d, d]}
            self.assertTrue(X.g_html(g) and X.alt_g(g), t)
        with self.assertRaises(SystemExit):
            X.g_html({"tipo": "otro", "titulo": "G", "datos": [d]})

    def test_un_informe_no_deja_pasar_una_cifra_sin_fuente(self):
        import informe as I
        def inf(md, fuentes=None):
            x = {"capitulos": I.capitulos("# uno | K | Título\n> Entradilla\n\n" + md), "graficos": {}, "fuentes": fuentes if fuentes is not None else {"boe": {"titulo": "t", "quien": "BOE", "fecha": "2026-12-01", "url": "https://www.boe.es/"}}}
            I.numera(x)
            return x, I.comprueba(x)
        x, mal = inf("Son 12 trenes [[boe]].")
        self.assertEqual(mal, [])
        self.assertIn('<sup><a href="#boe">1</a></sup>', I.texto(x["capitulos"][0], x, lambda k: "#" + k))
        self.assertTrue(any("Cifra sin fuente" in m for m in inf("Son 12 trenes. Y [[boe]] nada.\n\nSon 13.")[1]))
        self.assertTrue(any("No está en las fuentes" in m for m in inf("Son 12 trenes [[otra]].")[1]))
        self.assertTrue(any("nadie cita" in m for m in inf("Sin cifras.")[1]))

    def test_el_informe_semanal_recoge_cuatro_semanas(self):
        import informe as I
        d0, d1 = I.periodo(2027, 1, "2027-01-06")
        self.assertEqual((d0.date().isoformat(), d1.date().isoformat()), ("2026-12-10", "2027-01-06"))
        self.assertTrue(I.ID.match("2027-03-tierra-2") and I.ID.match("2027-03-tierra") and not I.ID.match("2027-03-tierra-x"))
        d0, d1 = I.periodo(2026, 12)
        self.assertEqual((d0.date().isoformat(), d1.date().isoformat()), ("2026-12-01", "2026-12-31"))


if __name__ == "__main__":
    unittest.main()

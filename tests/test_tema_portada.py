"""El tema de moticias.com (cambio mas-visitas): composición, etiquetas de la cabecera, activación y vuelta atrás. Sin red."""
import io, json, os, re, sys, unittest, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import tema_portada as T  # noqa: E402

V = json.load(open(os.path.join(ROOT, "verticals", "movilidad.json"), encoding="utf-8"))
C = T.ajustes(V)


class Componer(unittest.TestCase):
    def setUp(self):
        self.nom, datos = T.componer(C)
        self.z = zipfile.ZipFile(io.BytesIO(datos))
        self.d = self.z.read("default.hbs").decode()

    def test_mismo_contenido_mismo_nombre(self):
        self.assertEqual(self.nom, T.componer(C)[0])
        self.assertNotEqual(self.nom, T.componer(dict(C, titulo="Otro"))[0])

    def test_lleva_su_version_y_lo_que_hace_falta(self):
        self.assertEqual(T.puesta(self.d), self.nom)
        self.assertNotIn(T.MARCA, self.d)
        for f in ("robots.txt", "assets/marca/portada.jpg", "partials/alta.hbs", "partials/compartir.hbs", "package.json"):
            self.assertIn(f, self.z.namelist())

    def test_portada_y_etiquetas(self):
        self.assertIn(C["titulo"], self.d)
        fotos = re.findall(r'(?:og|twitter):image" content="([^"]*)"', self.d)
        self.assertGreaterEqual(len(fotos), 6)  # portada, etiqueta y pieza sin foto
        for f in fotos:
            self.assertRegex(f, r"^https://www\.moticias\.com/assets/marca/portada\.jpg\?v=[0-9a-f]{8}$")
        self.assertIn('{{#match pagination.total "<" 3}}<meta name="robots" content="noindex, follow">', self.d)

    def test_robots(self):
        r = self.z.read("robots.txt").decode()
        self.assertIn("Sitemap: https://app.moticias.com/noticias.xml", r)
        self.assertNotRegex(r, r"(?m)^Disallow: /\s*$")

    def test_no_toca_una_plantilla_que_no_reconoce(self):
        self.assertRaises(ValueError, T.parchear, "<html></html>", C)


class AlDia(unittest.TestCase):
    def setUp(self):
        self.nom = T.componer(C)[0]
        self.puesto, self.activados, self.registro, self.falla = None, [], [], False
        self.foto = "https://www.moticias.com/assets/marca/portada.jpg"
        self.guardado = {k: getattr(T, k) for k in ("_leer", "_subir", "_pedir")}
        T._leer = self.leer
        T._subir = lambda adm, key, nom, datos: nom
        T._pedir = self.pedir

    def tearDown(self):
        for k, f in self.guardado.items():
            setattr(T, k, f)

    def pedir(self, url, key, datos=None, **_):
        t = re.search(r"/themes/([^/]+)/activate/", url).group(1)
        self.activados.append(t)
        self.puesto = None if t == T.ORIGINAL else t

    def leer(self, url):
        if self.falla and self.puesto == self.nom:
            return ""
        m = '<meta name="moticias-tema" content="%s">' % self.puesto if self.puesto else ""
        m += '<meta property="og:image" content="%s">' % self.foto
        return m + C["titulo"] + '<article><h2><a href="/una-pieza/">x</a></h2><div class="article-main"></div></article></footer>'

    def pasar(self, **k):
        return T.al_dia("https://x.test", "k", V, registrar=lambda a, n, d: self.registro.append(a), esperar=lambda s: None, **k)

    def test_vuelve_atras_si_la_imagen_al_compartir_sale_mal(self):
        self.foto = "https://www.moticias.com" + self.foto  # lo que pasó el 25-12-2026
        self.assertNotIn("activado", self.pasar())
        self.assertIsNone(self.puesto)

    def test_sube_una_vez(self):
        self.assertEqual(self.pasar()["activado"], self.nom)
        self.assertTrue(self.pasar()["al_dia"])
        self.assertEqual(self.activados, [T.ORIGINAL, self.nom])

    def test_si_falla_vuelve_y_no_reintenta(self):
        self.falla = True
        self.assertFalse(self.pasar()["ok"])
        self.assertEqual(self.activados, [T.ORIGINAL, self.nom, T.ORIGINAL])
        self.assertEqual(self.registro, ["tema_revertido"])
        self.assertFalse(self.pasar(revertido=lambda n: True)["ok"])
        self.assertEqual(len(self.activados), 3)

    def test_con_la_web_caida_no_toca_nada(self):
        T._leer = lambda url: ""
        self.assertFalse(self.pasar()["ok"])
        self.assertEqual(self.activados, [])


if __name__ == "__main__":
    unittest.main()

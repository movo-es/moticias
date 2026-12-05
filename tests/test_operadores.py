"""Pruebas sin red del directorio de operadores socios y de la edición de Apetam (cambio OpenSpec `edicion-apetam`).

  python3 -I -m unittest tests/test_operadores.py      (desde la carpeta del proyecto)
"""
import copy, json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import operadores as OP  # noqa: E402
import selector as S  # noqa: E402

C = OP.config("apetam")
FICHAS = OP.cargar("apetam")
EJ = next(o for o in FICHAS if o["id"] == "ejemplo-autocares-sierra-y-mar")


class BDFalsa:
    class ErrorBD(Exception):
        pass

    def __init__(self):
        self.tablas = {}

    def configurada(self):
        return True

    def insertar(self, tabla, filas):
        filas = filas if isinstance(filas, list) else [filas]
        out = []
        for f in filas:
            f = dict(f, id="id-%d" % (len(self.tablas.get(tabla, [])) + 1))
            self.tablas.setdefault(tabla, []).append(f)
            out.append(f)
        return out


def envio(**cambios):
    d = {"nombre": "Autocares Prueba S.L.", "municipio": "Ronda", "servicios": ["escolar", "inventado"], "flota_autocar": "7",
         "persona": "Persona Prueba", "correo": "prueba@example.org", "permiso_tratamiento": True, "permiso_movenbus": "on", "t": 30}
    d.update(cambios)
    return d


class Fichas(unittest.TestCase):
    def test_las_fichas_del_repositorio_son_validas(self):
        for o in FICHAS:
            self.assertEqual(OP.validar(o, C), [], o["_fichero"])

    def test_los_ejemplos_nunca_se_publican(self):
        self.assertTrue(all(o["estado"] == "ejemplo" for o in FICHAS if o["id"].startswith("ejemplo-")))
        self.assertEqual(OP.publicables(FICHAS, C), [])

    def test_publicar_exige_fuentes_y_no_aprobacion(self):
        o = dict(copy.deepcopy(EJ), estado="publicado")
        for k in ("aprobada_at", "permiso_publicacion_at"):
            o.pop(k, None)
        self.assertEqual(OP.validar(o, C), [])
        self.assertIn("datos públicos", OP.ficha(o, C))
        o.pop("fuentes")
        self.assertIn("fuentes", " ".join(OP.validar(o, C)))

    def test_aprobacion_a_medias(self):
        o = dict(copy.deepcopy(EJ), estado="publicado", aprobada_at="2026-12-05")
        o.pop("permiso_publicacion_at", None)
        self.assertIn("aprobación a medias", " ".join(OP.validar(o, C)))
        o["permiso_publicacion_at"] = "2026-12-05"
        self.assertIn("aprobada por la propia empresa", OP.ficha(o, C))

    def test_autonomo_necesita_permiso_expreso(self):
        o = dict(copy.deepcopy(EJ), estado="publicado", aprobada_at="2026-12-05", permiso_publicacion_at="2026-12-05", es_autonomo=True)
        self.assertIn("autónomo publicado sin su permiso expreso", OP.validar(o, C))

    def test_ningun_dato_personal_o_privado_en_la_ficha(self):
        for k in ("contacto_persona", "domicilio", "dni", "tecnologia", "intereses"):
            self.assertTrue(any(k in e for e in OP.validar(dict(EJ, **{k: "x"}), C)), k)

    def test_valores_fuera_de_catalogo(self):
        e = " ".join(OP.validar(dict(EJ, servicios=["teletransporte"], flota={"nave": 1}), C))
        self.assertIn("servicio desconocido", e)
        self.assertIn("vehículo desconocido", e)


class Sellos(unittest.TestCase):
    def test_apagados_en_fichas_reales(self):
        real = dict(copy.deepcopy(EJ), estado="publicado")
        self.assertFalse(C["movenbus"]["sello_activo"])
        self.assertEqual(OP.sellos_vigentes(real, C, "2027-01-01"), [])

    def test_vigencia(self):
        c = copy.deepcopy(C)
        c["movenbus"]["sello_activo"] = True
        o = dict(copy.deepcopy(EJ), estado="publicado")
        self.assertEqual(len(OP.sellos_vigentes(o, c, "2027-01-01")), 2)
        self.assertEqual(OP.sellos_vigentes(o, c, "2027-12-01"), [])

    def test_svg_accesible(self):
        for t in OP.SELLOS:
            s = OP.sello_svg(t)
            self.assertIn('role="img"', s)
            self.assertIn("<title>", s)


class Paginas(unittest.TestCase):
    def test_respuesta_directa_y_datos_estructurados(self):
        h = OP.directorio(FICHAS, C)
        self.assertIn('class="respuesta-directa"', h)
        self.assertIn('"@type": "ItemList"', h)
        self.assertNotIn("ejemplo-autocares", re.search(r'ld\+json">(.*?)</script>', h).group(1))  # los ejemplos no entran en el ItemList

    def test_ficha_de_ejemplo_marcada_y_sin_datos_estructurados(self):
        h = OP.ficha(EJ, C)
        self.assertIn("Ficha de ejemplo", h)
        self.assertNotIn("application/ld+json", h)

    def test_formulario_con_permisos_separados_y_sin_marcar(self):
        h = OP.alta(C)
        for k in ("tratamiento", "publicacion", "movenbus", "boletin"):
            self.assertIn('name="permiso_%s"' % k, h)
        self.assertNotIn("checked", h)
        self.assertIn('name="permiso_tratamiento" required', h)


class Formulario(unittest.TestCase):
    def setUp(self):
        OP._ORIGEN.clear()

    def test_guarda_sin_publicar_y_apunta_permisos(self):
        bd = BDFalsa()
        st, r = OP.recibir(envio(), "1.2.3.4", c=C, bd=bd)
        self.assertEqual(st, 200, r)
        fila = bd.tablas["operadores_envios"][0]
        self.assertEqual(fila["estado"], "recibido")
        self.assertEqual(fila["ficha"]["servicios"], ["escolar"])  # lo desconocido se descarta
        self.assertEqual(fila["ficha"]["flota"], {"autocar": 7})
        self.assertNotIn("correo", fila["ficha"])  # el correo de la persona nunca va a la ficha
        self.assertEqual([p["permiso"] for p in bd.tablas["operadores_permisos"]], ["movenbus"])

    def test_sin_permiso_de_tratamiento_no_guarda(self):
        bd = BDFalsa()
        st, _ = OP.recibir(envio(permiso_tratamiento=False), "1.2.3.4", c=C, bd=bd)
        self.assertEqual(st, 400)
        self.assertEqual(bd.tablas, {})

    def test_robots(self):
        bd = BDFalsa()
        self.assertEqual(OP.recibir(envio(web2="x"), "1.2.3.4", c=C, bd=bd)[0], 200)
        self.assertEqual(OP.recibir(envio(t=1), "1.2.3.4", c=C, bd=bd)[0], 400)
        self.assertEqual(bd.tablas, {})

    def test_limite_por_origen(self):
        bd = BDFalsa()
        st = [OP.recibir(envio(), "9.9.9.9", c=C, bd=bd)[0] for _ in range(C["formulario"]["maximo_por_origen_dia"] + 1)]
        self.assertEqual(st[-1], 429)


class Edicion(unittest.TestCase):
    def test_filtro_por_ejes(self):
        with open(os.path.join(ROOT, "data", "perfiles", "apetam.json"), encoding="utf-8") as f:
            p = json.load(f)
        p["filters"]["days"] = 60
        sel = S.seleccionar(p, hasta="2026-12-05")
        self.assertTrue(sel["articles"])
        for a in sel["articles"]:
            self.assertTrue(set(a.get("modos") or []) & {"autobus", "transporte-demanda", "carretera"})

    def test_selector_respeta_los_ejes(self):
        f = {"modos_transporte": ["autobus"], "territorios": ["andalucia"]}
        self.assertTrue(S.pasa_pieza({"modos": ["autobus"], "territorios": ["andalucia"], "date": "2026-12-01"}, f, None, None))
        self.assertFalse(S.pasa_pieza({"modos": ["aerolineas"], "territorios": ["andalucia"], "date": "2026-12-01"}, f, None, None))
        self.assertFalse(S.pasa_pieza({"modos": ["autobus"], "territorios": ["madrid"], "date": "2026-12-01"}, f, None, None))


class Cron(unittest.TestCase):
    """El cron ghost_al_dia publica el directorio una vez y no lo repite si nada cambió; sin rutas, ninguna ficha."""

    def test_al_dia_con_ghost_falso(self):
        import ghost_publish as G
        paginas, llamadas = {}, []

        def api(metodo, url, tok, cuerpo=None):
            llamadas.append((metodo, url))
            m = re.search(r"/(pages|posts)/slug/([^/]+)/", url)
            if metodo == "GET" and m:
                p = paginas.get(m.group(2))
                return (200, {m.group(1): [dict(id=m.group(2), updated_at="x", html=p)]}) if p is not None else (404, {})
            if metodo in ("POST", "PUT"):
                tipo = "pages" if "/pages/" in url else "posts"
                o = cuerpo[tipo][0]
                paginas[o.get("slug") or url.split("/")[-2]] = o.get("html", "")
                return 201, {}
            return 404, {}
        viejo = (G.api, G.ghost_token, G.admin_base, OP.rutas_activas)
        G.api, G.ghost_token, G.admin_base = api, (lambda k: "t"), (lambda u: u)
        OP.rutas_activas = lambda *a: False
        try:
            self.assertEqual(OP.socios_activos(), ["apetam"])
            r = OP.al_dia("https://ghost", "k")
            self.assertIsInstance(r["apetam"], list)
            self.assertIn("apetam-socios", paginas)
            self.assertIn("apetam-socios-alta", paginas)
            self.assertFalse([u for m, u in llamadas if m in ("POST", "PUT") and "/posts/" in u])
            self.assertEqual(OP.al_dia("https://ghost", "k")["apetam"], "al día")
        finally:
            G.api, G.ghost_token, G.admin_base, OP.rutas_activas = viejo


if __name__ == "__main__":
    unittest.main()

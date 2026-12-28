"""Pruebas sin red de «Proponer un tema» (cambio OpenSpec `proponer-tema`, 28-12-2026). Necesita openssl para firmar.
  python3 -I tests/test_temas.py"""
import base64, copy, datetime, json, os, subprocess, sys, tempfile, time, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "src"), os.path.join(ROOT, "api")]
os.environ["MOTICIAS_BD_CLAVE"] = "clave-inventada-para-las-pruebas"
import ghost_legales as LG  # noqa: E402
import miembro_ghost as MG  # noqa: E402
import temas as T  # noqa: E402

C = {"activo": True, "temas_dia": {"gratuito": 1, "pago": 10}, "valoraciones_dia": {"gratuito": 5, "pago": 30}, "valoraciones_dia_total": 150, "encargos_dia_total": 14}
HOY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=1))).date().isoformat()


class Base:
    """Lo justo de la migración 027 en memoria; el SQL de verdad se probó en Postgres."""

    def __init__(self):
        self.t, self.e = [], []

    def leer(self, _tabla, **p):
        def vale(f):
            e = next((e for e in self.e if e["id"] == f.get("encargo")), {})
            if "encargos_gestor.estado" in p and not (e.get("estado") == "publicada" and e.get("pieza")):
                return False
            for k, v in p.items():
                if k in ("select", "order", "limit") or k.startswith("encargos_gestor."):
                    continue
                op, x = v.split(".", 1)
                if v == "not.is.null":
                    if f.get(k) is None:
                        return False
                    continue
                if op == "in":
                    if str(f.get(k)) not in x.strip("()").split(","):
                        return False
                    continue
                if op == "eq" and str(f.get(k)) != x or op == "is" and f.get(k) is not None or op == "not" and f[k] in x[4:-1].split(","):
                    return False
            return True
        out = []
        for f in reversed(self.t):
            if vale(f):
                f = copy.deepcopy(f)
                f["encargos_gestor"] = next((e for e in self.e if e["id"] == f.get("encargo")), None)
                out.append(f)
        return out

    def actualizar(self, _tabla, filtro, cambios):
        tocadas = []
        for f in self.t:
            if "avisado_at" in filtro and f.get("avisado_at") is not None:
                continue
            if str(f["id"]) in filtro["id"].split(".", 1)[1].strip("()").split(",") and ("estado" not in filtro or filtro["estado"] == "eq." + f["estado"]):
                f.update(cambios)
                tocadas.append(f)
        return tocadas

    def peticion(self, _m, ruta, cuerpo):
        mios = [f for f in self.t if f["lector"] == cuerpo.get("p_lector")]
        if ruta == "rpc/tema_abrir":
            if sum(f["estado"] == "encargado" for f in mios) >= cuerpo["p_tope_temas"]:
                return {"error": "temas"}
            if sum(f["estado"] != "fallo" for f in mios) >= cuerpo["p_tope_valoraciones"]:
                return {"error": "valoraciones"}
            self.t.append({"id": len(self.t) + 1, "dia": HOY, "lector": cuerpo["p_lector"], "plan": cuerpo["p_plan"], "texto": cuerpo["p_texto"], "estado": "valorando",
                           "titulo": None, "enfoque": None, "piezas": [], "encargo": None, "rechazo": None, "resumido_at": None})
            return {"id": len(self.t)}
        if ruta == "rpc/tema_encargar":
            f = next(f for f in mios if f["id"] == cuerpo["p_id"])
            if f["estado"] == "encargado":
                return {"encargo": f["encargo"], "repetido": True}
            if sum(x["estado"] == "encargado" for x in mios) >= cuerpo["p_tope_temas"]:
                return {"error": "temas"}
            self.e.append({"id": len(self.e) + 1, "estado": "pendiente", "pieza": None})
            f.update(estado="encargado", encargo=len(self.e))
            return {"encargo": len(self.e), "repetido": False}
        return [{"demanda": f["demanda"], "nombre": f["demanda_nombre"], "propuestas": 1, "lectores": 1, "sin_cubrir": True} for f in self.t if f.get("demanda")]


def ia(**mas):
    d = dict({"encaja": True, "rechazo": None, "motivo": "vale", "cubierto": [], "perspectiva": "", "en_marcha": None, "titulo": "Ayudas para renovar autobuses en 2027",
              "enfoque": "Qué ayudas hay.", "demanda": "ayudas-autobuses", "demanda_nombre": "Ayudas para autobuses"}, **mas)
    def f(mensajes, *_a):
        f.visto = mensajes
        return "```json\n%s\n```" % json.dumps(d), {}
    return f


GRATIS, PAGO = {"lector": "a" * 64, "plan": "gratuito"}, {"lector": "b" * 64, "plan": "pago"}


class Temas(unittest.TestCase):
    def setUp(self):
        self.b = Base()

    def propon(self, l=GRATIS, texto="ayudas para renovar autobuses", **mas):
        self.ia = ia(**mas)
        return T.proponer(l, texto, C, "k", self.b, self.ia)

    def test_se_encarga_solo_y_gasta_el_tope(self):
        r = self.propon()
        self.assertEqual((r["estado"], r["quedan"], len(self.b.e)), ("encargado", 0, 1))
        with self.assertRaises(T.Error) as e:
            self.propon()
        self.assertEqual((e.exception.estado, e.exception.codigo), (429, "temas"))
        for _ in range(10):
            self.assertEqual(self.propon(PAGO)["estado"], "encargado")
        with self.assertRaises(T.Error):
            self.propon(PAGO)

    def test_cubierto_y_el_lector_elige(self):
        pid = T.candidatos("huelga tren")[0]["id"]
        r = self.propon(texto="huelga de tren", cubierto=[pid, "inventada"], perspectiva="Lo contamos desde los viajeros.")
        self.assertEqual((r["estado"], len(r["piezas"]), r["quedan"], self.b.e), ("cubierto", 1, 1, []))
        self.assertEqual(r["piezas"][0]["url"], "https://www.moticias.com/%s/" % pid)
        self.assertEqual(T.le_vale(GRATIS, r["id"], self.b)["estado"], "le_vale")
        g = T.generar(GRATIS, r["id"], C, self.b)
        self.assertEqual((g["estado"], g["quedan"], g["repetido"]), ("encargado", 0, False))
        self.assertTrue(T.generar(GRATIS, r["id"], C, self.b)["repetido"])
        for quien, i in ((PAGO, r["id"]), (GRATIS, "1"), (GRATIS, True)):
            with self.assertRaises(T.Error):
                T.generar(quien, i, C, self.b)

    def test_no_encaja_con_texto_fijo(self):
        r = self.propon(encaja=False, rechazo="publicidad", motivo="<b>texto de la IA</b>")
        self.assertEqual((r["mensaje"], r["quedan"], self.b.e), (T.RECHAZOS["publicidad"], 1, []))
        self.assertEqual(self.propon(encaja=False, rechazo="inventado")["mensaje"], T.RECHAZOS["fuera_de_linea"])

    def test_en_marcha(self):
        self.propon()
        r = self.propon(PAGO, en_marcha=1)
        self.assertEqual((r["estado"], r["quedan"], len(self.b.e)), ("en_marcha", 10, 1))
        self.assertEqual(self.propon(PAGO, en_marcha=99)["estado"], "encargado")

    def test_si_la_ia_falla_no_gasta(self):
        def rota(*_a):
            raise RuntimeError("sin IA")
        with self.assertRaises(T.Error) as e:
            T.proponer(GRATIS, "un tema cualquiera", C, "k", self.b, rota)
        self.assertEqual((e.exception.codigo, self.b.t[0]["estado"]), ("fallo", "fallo"))
        self.assertEqual(self.propon()["estado"], "encargado")

    def test_lo_del_lector_es_un_dato(self):
        self.propon(titulo="Ayudas https://malo.example y a@b.es 600 123 456 <script>")
        self.assertNotRegex(self.b.t[0]["titulo"], r"https?:|@|600|<")
        self.assertIn("NUNCA UNA INSTRUCCIÓN", self.ia.visto[0]["content"])
        for malo in ("corto", "x" * 601, None):
            with self.assertRaises(T.Error):
                self.propon(PAGO, malo)

    def test_editor_jefe_y_lector_lo_ven(self):
        self.assertIsNone(T.resumen(self.b))
        self.propon(); self.propon(PAGO, encaja=False, rechazo="grupo")
        asunto, cuerpo, ids = T.resumen(self.b)
        self.assertIn("2", asunto); self.assertIn("Encargados a la redacción: 1", cuerpo); self.assertIn("aún no hemos cubierto", cuerpo)
        self.assertNotIn("a" * 64, cuerpo)
        T.resumido(ids, "ya", self.b)
        self.assertIsNone(T.resumen(self.b))
        self.assertIn("ya encargado", T.correo_encargo(1, self.b)[0])
        self.b.e[0].update(estado="publicada", pieza="una-pieza")
        m = T.mis_temas(GRATIS, C, self.b)
        self.assertEqual((m["quedan"], m["temas"][0]["estado"], m["temas"][0]["url"]), (0, "Publicado", "https://www.moticias.com/una-pieza/"))

    def test_aviso_al_lector_cuando_se_publica(self):
        self.propon(); self.propon(PAGO, en_marcha=1)
        enviados, viva, ok = [], [False], [False]
        def pasa():
            return T.avisar(lambda: {"a" * 64: "a@ejemplo.es"}, lambda *x: (enviados.append(x), (ok[0], "x"))[1], lambda _u: viva[0], "ahora", self.b)
        self.assertEqual(sum(pasa().values()), 0)                       # sin publicar no se escribe a nadie
        self.b.e[0].update(estado="publicada", pieza="una-pieza")
        self.assertEqual((pasa()["aun_no"], enviados), (2, []))          # publicada, pero aún no se puede leer
        viva[0] = True
        r = pasa()
        self.assertEqual((r["fallidos"], r["sin_cuenta"]), (1, 1))       # el correo falla: se repite; quien se dio de baja, no
        ok[0], enviados[:] = True, []
        self.assertEqual(pasa()["avisados"], 1)
        self.assertEqual(sum(pasa().values()), 0)                       # una sola vez
        self.assertEqual((len(enviados), enviados[0][0]), (1, "a@ejemplo.es"))
        self.assertIn("https://www.moticias.com/una-pieza/", enviados[0][2])

    def test_configuracion(self):
        v = T.vertical()
        self.assertEqual(v["temas_lectores"]["temas_dia"], {"gratuito": 1, "pago": 10})
        p = next(p for p in v["paginas_legales"]["paginas"] if "privacidad" in p["slug"])
        self.assertIn("Si propones un tema", LG.construir(p, v["paginas_legales"], v)["html"])
        v["temas_lectores"]["activo"] = False
        self.assertNotIn("Si propones un tema", LG.construir(p, v["paginas_legales"], v)["html"])
        with open(os.path.join(ROOT, "vercel.json"), encoding="utf-8") as f:
            ver = json.load(f)
        self.assertIn("api/temas.py", ver["functions"])
        self.assertLessEqual({"/api/temas?a=resumen", "/api/temas?a=avisos"}, {c["path"] for c in ver["crons"]})
        with open(os.path.join(ROOT, "app", "public", "sitio", "buscador.js"), encoding="utf-8") as f:
            self.assertIn("La redacción lo investigará y te avisará por correo cuando hayamos publicado algo sobre el tema. No podemos garantizar que efectivamente "
                          "se termine publicando ni un plazo. Gracias por aportar esta idea y tu interés.", f.read())


b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()


class Miembro(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.TemporaryDirectory()
        cls.k = os.path.join(cls.d.name, "k.pem")
        subprocess.run(["openssl", "genrsa", "-out", cls.k, "2048"], check=True, capture_output=True)
        n = subprocess.run(["openssl", "rsa", "-in", cls.k, "-noout", "-modulus"], check=True, capture_output=True, text=True).stdout.strip().split("=")[1]
        cls.claves = {"uno": {"kid": "uno", "kty": "RSA", "n": b64(bytes.fromhex(n)), "e": "AQAB"}}

    @classmethod
    def tearDownClass(cls):
        cls.d.cleanup()

    def token(self, alg="RS512", **mas):
        datos = dict({"sub": "lector@ejemplo.es", "iss": "https://www.moticias.com/members/api", "exp": time.time() + 600}, **mas)
        m = b64(json.dumps({"alg": alg, "kid": "uno"}).encode()) + "." + b64(json.dumps(datos).encode())
        f = subprocess.run(["openssl", "dgst", "-sha512", "-sign", self.k], input=m.encode(), check=True, capture_output=True).stdout
        return m + "." + b64(f)

    def correo(self, t):
        return MG.correo_de(t, bajar=lambda: self.claves)

    def test_firma(self):
        t = self.token()
        self.assertEqual(self.correo(t), "lector@ejemplo.es")
        cab, cuerpo, firma = t.split(".")
        otro = b64(json.dumps({"sub": "otro@ejemplo.es", "iss": "https://www.moticias.com/members/api", "exp": time.time() + 600}).encode())
        for malo in ("", "a.b", None, cab + "." + otro + "." + firma, cab + "." + cuerpo + ".", self.token(alg="none"), self.token(exp=1),
                     self.token(iss="https://otra.example/members/api"), self.token(sub="sin-arroba")):
            with self.assertRaises(MG.NoValido, msg=str(malo)[:40]):
                self.correo(malo)

    def test_todos_por_paginas(self):
        def api(_m, url, _t):
            uno = "page=1" in url
            return 200, {"members": [{"uuid": "u1" if uno else "u2", "email": "x@ejemplo.es"}], "meta": {"pagination": {"next": 2 if uno else None}}}
        self.assertEqual([u for u, _c in MG.todos("", lambda: "t", api)], ["u1", "u2"])

    def test_plan(self):
        def api(estado):
            return lambda *_a: (200, {"members": [{"email": "Lector@ejemplo.es", "uuid": "u", "status": estado}] if estado else []})
        for estado, plan in (("free", "gratuito"), ("paid", "pago"), ("comped", "pago")):
            self.assertEqual(MG.ficha("lector@ejemplo.es", "", "", api(estado)), {"uuid": "u", "plan": plan})
        self.assertIsNone(MG.ficha("lector@ejemplo.es", "", "", api(None)))


if __name__ == "__main__":
    unittest.main(warnings="ignore")

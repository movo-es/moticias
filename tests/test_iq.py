"""Pruebas sin red de Transport IQ, la sección «Suscriptores» (cambio OpenSpec `transport-iq-suscriptores`, 22-12-2026).

  python3 -I tests/test_iq.py
"""
import base64, copy, datetime, hashlib, json, os, re, sys, time, unittest, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
os.environ["MOTICIAS_BD_CLAVE"] = "clave-inventada-para-las-pruebas"
import ghost_iq as GQ  # noqa: E402
import ghost_legales as LG  # noqa: E402
import iq as IQ  # noqa: E402
import oidc_github as O  # noqa: E402


class Base:
    """Una base en memoria con lo justo de PostgREST que usa src/iq.py."""

    def __init__(self):
        self.t = {k: [] for k in ("iq_paquete", "iq_suscriptores", "iq_permisos", "iq_eventos", "iq_deseos", "iq_avisos")}

    def configurada(self):
        return True

    def _van(self, tabla, filtros):
        def vale(f):
            for k, v in filtros.items():
                if k in ("select", "order", "limit"):
                    continue
                op, valor = v.split(".", 1)
                if op == "eq" and str(f.get(k)) != valor or op == "gte" and str(f.get(k)) < valor:
                    return False
            return True
        return [f for f in self.t[tabla] if vale(f)]

    def leer(self, tabla, **p):
        return copy.deepcopy(self._van(tabla, p))

    def insertar(self, tabla, filas):
        for f in filas:
            f = dict(f, id=f.get("id") or str(uuid.uuid4()), creado_at=IQ.marca())
            if tabla == "iq_suscriptores":
                f = dict({"version": 1, "fallos": 0, "enlace_at": None, "bloqueado_hasta": None, "verificado_at": None}, **f)
            self.t[tabla].append(f)
        return copy.deepcopy(self.t[tabla][-len(filas):])

    def actualizar(self, tabla, filtro, cambios):
        van = self._van(tabla, filtro)
        for f in van:
            f.update(cambios)
        return copy.deepcopy(van)

    def upsert(self, tabla, filas, conflicto="id"):
        self.t[tabla] = [f for f in self.t[tabla] if f["id"] not in {x["id"] for x in filas}] + filas
        return filas


class Buzon:
    def __init__(self):
        self.cartas = []

    def __call__(self, asunto, cuerpo, para):
        self.cartas.append((asunto, cuerpo, para))
        return True, "ok"

    def enlace(self):
        return re.search(r'#enlace=([^"]+)"', self.cartas[-1][1]).group(1)


def conf(activo=True, **mas):
    return dict(copy.deepcopy(IQ.config()), activo=activo, **mas)


def formulario(**cambios):
    d = {"nombre": "Persona Inventada", "correo": "Persona@Example.com", "telefono": "600 000 000", "cargo": "Jefa de tráfico", "funcion": "operaciones",
         "empresa": "Autocares Inventados", "nif": "B-1234567 8", "web": "example.com", "tipo_empresa": "operador", "plantilla": "10-49", "flota": "6-20",
         "provincia": "Granada", "segmentos": ["escolar", "discrecional", "otra cosa"], "intereses": ["costes"],
         "condiciones": True, "novedades": False, "deseo": "Un aviso cuando salga un concurso escolar en mi provincia"}
    return dict(d, **cambios)


class Puerta(unittest.TestCase):
    def setUp(self):
        IQ._ORIGEN.clear()
        self.bd, self.buzon, self.c = Base(), Buzon(), conf()

    def alta(self, **cambios):
        return IQ.alta(formulario(**cambios), "10.0.0.1", self.c, self.bd, self.buzon)

    def confirma(self, clave="una frase bien larga"):
        return IQ.usar_enlace(self.buzon.enlace(), clave, self.bd)[0]

    def error(self, estado, f, *a, **k):
        with self.assertRaises(IQ.Error) as e:
            f(*a, **k)
        self.assertEqual(e.exception.estado, estado, e.exception.texto)
        return e.exception.texto

    def test_apagado_no_hay_altas(self):
        c = dict(IQ.config(), activo=False)
        self.assertIsNone(IQ.para_la_web(c))
        self.error(503, IQ.alta, formulario(), "10.0.0.1", c, self.bd, self.buzon)

    def test_alta_confirma_y_entra(self):
        self.alta()
        s = self.bd.t["iq_suscriptores"][0]
        self.assertEqual((s["estado"], s["correo"], s["nif"], s["web"], s["segmentos"]),
                         ("pendiente", "persona@example.com", "B12345678", "https://example.com", ["discrecional", "escolar"]))
        self.assertEqual([(p["permiso"], p["dado"]) for p in self.bd.t["iq_permisos"]], [("condiciones", True), ("novedades", False)])
        self.assertEqual(self.bd.t["iq_permisos"][0]["texto"], self.c["formulario"]["permisos"]["condiciones"])
        self.assertEqual(len(self.bd.t["iq_deseos"]), 1)
        self.assertEqual(IQ.usar_enlace(self.buzon.enlace(), bd=self.bd), (None, {"pide_clave": True, "nueva": True}))   # mirar no lo gasta
        self.error(400, IQ.usar_enlace, self.buzon.enlace(), "corta", self.bd)
        quien = self.confirma()
        self.assertEqual(quien["estado"], "activo")
        self.assertNotIn("una frase", json.dumps(self.bd.t))                    # la contraseña no se guarda
        self.error(400, IQ.usar_enlace, self.buzon.enlace(), "una frase bien larga", self.bd)        # un solo uso
        cookie = IQ.galleta(quien).split(";")[0].split("=", 1)[1]
        self.assertEqual(IQ.sesion(cookie, self.bd)["id"], quien["id"])
        self.assertIsNone(IQ.sesion(cookie[:-1] + ("0" if cookie[-1] != "0" else "1"), self.bd))

    def test_faltan_datos(self):
        t = self.error(400, self.alta, telefono="", flota="", segmentos=[])
        for x in ("tu teléfono", "cuántos vehículos", "qué transporte"):
            self.assertIn(x, t)
        self.alta(tipo_empresa="administracion", flota="")                      # la flota solo se pide a quien tiene autobuses
        self.error(400, self.alta, condiciones=False)

    def test_un_robot_no_deja_nada(self):
        self.alta(web2="https://robot")
        self.assertEqual((self.bd.t["iq_suscriptores"], self.buzon.cartas), ([], []))

    def test_misma_respuesta_con_y_sin_cuenta(self):
        uno = self.alta()
        self.confirma()
        self.assertEqual(self.alta(empresa="Otra"), uno)
        self.assertEqual(self.bd.t["iq_suscriptores"][0]["empresa"], "Autocares Inventados")    # nadie cambia los datos de otro
        self.assertIn("Ya tienes cuenta", self.buzon.cartas[-1][0])
        n = len(self.buzon.cartas)
        self.assertEqual(IQ.pedir_enlace("nadie@example.com", "clave", self.c, self.bd, self.buzon), IQ.pedir_enlace("persona@example.com", "clave", self.c, self.bd, self.buzon))
        self.assertEqual(len(self.buzon.cartas), n)                             # ni a quien no existe ni dos correos seguidos

    def test_entrar_y_bloqueo(self):
        self.alta()
        self.error(401, IQ.entrar, "persona@example.com", "una frase bien larga", self.bd)      # sin confirmar no se entra
        self.confirma()
        self.assertTrue(IQ.entrar(" PERSONA@example.com", "una frase bien larga", self.bd))
        for _ in range(IQ.FALLOS_MAXIMOS):
            self.error(401, IQ.entrar, "persona@example.com", "otra", self.bd)
        self.error(429, IQ.entrar, "persona@example.com", "una frase bien larga", self.bd)
        self.assertEqual(self.error(401, IQ.entrar, "nadie@example.com", "x", self.bd), self.error(401, IQ.entrar, "persona@example.com.", "x", self.bd))

    def test_recuperar_cierra_las_demas_sesiones(self):
        self.alta()
        s = self.confirma()
        vieja = IQ.galleta(s).split(";")[0].split("=", 1)[1]
        IQ.pedir_enlace("persona@example.com", "clave", self.c, self.bd, self.buzon)
        e = self.buzon.enlace()
        self.assertEqual(IQ.usar_enlace(e, bd=self.bd), (None, {"pide_clave": True, "nueva": False}))   # mirar no lo gasta
        IQ.usar_enlace(e, "otra frase bien larga", bd=self.bd)
        self.assertIsNone(IQ.sesion(vieja, self.bd))
        self.assertTrue(IQ.entrar("persona@example.com", "otra frase bien larga", self.bd))

    def test_apagado_no_sale_en_la_web_y_en_la_previa_si(self):
        self.assertIsNone(IQ.para_la_web(dict(self.c, activo=False, portada=True, menu=True)))
        self.assertIsNone(IQ.para_la_web(dict(self.c, activo=True, portada=False, menu=False)))
        self.assertEqual(IQ.para_la_web(dict(self.c, activo=True, portada=True, menu=False))["menu"], False)
        self.assertTrue(IQ.para_la_web(dict(self.c, activo=False), ver=True)["portada"])

    def test_quien_se_apunta_con_el_correo_de_otro_no_entra(self):
        self.alta()
        self.alta(nombre="Alguien Con Prisa")
        self.assertIsNone(self.bd.t["iq_suscriptores"][0]["huella"])            # no queda ninguna contraseña puesta por nadie
        self.confirma()
        self.assertTrue(IQ.entrar("persona@example.com", "una frase bien larga", self.bd))

    def test_un_enlace_no_vale_de_sesion(self):
        self.alta()
        self.assertIsNone(IQ.sesion(self.buzon.enlace(), self.bd))

    def test_baja(self):
        self.alta()
        s = self.confirma()
        cookie = IQ.galleta(s).split(";")[0].split("=", 1)[1]
        IQ.baja(s, self.bd)
        self.assertIsNone(IQ.sesion(cookie, self.bd))
        self.error(401, IQ.entrar, "persona@example.com", "una frase bien larga", self.bd)
        self.alta()                                                             # y puede volver
        self.assertEqual(self.bd.t["iq_suscriptores"][0]["estado"], "pendiente")

    def test_apuntes(self):
        self.alta()
        s = self.bd.t["iq_suscriptores"][0]
        IQ.evento(s, "indicador", "gasoleo", self.bd)
        self.error(400, IQ.evento, s, "alta", "x", self.bd)
        self.error(400, IQ.evento, s, "indicador", "<script>", self.bd)
        self.error(400, IQ.deseo, s, " ", self.bd)

    def test_informe_semanal(self):
        self.alta()
        s = self.confirma()
        IQ.evento(s, "indicador", "gasoleo", self.bd)
        asunto, cuerpo = IQ.informe_semanal(IQ.semana(self.bd), self.c)
        self.assertEqual(asunto, "Transport IQ · 1 alta esta semana")
        for x in ("Autocares Inventados", "Indicador: gasoleo (1)", "concurso escolar en mi provincia"):
            self.assertIn(x, cuerpo)

    def test_las_pruebas_del_equipo_no_cuentan(self):
        self.alta()
        s = self.confirma()
        IQ.evento(s, "indicador", "gasoleo", self.bd)
        for x in self.bd.t["iq_suscriptores"]:
            x["origen"] = "prueba"
        asunto, cuerpo = IQ.informe_semanal(IQ.semana(self.bd), self.c)
        self.assertNotIn("1 alta", asunto)
        for x in ("Autocares Inventados", "gasoleo", "concurso escolar en mi provincia"):
            self.assertNotIn(x, cuerpo)


# ---------- la entrega firmada ----------
def _primo(semilla):
    """Primo probable de 512 bits a partir de una semilla: clave de juguete, siempre la misma, solo para estas pruebas."""
    n = int.from_bytes(hashlib.sha512(semilla).digest(), "big") | (3 << 510) | 1
    while any(n % p == 0 for p in (3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)) or pow(2, n - 1, n) != 1 or (n - 1) % 65537 == 0:
        n += 2
    return n


P1, P2 = _primo(b"uno"), _primo(b"dos")
N, D = P1 * P2, pow(65537, -1, (P1 - 1) * (P2 - 1))
b64 = lambda b: base64.urlsafe_b64encode(b).decode().rstrip("=")
JWK = {"kid": "k1", "kty": "RSA", "n": b64(N.to_bytes((N.bit_length() + 7) // 8, "big")), "e": b64(b"\x01\x00\x01")}


def documento(kid="k1", alg="RS256", **cambios):
    d = dict({"iss": O.EMISOR, "aud": "transport-iq", "repository": "movo-es/conocimiento", "ref": "refs/heads/main", "sha": "abc",
              "nbf": time.time() - 5, "exp": time.time() + 300}, **cambios)
    m = b64(json.dumps({"alg": alg, "kid": kid}).encode()) + "." + b64(json.dumps(d).encode())
    largo = (N.bit_length() + 7) // 8
    r = O._PREFIJO + hashlib.sha256(m.encode()).digest()
    f = pow(int.from_bytes(b"\x00\x01" + b"\xff" * (largo - len(r) - 3) + b"\x00" + r, "big"), D, N).to_bytes(largo, "big")
    return m + "." + b64(f)


def comprobar(token, aud, repo):
    return O.comprobar(token, aud, repo, bajar=lambda: {"k1": JWK})


PAQUETE = {"version": 1, "dia": "2026-12-22", "generado": "2026-12-22T13:33:13+00:00", "concursos": [], "normas": [],
           "indicadores": [{"id": "i%d" % n} for n in range(25)],
           "modelos": [{"id": "a", "fase": "suscriptor"}, {"id": "b", "fase": "laboratorio"}]}


class Entrega(unittest.TestCase):
    def setUp(self):
        self.bd, self.c = Base(), conf(activo=False)

    def test_llega_aunque_este_apagado(self):
        IQ.recibir(documento(), PAQUETE, self.c, self.bd, comprobar)
        IQ.recibir(documento(), dict(PAQUETE, dia="2026-12-23"), self.c, self.bd, comprobar)
        self.assertEqual([f["dia"] for f in self.bd.t["iq_paquete"]], ["2026-12-23"])       # una sola fila, la última

    def test_no_llega_de_otro_sitio(self):
        otra = documento()
        falsa = otra[:-6] + ("AAAAAA" if otra[-6:] != "AAAAAA" else "BBBBBB")
        for t in (falsa, "", "a.b.c", None, documento(alg="none"), documento(kid="k2"), documento(repository="otra/cosa"), documento(ref="refs/heads/otra"),
                  documento(aud="otro"), documento(iss="https://example.com"), documento(exp=time.time() - 1)):
            with self.assertRaises(IQ.Error) as e:
                IQ.recibir(t, PAQUETE, self.c, self.bd, comprobar)
            self.assertEqual(e.exception.estado, 401)
        self.assertEqual(self.bd.t["iq_paquete"], [])

    def test_un_paquete_cojo_no_pisa_al_bueno(self):
        for p in (dict(PAQUETE, indicadores=[]), dict(PAQUETE, version=2), dict(PAQUETE, dia="ayer"), []):
            with self.assertRaises(IQ.Error) as e:
                IQ.recibir(documento(), p, self.c, self.bd, comprobar)
            self.assertEqual(e.exception.estado, 400)

    def test_el_laboratorio_no_sale(self):
        self.assertEqual([m["id"] for m in IQ.para_suscriptor(PAQUETE)["modelos"]], ["a"])

    def test_para_quien_es_solo_si_esta_encendido(self):
        p = dict(PAQUETE, concursos=[{"titulo": "Ruta escolar", "para_quien": ["Quien tenga dos autocares"], "parecidos": {"frase": "6 de 10"}}])
        self.assertEqual(IQ.para_suscriptor(p, conf(para_quien=False))["concursos"], [{"titulo": "Ruta escolar"}])
        self.assertEqual(IQ.para_suscriptor(p, conf(para_quien=True))["concursos"], p["concursos"])
        self.assertIs(IQ.config()["para_quien"], True)  # sí de Rainer, 24-12-2026


OFERTA = {"titulo": "Rutas escolares <de prueba>", "organo": "Consejería", "segmento": "escolar", "comunidad": "Andalucía", "cierre": "2099-01-15", "url": "https://ejemplo.es/1", "importe": 90000,
          "necesita": {"sector": "autobus", "actividad": "escolar", "capacidad": {"min": 2, "max": 4, "de": "anuncio"}, "provincias": ["Granada"], "provincia_segura": True, "toda_espana": False, "vecinas": ["Almería"], "lotes": 1, "marco": False}}


class ParaTi(unittest.TestCase):
    def setUp(self):
        IQ._ORIGEN.clear()
        self.bd, self.buzon, self.c = Base(), Buzon(), conf(para_ti=True, para_ti_correo=True)
        self.bd.t["iq_paquete"] = [{"id": 1, "datos": {"dia": "2026-12-28", "concursos": [OFERTA], "modelos": []}}]
        self.paquete, IQ.paquete = IQ.paquete, lambda bd=None: self.bd.t["iq_paquete"][0]["datos"]
        self.s = self.entra()

    def tearDown(self):
        IQ.paquete = self.paquete

    def entra(self, **cambios):
        IQ.alta(formulario(**dict({"novedades": True}, **cambios)), "10.0.0.1", self.c, self.bd, self.buzon)
        s = IQ.usar_enlace(self.buzon.enlace(), "una frase bien larga", self.bd)[0]
        self.buzon.cartas.clear()
        return s

    def test_apagado_no_viaja(self):
        q = IQ.para_suscriptor(IQ.paquete(), conf(para_ti=False), self.s)
        self.assertNotIn("para_ti", q)
        self.assertNotIn("necesita", json.dumps(q))
        self.assertEqual(IQ.avisar(conf(para_ti=True, para_ti_correo=False), self.bd, self.buzon)["nota"], "apagado")
        self.assertEqual(self.buzon.cartas, [])

    def test_encendido_lo_suyo_y_solo_a_quien_se_presenta(self):
        q = IQ.para_suscriptor(IQ.paquete(), self.c, self.s)
        self.assertEqual([o["encaje"]["veredicto"] for o in q["para_ti"]], ["para_ti"])
        self.assertNotIn("necesita", json.dumps(q))
        self.assertNotIn("para_ti", IQ.para_suscriptor(IQ.paquete(), self.c, dict(self.s, tipo_empresa="administracion")))

    def test_perfil(self):
        d = {"segmentos": ["escolar"], "flota": "1-5", "trabaja_en": ["Almería", "Granada", "Marte"], "adaptados": "", "ute": "si", "novedades": False}
        IQ.guardar_perfil(self.s, d, self.c, self.bd)
        s = self.bd.t["iq_suscriptores"][0]
        self.assertEqual((s["segmentos"], s["flota"], s["trabaja_en"], s["adaptados"], s["ute"]), (["escolar"], "1-5", ["Almería"], None, True))
        self.assertFalse(IQ.mis_datos(s, self.bd)["novedades"])
        with self.assertRaises(IQ.Error):
            IQ.guardar_perfil(self.s, dict(d, segmentos=[]), self.c, self.bd)

    def test_avisa_una_vez_y_se_quita_desde_el_correo(self):
        self.assertEqual(IQ.avisar(self.c, self.bd, self.buzon)["correos"], 1)
        asunto, cuerpo, para = self.buzon.cartas[0]
        self.assertEqual((asunto, para), ("Una oportunidad nueva para tu empresa", ["persona@example.com"]))
        self.assertIn("&lt;de prueba&gt;", cuerpo)
        self.assertEqual(IQ.avisar(self.c, self.bd, self.buzon)["correos"], 0)
        IQ.sin_avisos(re.search(r'#sinavisos=([^"]+)"', cuerpo).group(1), self.c, self.bd)
        self.bd.t["iq_avisos"].clear()
        self.assertEqual(IQ.avisar(self.c, self.bd, self.buzon)["correos"], 0)

    def test_premium_recibe_valoracion_y_propuesta(self):
        demanda = dict(OFERTA, url="https://ejemplo.es/2?a=1&b=2", necesita=dict(OFERTA["necesita"], actividad="demanda", a_demanda=True, provincias=["Lugo"], vecinas=[]))
        self.bd.t["iq_paquete"][0]["datos"]["concursos"].append(demanda)
        s = self.bd.t["iq_suscriptores"][0]
        self.assertNotIn("propuesta", json.dumps(IQ.para_suscriptor(IQ.paquete(), self.c, s)))
        s["premium"] = {"perfil": {"actividades": ["sistemas_demanda"], "provincias": ["Granada"], "toda_espana": True}}
        q = IQ.para_suscriptor(IQ.paquete(), self.c, s)["para_ti"]
        self.assertEqual([(o["encaje"]["veredicto"], len(o["propuesta"])) for o in q], [("ute", 4)])
        self.assertIn("u=https%3A%2F%2Fejemplo.es%2F2%3Fa%3D1%26b%3D2&de=moticias", q[0]["borrador"])
        self.assertNotIn("necesita", json.dumps(q))
        self.assertEqual(IQ.avisar(self.c, self.bd, self.buzon)["correos"], 1)
        self.assertIn("Antes de decidir", self.buzon.cartas[0][1])
        self.assertIn("Pedir el borrador", self.buzon.cartas[0][1])

    def test_nadie_se_hace_premium_desde_fuera(self):
        IQ.guardar_perfil(self.s, {"segmentos": ["escolar"], "flota": "1-5", "premium": {"perfil": {}}}, self.c, self.bd)
        self.assertFalse(self.bd.t["iq_suscriptores"][0].get("premium"))

    def test_correo_en_pruebas_solo_al_equipo(self):
        c = conf(para_ti=True, para_ti_correo="prueba")
        self.assertEqual(IQ.avisar(c, self.bd, self.buzon)["correos"], 0)
        self.bd.t["iq_suscriptores"][0]["origen"] = "prueba"
        self.assertEqual(IQ.avisar(c, self.bd, self.buzon)["correos"], 1)

    def test_sin_permiso_o_con_el_correo_caido(self):
        self.assertEqual(IQ.avisar(self.c, self.bd, lambda *a: (False, "caído")), {"ok": True, "correos": 0, "fallos": 1})
        self.assertEqual(self.bd.t["iq_avisos"], [])
        IQ._apunta_avisos(self.s["id"], False, self.c, self.bd)
        self.assertEqual(IQ.avisar(self.c, self.bd, self.buzon)["correos"], 0)


class LecturaDelDia(unittest.TestCase):
    """Si la lectura diaria no llega, se sabe esa misma tarde."""
    def test_avisa_a_partir_de_las_cinco(self):
        bd = Base()
        bd.insertar("iq_paquete", [{"id": 1, "dia": "2027-01-14", "paquete": {"dia": "2027-01-14"}}])
        tarde = lambda dia, hora: IQ.atrasada(datetime.datetime(2027, 1, dia, hora, 5), bd)
        self.assertIsNone(tarde(14, 18))
        self.assertIsNone(tarde(15, 16))
        self.assertIn("2027-01-14", tarde(15, 17))


class Textos(unittest.TestCase):
    def test_el_recuadro_dice_lo_que_pidio(self):
        r = IQ.config()["recuadro"]
        self.assertEqual((r["titulo"], r["marca"], r["ritmo"], r["boton"], r["nota"]),
                         ("Transport IQ", "by movo", "Actualización diaria", "¡Suscríbete!", "Prueba gratuita sin necesidad de tarjeta"))
        self.assertEqual(r["temas"], ["Licitaciones", "Nuevas regulaciones", "Informes", "Datos"])

    def test_la_prueba_es_gratis_y_se_dice(self):
        self.assertIn("gratuita y sin tarjeta solo mientras dure la prueba", IQ.config()["aviso_prueba"])


class Pagina(unittest.TestCase):
    MUESTRA = {"dia": "2026-12-22", "indicadores": 29, "concursos": 68, "normas": 38, "cifras": [
        {"id": "gasoleo", "nombre": "Gasóleo", "unidad": "€/litro", "decimales": 3, "valor": 1.66, "variacion": 16.8, "variacion_en": "%",
         "fecha": "2026-12-14", "fuente": "Comisión Europea <prueba>"}]}

    def test_apagada_no_llama_a_ghost(self):
        self.assertEqual(GQ.al_dia("https://x", "a:b", dict(IQ.config(), activo=False)), {"ok": True, "apagada": True})

    def test_dice_que_es_y_lleva_al_alta(self):
        pag = GQ.construir(self.MUESTRA)
        h = pag["html"]
        self.assertTrue(40 <= len(GQ.RESPUESTA.split()) <= 60, "la respuesta directa va de 40 a 60 palabras")
        self.assertIn('href="https://app.moticias.com/suscriptores/?de=pagina#puerta"', h)
        self.assertIn(IQ.config()["aviso_prueba"], h)
        self.assertIn("1,660 €/litro", h)
        self.assertIn("Comisión Europea &lt;prueba&gt;", h)
        self.assertLessEqual(len(pag["custom_excerpt"]), 300)
        self.assertLessEqual(len(pag["meta_description"]), 155)
        for x in re.findall(r"<script type=.application/ld\+json.>(.*?)</script>", pag["codeinjection_head"]):
            json.loads(x)

    def test_se_rehace_solo_si_cambia_la_lectura(self):
        h = GQ.construir(self.MUESTRA)["_huella"]
        self.assertEqual(h, GQ.construir(self.MUESTRA)["_huella"])
        self.assertNotEqual(h, GQ.construir(dict(self.MUESTRA, concursos=69))["_huella"])

    def test_numeros_como_en_espana(self):
        self.assertEqual((GQ.numero(20045), GQ.numero(1.66, 3), GQ.numero(-8.94, 1)), ("20.045", "1,660", "-8,9"))


class Privacidad(unittest.TestCase):
    """El texto de Transport IQ sale con la sección, no antes: la política publicada no cambia mientras esté apagada."""
    def construir(self, activo):
        v = copy.deepcopy(LG.vertical())
        v["transport_iq"].update(activo=activo, version="2027-01-15")
        p = next(x for x in v["paginas_legales"]["paginas"] if x["slug"] == "privacidad")
        return LG.construir(p, v["paginas_legales"], v)["html"]

    def test_apagado_no_sale(self):
        h = self.construir(False)
        self.assertNotIn("Transport IQ", h)
        self.assertNotIn("<!-- si", h)
        self.assertNotIn("15 de enero de 2027", h)

    def test_encendido_dice_que_se_guarda(self):
        h = self.construir(True)
        for x in ("Si te suscribes a Transport IQ", "NIF", "30 días", "15 de enero de 2027"):
            self.assertIn(x, h)
        self.assertNotIn("<!-- si", h)
        self.assertNotIn("<!-- fin", h)


if __name__ == "__main__":
    unittest.main()

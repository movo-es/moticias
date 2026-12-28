"""Envíos de prensa a mano, direcciones devueltas y respuestas del buzón (cambio `envios-de-prensa-a-mano`). Sin red y con datos
inventados: ni Brevo ni el buzón se tocan.  python3 -I tests/test_envios_prensa.py"""
import copy, json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "src")]
import prensa as PR, prensa_buzon as PB, prensa_cliente as PC, prensa_valor as PV  # noqa: E402


class BDFalsa:
    class ErrorBD(Exception):
        pass

    def __init__(self):
        self.t, self.n = {}, 100

    def _ok(self, f, k, cond):
        if k == "or":
            return any(self._ok(f, *(lambda c: (c[0], c[1] + "." + c[2].strip('"')))(x.split(".", 2))) for x in cond.strip("()").split(","))
        x, (op, _, v) = f.get(k), cond.partition(".")
        s = "" if x is None else str(x)
        if cond == "not.is.null":
            return x is not None
        if op == "ilike":
            v = v.lower()
            return x is not None and (v.strip("*") in s.lower() if v.endswith("*") else s.lower().endswith(v.strip("*")) if v.startswith("*") else s.lower() == v)
        return {"eq": s == v, "neq": s != v, "is": x is None, "in": s in v.strip("()").replace('"', "").split(","), "gte": x is not None and s >= v}[op]

    def leer(self, tabla, **p):
        out = [copy.deepcopy(f) for f in self.t.get(tabla, []) if all(self._ok(f, k, v) for k, v in p.items() if k not in ("select", "order", "limit"))]
        for f in out:
            if tabla == "prensa_destinatarios":
                f["prensa_envios"] = next(({"asunto": e["asunto"], "tipo": e["tipo"]} for e in self.t["prensa_envios"] if e["id"] == f["envio_id"]), None)
        if str(p.get("order", "")).startswith("id.desc"):
            out.reverse()
        return out[:int(p.get("limit", 10000))]

    def insertar(self, tabla, filas):
        out = []
        for f in filas if isinstance(filas, list) else [filas]:
            self.n += 1
            f = dict({"id": "u%d" % self.n if tabla == "crm_personas" else self.n}, **f)
            if tabla == "prensa_envios":
                f = dict({"estado": "borrador"}, **f)
            if tabla == "prensa_destinatarios":
                f = dict({"estado": "pendiente", "quitado_at": None, "persona_id": None, "cuenta_id": None}, **f)
            self.t.setdefault(tabla, []).append(f)
            out.append(copy.deepcopy(f))
        return out

    def actualizar(self, tabla, filtro, c):
        out = [f for f in self.t.get(tabla, []) if all(self._ok(f, k, v) for k, v in filtro.items())]
        for f in out:
            f.update(c)
        return copy.deepcopy(out)

    def configurada(self):
        return True

    def registrar(self, *a, **k):
        pass

    def rpc(self, *a, **k):
        pass


class Caso(unittest.TestCase):
    def setUp(self):
        self.bd = b = BDFalsa()
        for m in (PR, PB, PV, PC):
            m.BD = b
        self.bd_real, sys.modules["bd"] = sys.modules["bd"], b  # prensa_valor la importa al leer
        self.recalcular, PR.recalcular = PR.recalcular, lambda: None
        self.brevo, PR._brevo = PR._brevo, self.falso_brevo
        self.enviados, self.eventos = [], []
        os.environ["GESTOR_SECRETO"] = os.environ.get("GESTOR_SECRETO") or "prueba"
        b.t.update(prensa_envios=[{"id": 1, "tipo": "nota_de_prensa", "estado": "borrador", "asunto": "Nueva línea de autobús", "cuerpo_md": "Hola", "brevo_ref": None}],
                   medios_hoy=[{"id": "m1", "nombre": "Diario Uno", "correo_notas": "notas@uno.example", "correo_redaccion": None, "archivada_at": None, "acepta_notas": True},
                               {"id": "m2", "nombre": "Radio Dos", "correo_notas": "avisos@dos.example", "correo_redaccion": None, "archivada_at": None, "acepta_notas": True}],
                   periodistas_hoy=[{"id": "p1", "cuenta_id": "m1", "nombre": "Ana Prueba", "correo": "ana@uno.example", "archivada_at": None, "no_contactar_at": None},
                                    {"id": "p2", "cuenta_id": "m2", "nombre": "Leo Prueba", "correo": "leo@dos.example", "archivada_at": None, "no_contactar_at": "2026-01-01"}],
                   crm_personas=[{"id": "p1", "correo": "ana@uno.example", "no_contactar_at": None}, {"id": "p2", "correo": "leo@dos.example", "no_contactar_at": "2026-01-01"}])
        b.insertar("prensa_destinatarios", [{"id": 11, "envio_id": 1, "persona_id": "p1", "cuenta_id": "m1", "correo": "ana@uno.example"},
                                            {"id": 12, "envio_id": 1, "cuenta_id": "m2", "correo": "avisos@dos.example"}])

    def tearDown(self):
        sys.modules["bd"] = self.bd_real
        PR.recalcular, PR._brevo = self.recalcular, self.brevo

    def falso_brevo(self, metodo, ruta, cuerpo=None):
        if ruta == "/smtp/email":
            self.enviados.append(cuerpo["to"][0]["email"])
            self.ultimo = cuerpo
            return {"messageId": "<m%d@brevo.example>" % len(self.enviados)}
        return {"events": self.eventos}

    def d(self, i):
        return next(x for x in self.bd.t["prensa_destinatarios"] if x["id"] == i)

    def enviar(self, n=None):
        return PR.enviar("jefe", 1, "https://x.example", n)


class Lista(Caso):
    def test_quitar_no_borra_y_no_recibe(self):
        self.assertEqual(PR.quitar("ed", 1, [12]), 1)
        self.assertEqual(self.d(12)["quitado_por"], "ed")
        self.assertEqual(PR.envio(1)["estados"], {"pendiente": 1, "quitado": 1})
        with self.assertRaisesRegex(ValueError, "ha cambiado"):
            self.enviar(2)
        self.assertEqual(self.enviados, [])
        self.enviar(1)
        self.assertEqual(self.enviados, ["ana@uno.example"])
        self.assertEqual({a["cuenta_id"] for a in self.bd.t["crm_actividades"]}, {"m1"})
        with self.assertRaises(ValueError):
            PR.quitar("ed", 1, [12], False)  # ya enviado

    def test_devolver_y_lista_vacia(self):
        PR.quitar("ed", 1, [11, 12])
        with self.assertRaisesRegex(ValueError, "no queda nadie"):
            self.enviar()
        PR.quitar("ed", 1, [11], False)
        self.enviar(1)
        self.assertEqual(self.enviados, ["ana@uno.example"])

    def test_anadir(self):
        with self.assertRaisesRegex(ValueError, "ya está"):
            PR.anadir("ed", 1, {"correo": "ANA@uno.example"})
        with self.assertRaisesRegex(ValueError, "No contactar"):
            PR.anadir("ed", 1, {"correo": "leo@dos.example"})
        with self.assertRaisesRegex(ValueError, "No contactar"):  # tampoco como «prueba»
            PR.anadir("ed", 1, {"correo": "leo@dos.example", "prueba": True})
        for malo in ("", "a b@c.es", "a@c", "a@c.es,b@c.es", 'a"@c.es'):
            with self.assertRaisesRegex(ValueError, "válido"):
                PR.anadir("ed", 1, {"correo": malo})
        i = PR.anadir("ed", 1, {"correo": "notas@uno.example"})
        self.assertEqual((self.d(i)["cuenta_id"], self.d(i)["persona_id"], self.d(i)["anadido_por"]), ("m1", None, "ed"))
        PR.quitar("ed", 1, [12])
        self.assertEqual(PR.anadir("ed", 1, {"correo": "avisos@dos.example"}), 12)
        self.assertIsNone(self.d(12)["quitado_at"])

    def test_correo_nuevo_pide_medio_y_fuente(self):
        with self.assertRaisesRegex(ValueError, "medio"):
            PR.anadir("ed", 1, {"correo": "eva@uno.example"})
        with self.assertRaisesRegex(ValueError, "enlace"):
            PR.anadir("ed", 1, {"correo": "eva@uno.example", "cuenta_id": "m1"})
        i = PR.anadir("ed", 1, {"correo": "eva@uno.example", "cuenta_id": "m1", "fuente": "https://uno.example/equipo"})
        self.assertTrue(self.d(i)["persona_id"])
        self.assertEqual(self.bd.t["periodistas"][0]["fuentes"], ["https://uno.example/equipo"])

    def test_prueba_no_entra_en_la_base(self):
        i = PR.anadir("ed", 1, {"correo": "yo@casa.example", "prueba": True})
        self.assertIsNone(self.d(i)["persona_id"])
        self.assertNotIn("periodistas", self.bd.t)

    def test_buscar(self):
        r = {c["correo"]: c for c in PR.buscar_destinatarios("dos")["candidatos"]}
        self.assertIn("No contactar", r["leo@dos.example"]["no"])
        self.assertIsNone(r["avisos@dos.example"]["no"])
        self.assertEqual(r["avisos@dos.example"]["medio"], "Radio Dos")
        self.assertEqual(PR.buscar_destinatarios("x")["candidatos"], [])
        self.assertEqual([c["correo"] for c in PR.buscar_destinatarios("Ana Pru")["candidatos"]], ["ana@uno.example"])


class Devueltas(Caso):
    def ev(self, tipo, correo="avisos@dos.example", date="2026-12-28T10:00:00.000+01:00"):
        self.eventos = [{"event": tipo, "email": correo, "date": date, "reason": "550 no such user"}]
        return PR.sincronizar(1)

    def setUp(self):
        super().setUp()
        self.enviar()

    def test_se_aparta_solo_si_no_existe(self):
        self.ev("softBounces")
        self.assertEqual(PR.devueltas(), [])
        self.assertEqual(self.ev("hardBounces")["devueltas"], 1)
        self.assertEqual(self.ev("hardBounces")["devueltas"], 0)
        self.assertIn("no existe", PR.apartadas()["avisos@dos.example"])
        self.bd.insertar("prensa_envios", {"id": 2, "tipo": "noticia", "estado": "borrador", "asunto": "Otra", "cuerpo_md": "x"})
        with self.assertRaisesRegex(ValueError, "no existe"):
            PR.anadir("ed", 2, {"correo": "avisos@dos.example"})
        # y un borrador que ya la llevaba no se la manda
        self.bd.insertar("prensa_destinatarios", [{"id": 21, "envio_id": 2, "correo": "avisos@dos.example"}, {"id": 22, "envio_id": 2, "correo": "ana@uno.example"}])
        self.enviados = []
        PR.enviar("jefe", 2, "https://x.example", 2)
        self.assertEqual(self.enviados, ["ana@uno.example"])
        self.assertEqual(self.d(21)["quitado_por"], "sistema")

    def test_fuera_de_la_seleccion_por_valor(self):
        self.ev("hardBounces")
        medios, per, _ = PV.cargar()
        self.assertIsNone(next(m for m in medios if m["id"] == "m2")["correo_notas"])
        self.assertEqual(next(m for m in medios if m["id"] == "m1")["correo_notas"], "notas@uno.example")

    def test_recuperar(self):
        self.ev("hardBounces")
        PR.recuperar_devuelta("jefe", "Avisos@dos.example")
        self.assertNotIn("avisos@dos.example", PR.apartadas())
        self.assertEqual(self.ev("hardBounces")["devueltas"], 0)  # el mismo evento de antes no la vuelve a apartar
        self.assertEqual(self.ev("hardBounces", date="2099-01-01T10:00:00Z")["devueltas"], 1)
        with self.assertRaises(ValueError):
            PR.recuperar_devuelta("jefe", "nadie@x.example")

    def test_baja_de_un_buzon_se_recuerda(self):
        self.ev("unsubscribed")
        self.assertIn("baja", PR.apartadas()["avisos@dos.example"])


def msg(uid, de, asunto, ref=None, nombre=None):
    return {"uid": uid, "from": {"address": de, "name": nombre}, "subject": asunto, "inReplyTo": ref, "messageId": "<r%d@x>" % uid, "date": "2026-12-28T12:00:00Z"}


class Buzon(Caso):
    def setUp(self):
        super().setUp()
        self.enviar()
        os.environ["PRENSA_BUZON_LLAVE"] = "llave"
        self.correo, self.pedidos, self.get, PB._get = [msg(5, "viejo@x.example", "Antiguo")], [], PB._get, self.falso
        PB.pasar()  # la primera solo fija el punto de partida

    def tearDown(self):
        PB._get = self.get
        os.environ.pop("PRENSA_BUZON_LLAVE", None)
        super().tearDown()

    def falso(self, ruta):
        self.pedidos.append(ruta)
        if ruta == "/me":
            return {"data": {"mailboxes": [{"resourceId": "AC1", "address": "redaccion@moticias.com"}]}}
        if ruta.endswith("/text"):
            return {"data": {"text": "Lo publicamos mañana.\n\nEl lun, 28 dic 2026 a las 10:00, MOTICIAS escribió:\n> Hola"}}
        return {"data": sorted(self.correo, key=lambda m: -m["uid"]), "pagination": {"totalPages": 1}}

    def test_primera_no_importa_y_guarda_punto(self):
        self.assertEqual(self.bd.t["prensa_buzon"][0]["ultimo_uid"], 5)
        self.assertNotIn("prensa_respuestas", self.bd.t)

    def test_respuestas(self):
        self.correo += [msg(6, "ana@uno.example", "Re: Nueva línea de autobús", "<m1@brevo.example>", "Ana"),
                        msg(7, "director@dos.example", "RE: Nueva linea de autobús"),
                        msg(8, "director@dos.example", "Factura de diciembre"),
                        msg(9, "vecino@gmail.com", "Re: Nueva línea de autobús")]
        self.assertEqual(PB.pasar()["nuevas"], 2)
        r = self.bd.t["prensa_respuestas"]
        self.assertEqual([(x["correo"], x["cuenta_id"], x["extracto"]) for x in r],
                         [("ana@uno.example", "m1", "Lo publicamos mañana."), ("director@dos.example", "m2", "Lo publicamos mañana.")])
        self.assertEqual(self.d(11)["estado"], "respondido")
        self.assertEqual(len([a for a in self.bd.t["crm_actividades"] if a["tipo"] == "correo_entrante"]), 2)
        self.assertEqual(len([p for p in self.pedidos if p.endswith("/text")]), 2)  # de los demás no se abre ni el texto
        self.assertEqual(PB.pasar()["nuevas"], 0)
        self.assertEqual(self.bd.t["prensa_buzon"][0]["ultimo_uid"], 9)
        self.bd.t["prensa_buzon"][0]["ultimo_uid"] = 5  # si se repite la lectura, no se duplica
        self.assertEqual(PB.pasar()["nuevas"], 0)
        self.assertEqual(len(r), 2)
        PR.respuesta_vista("ed", r[0]["id"])
        self.assertEqual(len(PR.respuestas_sin_ver()), 1)

    def test_automatica_no_cuenta(self):
        self.correo.append(msg(6, "ana@uno.example", "Respuesta automática: Nueva línea de autobús", "<m1@brevo.example>"))
        self.assertEqual(PB.pasar()["nuevas"], 0)
        self.assertTrue(self.bd.t["prensa_respuestas"][0]["automatica"])
        self.assertEqual(self.d(11)["estado"], "enviado")

    def test_una_baja_sigue_siendo_baja(self):
        self.d(11)["estado"] = "baja"
        self.correo.append(msg(6, "ana@uno.example", "Re: x", "<m1@brevo.example>"))
        PB.pasar()
        self.assertEqual(self.d(11)["estado"], "baja")

    def test_fallo_se_dice_y_no_salta_correo(self):
        self.correo += [msg(6, "nadie@x.example", "a"), msg(7, "ana@uno.example", "Re: x", "<m1@brevo.example>")]
        bueno = PB._get

        def roto(ruta):
            if ruta.endswith("/text"):
                raise PB.ErrorBuzon("el buzón no contesta")
            return bueno(ruta)
        PB._get = roto
        self.assertIn("no contesta", PB.pasar()["error"])
        self.assertEqual((self.bd.t["prensa_buzon"][0]["ultimo_uid"], PB.estado()["error"]), (6, "el buzón no contesta"))
        PB._get = bueno
        self.assertEqual(PB.pasar()["nuevas"], 1)
        self.assertIsNone(PB.estado()["error"])

    def test_sin_llave(self):
        os.environ.pop("PRENSA_BUZON_LLAVE")
        self.assertEqual(PB.pasar(), {"conectado": False, "nuevas": 0})

    def test_solo_lee(self):
        with open(os.path.join(ROOT, "src", "prensa_buzon.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertEqual(src.count("Request("), 1)
        self.assertNotRegex(src, r"method=|data=")


class NotaDeCliente(Caso):
    def setUp(self):
        super().setUp()
        self.bd.t["prensa_notas"] = [{"id": "2026-12-28-prueba", "cuenta_id": "c1", "titulo": "Autocares Prueba abre una línea de autobús entre Granada y Guadix",
                                      "nota": {"subtitulo": "Empieza el 12 de enero", "organizacion": "Autocares Prueba, S.L.", "web": "",
                                               "cuerpo": "La empresa abre una línea con 6 salidas diarias.\n\nLa inversión es de 1,2 millones de euros."},
                                      "plan": "difusion", "asesor": {"puntuacion": 81}, "estado": "recibida", "recibida_at": "2026-12-28T20:00:00", "envio_id": None, "grupo": False}]

    def preparar(self, correo="yo@casa.example", direccion="prensa.autocaresprueba@amarantia.net", **d):
        return PC.preparar_prueba("jefe", "2026-12-28-prueba", dict({"canal": "amarantia", "correo": correo, "nombre": "Autocares Prueba", "direccion": direccion}, **d))

    def encargo(self, **d):
        return PC.preparar_prueba("jefe", "2026-12-28-prueba", dict({"canal": "moticias", "correo": "yo@casa.example", "nombre": "Autocares Prueba", "datos": "autocaresprueba.example · 600 000 000"}, **d))

    def test_encargo_de_moticias(self):
        eid = self.encargo()
        self.assertTrue(PR.envio(eid)["en_pruebas"])
        PR.enviar("jefe", eid, "https://x.example", 1)
        c = self.ultimo
        self.assertEqual(c["sender"], {"name": "MOTICIAS · Agencia de noticias de movilidad y transporte", "email": "redaccion@moticias.com"})
        self.assertEqual(c["replyTo"], {"email": "redaccion@moticias.com", "name": "MOTICIAS · envío %s" % eid})
        for t in ("por encargo de Autocares Prueba", "responsable de la información", "autocaresprueba.example · 600 000 000", "Referencia: envío %s" % eid, "dese de baja"):
            self.assertIn(t, c["htmlContent"])
        self.assertNotIn("amarantia", json.dumps(c).lower())

    def test_respuestas_donde_diga_el_cliente(self):
        for f in (self.encargo, self.preparar):
            PR.enviar("jefe", f(responder_a="Prensa@Cliente.example"), "https://x.example", 1)
            self.assertEqual(self.ultimo["replyTo"], {"email": "prensa@cliente.example", "name": "Autocares Prueba"})
        with self.assertRaisesRegex(ValueError, "correo"):
            self.encargo(responder_a="no es un correo")

    def test_encargo_sin_datos_o_a_un_medio_no_sale(self):
        with self.assertRaisesRegex(ValueError, "datos del cliente"):
            self.encargo(datos=" ")
        eid = self.encargo()
        with self.assertRaisesRegex(ValueError, "en pruebas"):
            PR.anadir("jefe", eid, {"correo": "ana@uno.example"})
        self.bd.insertar("prensa_destinatarios", {"persona_id": "p1", "cuenta_id": "m1", "correo": "ana@uno.example", "envio_id": eid})
        with self.assertRaisesRegex(ValueError, "No se ha enviado nada"):
            PR.enviar("jefe", eid, "https://x.example")
        self.assertEqual(self.enviados, [])

    def test_direccion_propuesta(self):
        for org, esperado in (("Autocares Prueba, S.L.", "prensa.autocaresprueba@amarantia.net"), ("Ñandú Movilidad SAU", "prensa.nandumovilidad@amarantia.net"),
                              ("Sala Bus S. A.", "prensa.salabus@amarantia.net"), ("", "prensa.nota@amarantia.net")):
            self.assertEqual(PC.propuesta("c9", org)["correo"], esperado)
        self.preparar(direccion="prensa.ap@amarantia.net")
        self.assertEqual(PC.propuesta("c1", "Autocares Prueba")["correo"], "prensa.ap@amarantia.net")

    def test_prueba_sale_del_cliente_y_no_nombra_moticias(self):
        eid = self.preparar()
        self.assertEqual(self.enviados, [])
        self.assertIsNone(self.bd.t["prensa_notas"][0]["envio_id"])
        self.assertTrue(PR.envio(eid)["en_pruebas"])
        PR.enviar("jefe", eid, "https://x.example", 1)
        self.assertEqual(self.enviados, ["yo@casa.example"])
        c = self.ultimo
        self.assertEqual(c["sender"], {"name": "Autocares Prueba", "email": "prensa.autocaresprueba@amarantia.net"})
        self.assertEqual(c["replyTo"], {"email": "redaccion@moticias.com", "name": "Autocares Prueba · envío %s" % eid})
        self.assertNotIn("MOTICIAS", c["htmlContent"] + c["subject"])
        self.assertIn("1,2 millones", c["htmlContent"])
        self.assertIn("dese de baja", c["htmlContent"])

    def test_en_pruebas_no_sale_a_ningun_medio(self):
        eid = self.preparar()
        for d in ({"correo": "ana@uno.example"}, {"correo": "avisos@dos.example", "prueba": True}):
            with self.assertRaisesRegex(ValueError, "en pruebas"):
                PR.anadir("jefe", eid, d)
        with self.assertRaisesRegex(ValueError, "base de prensa"):
            self.preparar("ana@uno.example")
        for x in ({"persona_id": "p1", "cuenta_id": "m1", "correo": "ana@uno.example"}, {"correo": "avisos@dos.example"}):  # aunque se cuele en la base
            f = self.bd.insertar("prensa_destinatarios", dict(x, envio_id=eid))[0]
            with self.assertRaisesRegex(ValueError, "No se ha enviado nada"):
                PR.enviar("jefe", eid, "https://x.example")
            self.bd.t["prensa_destinatarios"] = [y for y in self.bd.t["prensa_destinatarios"] if y["id"] != f["id"]]
        self.assertEqual(self.enviados, [])
        self.assertEqual(next(e for e in self.bd.t["prensa_envios"] if e["id"] == eid).get("estado", "borrador"), "borrador")

    def test_remitente_que_no_vale(self):
        self.preparar()
        for dire, dice in (("prensa.x@gmail.com", "autorizar"), ("hola@amarantia.net", "empieza por"), ("prensa@amarantia.net", "nombre del cliente"),
                           ("prensa.ñu@amarantia.net", "válida"), ("prensa.a b@amarantia.net", "válida")):
            with self.assertRaisesRegex(ValueError, dice):
                self.preparar(direccion=dire)
        with self.assertRaisesRegex(ValueError, "otro cliente"):
            PC.validar("c2", "Otro", "prensa.autocaresprueba@amarantia.net")

    def test_lo_de_moticias_sigue_igual(self):
        self.enviar()
        self.assertEqual(self.ultimo["sender"]["email"], "redaccion@moticias.com")
        self.assertNotIn("replyTo", self.ultimo)
        self.assertIn("Responsable: Avionline S.L. (MOTICIAS)", self.ultimo["htmlContent"])


if __name__ == "__main__":
    unittest.main()

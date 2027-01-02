"""Pruebas sin red del boletín de licitaciones (cambio OpenSpec `boletin-de-licitaciones`, 2-1-2027).

  python3 -I tests/test_boletin.py
"""
import datetime, json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "src"), os.path.join(ROOT, "tests")]
import test_iq as T  # noqa: E402
import boletin as B  # noqa: E402
import iq as IQ  # noqa: E402

HOY = datetime.date(2027, 1, 4)      # lunes
NECESITA = {"sector": "autobus", "actividad": "escolar", "capacidad": {"min": 2, "max": 4, "de": "anuncio"}, "provincias": ["Granada"], "provincia_segura": True, "toda_espana": False,
            "vecinas": ["Almería"], "lotes": 1, "marco": False}


def fila(n, necesita=None, **mas):
    return dict({"publicado": "2026-12-31", "visto": "2027-01-02", "cierre": "2027-01-20", "sector": "transporte", "grupo": "autobus", "segmento": "escolar", "nivel": "municipal", "comunidad": "Andalucía",
                 "provincia": "Granada", "titulo": "Transporte escolar %s" % n, "organo": "Ayuntamiento de prueba", "importe": 100000.0, "europea": False, "fuente": "x", "url": "https://ejemplo.es/%s?a=1&b=2" % n,
                 "necesita": dict(NECESITA, **(necesita or {}))}, **mas)


PLAN = fila("plan", {"sector": "consultoria", "actividad": "consultoria", "capacidad": None}, titulo="Plan de movilidad", sector="movilidad", grupo="planes", segmento="consultoria")
OTRO = {"sector": "otro", "actividad": "otros", "capacidad": None}
RECARGA = fila("recarga", OTRO, titulo="Puntos de recarga", sector="movilidad", grupo="recarga")
COMPRA = fila("compra", titulo="Suministro de un minibús eléctrico")
CORREO = fila("correo", OTRO, titulo="Servicio postal", sector="logistica", grupo="paqueteria", comunidad="", provincia="", importe=None)
PAQUETE = {"dia": "2027-01-04", "concursos": [], "modelos": [], "boletin": {
    "dia": "2027-01-04", "sectores": {"logistica": "Logística", "movilidad": "Movilidad", "transporte": "Transporte"}, "niveles": ["municipal"],
    "grupos": {"planes": "Planes", "recarga": "Recarga eléctrica", "autobus": "Autobús y autocar", "paqueteria": "Correo"}, "concursos": [PLAN, RECARGA, fila("a"), COMPRA, CORREO]}}
OPERADOR = {"tipo_empresa": "operador", "flota": "1-5", "provincia": "Granada", "trabaja_en": [], "segmentos": ["escolar"], "adaptados": None, "ute": True}


def titulos(l):
    return [o["titulo"] for o in l]


class Compone(unittest.TestCase):
    def b(self, s=OPERADOR, hoy="2027-01-04", p=PAQUETE, **k):
        return B.compone(p, s, hoy, **k)

    def test_lo_suyo_primero_y_valorado(self):
        b = self.b()
        self.assertEqual(titulos(b["suyas"]), ["Transporte escolar a"])
        self.assertEqual([x["t"] for x in b["suyas"][0]["valoracion"]], ["Qué es", "Qué piden", "Por qué podría encajarte", "Con quién podrías ir"])
        self.assertEqual(titulos(b["concursos"]), titulos(PAQUETE["boletin"]["concursos"]), "el orden que llega no se toca")

    def test_cada_empresa_lo_suyo(self):
        for tipo, van in (("consultoria", ["Plan de movilidad"]), ("proveedor", ["Puntos de recarga"]), ("fabricante", ["Suministro de un minibús eléctrico"])):
            self.assertEqual(titulos(self.b({"tipo_empresa": tipo, "provincia": "Granada"})["suyas"]), van, tipo)
        self.assertIsNone(self.b({"tipo_empresa": "administracion"})["suyas"])

    def test_borrador_solo_a_premium_y_ficha_solo_en_casa(self):
        self.assertNotIn("movo.es", json.dumps(self.b()))
        q = self.b(dict(OPERADOR, premium={"desde": "2027-01-01"}))
        self.assertIn("licitacion?u=https%3A%2F%2Fejemplo.es%2Fa%3Fa%3D1%26b%3D2&de=moticias", q["suyas"][0]["borrador"])
        self.assertNotIn("consola", json.dumps(q))
        self.assertIn("consola?v=ofertas&u=https%3A%2F%2F", self.b(casa={"actividades": ["consultoria"], "provincias": ["Granada"]})["casa"][0]["ficha"])

    def test_nunca_viaja_lo_interno(self):
        b = json.dumps(self.b())
        for x in ("necesita", "encaje", "para_quien", "parecidos"):
            self.assertNotIn('"%s"' % x, b)

    def test_con_quien_ir(self):
        grande = dict(PAQUETE, boletin=dict(PAQUETE["boletin"], concursos=[fila("g", {"capacidad": {"min": 9, "max": 12, "de": "anuncio"}, "adaptados": True})]))
        x = self.b(p=grande)["suyas"][0]
        self.assertEqual(x["veredicto"], "ute")
        self.assertIn("Otro operador que sume al menos", x["valoracion"][3]["l"][0])
        self.assertIn("adaptados", " ".join(x["valoracion"][3]["l"]))

    def test_lo_cerrado_no_sale_y_sin_lectura_no_hay_boletin(self):
        self.assertEqual(self.b(hoy="2027-01-21")["concursos"], [])
        self.assertIsNone(self.b(p={"dia": "x"}))


class PorDentro(unittest.TestCase):
    def setUp(self):
        IQ._ORIGEN.clear()
        self.bd, self.buzon = T.Base(), T.Buzon()
        self.paquete, IQ.paquete = IQ.paquete, lambda bd=None: PAQUETE
        self.ahora, IQ.ahora = IQ.ahora, lambda: datetime.datetime(2027, 1, 4, 9, 22, tzinfo=datetime.timezone.utc)
        self.c = T.conf(boletin=True, boletin_correo=True)
        IQ.alta(T.formulario(novedades=True), "10.0.0.1", self.c, self.bd, self.buzon)
        self.s = IQ.usar_enlace(self.buzon.enlace(), "una frase bien larga", self.bd)[0]
        self.buzon.cartas.clear()

    def tearDown(self):
        IQ.paquete, IQ.ahora = self.paquete, self.ahora

    def test_apagado_no_viaja_nada(self):
        q = IQ.para_suscriptor(PAQUETE, T.conf(boletin=False), self.s)
        self.assertNotIn("boletin", q)
        self.assertIn("boletin", IQ.para_suscriptor(PAQUETE, self.c, self.s))
        for c in (T.conf(boletin=False, boletin_correo=True), T.conf(boletin=True, boletin_correo=False)):
            self.assertEqual(IQ.enviar_boletin(c, self.bd, self.buzon, HOY)["nota"], "apagado")

    def test_correo_una_vez_por_semana_y_su_dia(self):
        self.assertEqual(IQ.enviar_boletin(self.c, self.bd, self.buzon, HOY + datetime.timedelta(1))["nota"], "hoy no toca")
        self.assertEqual(IQ.enviar_boletin(self.c, self.bd, self.buzon, HOY)["correos"], 1)
        asunto, cuerpo, _ = self.buzon.cartas[0]
        self.assertEqual(asunto, "Boletín de licitaciones: 5 nuevas")
        self.assertLess(cuerpo.index("Movilidad (2)"), cuerpo.index("Transporte (2)"))
        self.assertLess(cuerpo.index("Transporte (2)"), cuerpo.index("Logística (1)"))
        self.assertIn("#sinavisos=", cuerpo)
        self.assertEqual(IQ.enviar_boletin(self.c, self.bd, self.buzon, HOY)["correos"], 0)

    def test_en_pruebas_o_sin_permiso_no_sale(self):
        self.assertEqual(IQ.enviar_boletin(T.conf(boletin=True, boletin_correo="prueba"), self.bd, self.buzon, HOY)["correos"], 0)
        IQ._apunta_avisos(self.s["id"], False, self.c, self.bd)
        self.assertEqual(IQ.enviar_boletin(self.c, self.bd, self.buzon, HOY)["correos"], 0)

    def test_sin_novedades_no_se_escribe(self):
        self.assertEqual(IQ.enviar_boletin(self.c, self.bd, self.buzon, HOY + datetime.timedelta(14)), {"ok": True, "correos": 0, "fallos": 0})


if __name__ == "__main__":
    unittest.main()

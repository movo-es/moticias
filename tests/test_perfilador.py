"""Pruebas de src/perfilador.py. Los casos son los mismos en movo-es/movo (`tests/datos/perfilador-casos.json`). python3 -I tests/test_perfilador.py"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import perfilador as P  # noqa: E402


def lee(ruta):
    with open(os.path.join(ROOT, ruta), encoding="utf-8") as f:
        return json.load(f)


class Encaje(unittest.TestCase):
    def test_los_casos_comunes(self):
        for k in lee("tests/datos/perfilador-casos.json"):
            with self.subTest(k["caso"]):
                self.assertEqual(P.encaje(k["perfil"], k["oportunidad"]), k["encaje"])
                if k.get("como_ir"):
                    self.assertEqual(P.como_ir(dict(k["oportunidad"], encaje=k["encaje"], cierre="2027-01-20"), "2026-12-30"), k["como_ir"])

    def test_todas_las_provincias_del_alta_tienen_comunidad(self):
        f = lee("verticals/movilidad.json")["transport_iq"]["formulario"]
        self.assertEqual(set(f["provincias"]) - {"Fuera de España"}, set(P.COMUNIDAD))
        self.assertEqual({x["id"] for x in f["flota"]}, set(P.FLOTA))
        self.assertEqual({x["id"] for x in f["segmentos"]}, P.AUTOBUS)

    def test_no_todas_las_cuentas_se_presentan(self):
        self.assertIsNone(P.de_suscriptor({"tipo_empresa": "administracion"}))
        self.assertEqual(P.de_suscriptor({"tipo_empresa": "consultoria", "provincia": "Fuera de España"})["provincias"], [])


if __name__ == "__main__":
    unittest.main()

"""Pruebas sin red de «Contraseña» en el icono de la cuenta (cambio OpenSpec `cuenta-siempre-visible`, 6-12-2026).

  python3 -I tests/test_cuenta.py
"""
import os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import equipo as EQ  # noqa: E402


def persona(estado="activa"):
    p = {"id": "abc", "nombre": "Persona de prueba", "email": "p@example.com", "perfil": "editor", "estado": estado, "version": 3}
    p["sal"], p["huella"] = EQ.huella("frase larga de antes")
    return {"personas": [p]}, p


class MiClave(unittest.TestCase):
    def test_cambia_y_cierra_las_demas_sesiones(self):
        datos, p = persona()
        EQ.cambiar_clave(datos, "abc", "frase larga de antes", "otra frase bastante larga")
        self.assertTrue(EQ.comprobar(p, "otra frase bastante larga"))
        self.assertFalse(EQ.comprobar(p, "frase larga de antes"))
        self.assertEqual(p["version"], 4)
        self.assertEqual(p["historial"][-1]["accion"], "cambiar contraseña")

    def test_pide_la_actual(self):
        datos, p = persona()
        with self.assertRaises(ValueError):
            EQ.cambiar_clave(datos, "abc", "no es esta", "otra frase bastante larga")
        self.assertEqual(p["version"], 3)

    def test_minimo_diez(self):
        datos, _ = persona()
        with self.assertRaises(ValueError):
            EQ.cambiar_clave(datos, "abc", "frase larga de antes", "corta")

    def test_suspendida_no(self):
        datos, _ = persona("suspendida")
        with self.assertRaises(ValueError):
            EQ.cambiar_clave(datos, "abc", "frase larga de antes", "otra frase bastante larga")


if __name__ == "__main__":
    unittest.main()

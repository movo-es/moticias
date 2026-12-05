"""Pruebas sin red de la categoría común de cada papel (cambio OpenSpec `categorias-de-papeles`, 5-12-2026).

  python3 -I tests/test_papeles.py
"""
import os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import equipo as EQ  # noqa: E402

# Lo que dice la norma del centro (movo-es/centro, datos/papeles.json, versión 1.0.0) para MOTICIAS.
NORMA = {"superadmin": 1, "editor": 3, "comercial": 3, "oficina": 3}
# Los permisos de antes del cambio: la categoría no puede tocar ninguno.
PERMISOS = {
    "superadmin": ["piezas", "redaccion", "productos", "publicidad", "equipo", "suscriptores", "crm", "contratos", "proponer", "barrido", "restaurar"],
    "editor": ["proponer", "crm", "suscriptores", "barrido", "restaurar"],
    "comercial": ["proponer", "crm", "contratos", "suscriptores"],
    "oficina": ["proponer", "crm", "suscriptores", "notas_clientes"],
}


class Categorias(unittest.TestCase):
    def test_nueve_categorias(self):
        self.assertEqual(sorted(EQ.CATEGORIAS), list(range(9)))

    def test_cada_perfil_tiene_la_de_la_norma(self):
        self.assertEqual({k: v["categoria"] for k, v in EQ.PERFILES.items()}, NORMA)

    def test_no_cambia_permisos_ni_nombres(self):
        self.assertEqual({k: v["permisos"] for k, v in EQ.PERFILES.items()}, PERMISOS)
        self.assertEqual(EQ.PERFILES["superadmin"]["nombre"], "Superadministrador (editor jefe)")

    def test_publica_la_lleva(self):
        p = EQ.publica({"id": "x", "nombre": "N", "email": "n@example.com", "perfil": "comercial", "estado": "activa"})
        self.assertEqual(p["categoria"], {"id": 3, "nombre": "Equipo"})
        self.assertIsNone(EQ.categoria("inventado"))


if __name__ == "__main__":
    unittest.main()

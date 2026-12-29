"""Ninguna función del gestor se define dos veces: la segunda tapa a la primera sin avisar (29-12-2026: «Restaurar» y
«Publicar ahora» de La voz del editor fallaban porque dos funciones se llamaban igual y una daba texto y la otra, una fecha).

  python3 -I tests/test_gestor_nombres.py
"""
import ast, collections, glob, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "api"), os.path.join(ROOT, "src")]


class Nombres(unittest.TestCase):
    def test_sin_funciones_repetidas(self):
        for f in glob.glob(os.path.join(ROOT, "api", "*.py")) + glob.glob(os.path.join(ROOT, "src", "*.py")):
            with open(f, encoding="utf-8") as h:
                n = collections.Counter(x.name for x in ast.parse(h.read()).body if isinstance(x, (ast.FunctionDef, ast.ClassDef)))
            self.assertEqual([k for k, v in n.items() if v > 1], [], os.path.basename(f))

    def test_restaurar_ensena_su_lista(self):
        import gestor
        self.assertIsInstance(gestor._hoy_madrid(), str)   # se guarda en el JSON de la pieza al «Publicar ahora»
        r = gestor.restaurables("")
        self.assertTrue(r)
        self.assertLessEqual(len(r), 60)


if __name__ == "__main__":
    unittest.main()

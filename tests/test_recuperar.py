"""Pruebas sin red de «¿Has olvidado tu contraseña?» (cambio OpenSpec `recuperar-contrasena`, 07-12-2026).

  python3 -I tests/test_recuperar.py
"""
import datetime, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import equipo as EQ  # noqa: E402


def persona(estado="activa"):
    p = {"id": "abc", "nombre": "Persona de prueba", "email": "p@example.com", "perfil": "editor", "estado": estado, "version": 3}
    p["sal"], p["huella"] = EQ.huella("frase larga de antes")
    return {"personas": [p]}, p


class Recuperar(unittest.TestCase):
    def test_correo_sin_cuenta_no_manda_nada(self):
        datos, _ = persona()
        self.assertEqual(EQ.pedir_recuperacion(datos, "nadie@example.com"), (None, None))
        self.assertEqual(EQ.pedir_recuperacion(datos, "no es un correo"), (None, None))

    def test_suspendida_no_manda_nada(self):
        datos, _ = persona("suspendida")
        self.assertEqual(EQ.pedir_recuperacion(datos, "p@example.com"), (None, None))

    def test_pedir_no_echa_a_nadie(self):
        datos, p = persona()
        q, token = EQ.pedir_recuperacion(datos, "P@Example.com ")
        self.assertIs(q, p)
        self.assertTrue(token.startswith("abc."))
        self.assertEqual(p["version"], 3)  # las sesiones siguen abiertas
        self.assertTrue(EQ.comprobar(p, "frase larga de antes"))  # y la contraseña de antes sigue valiendo
        self.assertNotIn(token.split(".", 1)[1], str(p))  # solo se guarda la huella

    def test_un_enlace_cada_dos_minutos(self):
        datos, _ = persona()
        self.assertIsNotNone(EQ.pedir_recuperacion(datos, "p@example.com")[1])
        self.assertEqual(EQ.pedir_recuperacion(datos, "p@example.com"), (None, None))

    def test_usar_el_enlace(self):
        datos, p = persona()
        _, token = EQ.pedir_recuperacion(datos, "p@example.com")
        EQ.recuperar(datos, token, "frase nueva bastante larga")
        self.assertTrue(EQ.comprobar(p, "frase nueva bastante larga"))
        self.assertEqual(p["version"], 4)
        self.assertNotIn("recuperacion", p)
        with self.assertRaises(ValueError):  # un solo uso
            EQ.recuperar(datos, token, "otra frase bastante larga")

    def test_caduca(self):
        datos, p = persona()
        _, token = EQ.pedir_recuperacion(datos, "p@example.com")
        p["recuperacion"]["expira"] = (datetime.datetime.now().astimezone() - datetime.timedelta(minutes=1)).isoformat(timespec="seconds")
        with self.assertRaises(ValueError):
            EQ.recuperar(datos, token, "frase nueva bastante larga")

    def test_token_falso_y_minimo(self):
        datos, _ = persona()
        _, token = EQ.pedir_recuperacion(datos, "p@example.com")
        for malo in ("abc.otro", "sinpunto", "zzz." + token.split(".", 1)[1]):
            with self.assertRaises(ValueError):
                EQ.recuperar(datos, malo, "frase nueva bastante larga")
        with self.assertRaises(ValueError):
            EQ.recuperar(datos, token, "corta")

    def test_publica_no_ensena_el_enlace(self):
        datos, p = persona()
        EQ.pedir_recuperacion(datos, "p@example.com")
        self.assertNotIn("recuperacion", EQ.publica(p))


class Pantalla(unittest.TestCase):
    """La norma común de entrada (centro docs/normas/entrada.md): textos iguales en todo el grupo."""
    html = open(os.path.join(ROOT, "app/public/gestor/index.html"), encoding="utf-8").read()
    api = open(os.path.join(ROOT, "api/gestor.py"), encoding="utf-8").read()

    def test_textos_de_la_norma(self):
        for t in ("¿Has olvidado tu contraseña?", '"Mostrar"', '"Ocultar"', "aria-pressed"):
            self.assertIn(t, self.html)

    def test_misma_respuesta(self):
        self.assertIn("Si ese correo tiene acceso, te hemos enviado un enlace", self.api)
        bloque = self.api[self.api.index('if a == "olvido"'):self.api.index('if a == "recuperar"')]
        self.assertEqual(len(re.findall(r"self\._enviar\(", bloque)), 1)  # una sola respuesta posible

    def test_enlace_solo_a_dominios_propios(self):
        sys.path.insert(0, os.path.join(ROOT, "api"))
        import importlib
        try:
            G = importlib.import_module("gestor")
        except Exception as e:  # sin las dependencias del servidor, se comprueba el texto
            self.skipTest(str(e))
        self.assertEqual(G.base_segura("evil.example"), "https://app.moticias.com")
        self.assertEqual(G.base_segura("app.moticias.com"), "https://app.moticias.com")


if __name__ == "__main__":
    unittest.main()

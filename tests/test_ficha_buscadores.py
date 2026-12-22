"""El título y la descripción para buscadores de `data/` llegan a la web, sin red (cambio `seo-que-llega-a-la-web`, 22-12-2026).

  python3 -I tests/test_ficha_buscadores.py
"""
import os, sys, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "src"), os.path.join(ROOT, "api")]
import ghost_publish as G  # noqa: E402
import gestor as W  # noqa: E402

PIEZA = {"status": "publicado", "title": "Titular", "subtitle": "Subtítulo"}


class Ficha(unittest.TestCase):
    def test_igual_o_distinta(self):
        post = {"meta_title": "Titular", "meta_description": "Subtítulo "}
        self.assertFalse(G.ficha_distinta(PIEZA, post))
        self.assertTrue(G.ficha_distinta(dict(PIEZA, seo_title="Para buscadores"), post))
        self.assertTrue(G.ficha_distinta(dict(PIEZA, seo_description="Otra"), post))
        self.assertFalse(G.ficha_distinta(dict(PIEZA, seo_title="X", status="retirada"), post))


class Pasada(unittest.TestCase):
    def pasar(self, fresca):
        slug = sorted(f[:-5] for f in os.listdir(os.path.join(ROOT, "data", "articles")) if f.endswith(".json"))[0]
        post = {"slug": slug, "html": 'data-fmt="%s"' % G.FORMATO, "feature_image": None, "meta_title": "viejo", "meta_description": "vieja"}
        subidas = []

        def republicar(a, *_, **k):
            subidas.append((a, k))
            return {}, None
        with mock.patch.dict(os.environ, {"GHOST_URL": "https://x.es", "GHOST_ADMIN_KEY": "a:00"}), \
                mock.patch.object(G, "api", return_value=(200, {"posts": [post], "meta": {}})), \
                mock.patch.object(G, "ghost_token", return_value="t"), mock.patch.object(G, "alinear_ejes"), \
                mock.patch.object(G, "limpiar_duplicadas"), mock.patch.object(G, "republicar", side_effect=republicar), \
                mock.patch.object(G, "ficha_distinta", side_effect=[True, fresca is not None and fresca["title"] != "viejo"]), \
                mock.patch.object(W, "leer", return_value=(fresca, "s")), mock.patch.object(W, "_anotar_fotos"):
            r = W.formato_al_dia()
        return r, subidas

    def test_sube_la_de_main_sin_tocar_el_destacado(self):
        r, s = self.pasar(PIEZA)
        self.assertTrue(r["ok"])
        self.assertEqual(s, [(PIEZA, {"conservar_destacado": True})])

    def test_si_main_ya_coincide_no_sube(self):
        self.assertEqual(self.pasar(dict(PIEZA, title="viejo"))[1], [])


if __name__ == "__main__":
    unittest.main()

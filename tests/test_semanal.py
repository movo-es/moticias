"""MOTICIAS Semanal: nombre propio en la cabecera, página pública con los datos de la publicación y números que se pueden descargar (1-1-2027)."""
import copy
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import ghost_semanal as S  # noqa: E402
import revista as R  # noqa: E402

V = S.vertical()
NUM = {"id": "2026-s53", "fecha": "2026-12-28", "titular": "Un titular", "texto": "Un texto", "pdf": "a.pdf", "pdf_bytes": 3400000, "epub": "a.epub", "epub_bytes": 900, "portada": "a.jpg"}


class Semanal(unittest.TestCase):
    def test_tiene_nombre_propio_y_datos_de_editor(self):
        c = S.cfg(V)
        self.assertEqual(c["titulo"], "MOTICIAS Semanal")
        for k in ("issn", "slug", "editor", "direccion", "responsable", "descargas"):
            self.assertTrue(c[k], k)
        self.assertEqual(R.semanal_cfg()["titulo"], c["titulo"])

    def test_la_portada_lleva_la_palabra_que_completa_el_titulo(self):
        pt = {"estilo": "sangre", "foto": {"src": "x.jpg", "alt": "a"}, "antetitulo": "k", "titular": ["t"], "texto": "x", "llamadas": []}
        con = R.portada(pt, "lomo", "fecha", None, nombre="Semanal")
        self.assertIn('<div class="nombre">Semanal</div>', con)
        self.assertNotIn('class="nombre"', R.portada(pt, "lomo", "fecha", None))  # los informes, como estaban

    def test_la_pagina_abre_con_la_respuesta_y_da_los_datos_de_la_publicacion(self):
        pag = S.construir({"numeros": [NUM]}, V)
        h = pag["html"]
        self.assertEqual(pag["slug"], "semanal")
        self.assertTrue(40 <= len(S.respuesta(S.cfg(V)).split()) <= 60)
        for t in ("MOTICIAS Semanal", "Datos de la publicación", "semanal, los lunes", "Avionline S.L.", "Santa Cruz de Tenerife", "0400676", S.cfg(V)["issn"],
                  "https://app.moticias.com/semanal/a.pdf", "https://app.moticias.com/semanal/a.epub", "3,4 MB", "Semana 53 · 2026"):
            self.assertIn(t, h, t)
        self.assertEqual(pag["_ld"]["@type"], "Periodical")
        self.assertNotIn("issn", pag["_ld"])  # mientras esté en trámite no se declara ningún número

    def test_con_el_issn_concedido_entra_en_los_datos_estructurados(self):
        v = copy.deepcopy(V)
        v["revista"]["semanal"]["issn"] = "ISSN 1234-567X"
        self.assertEqual(S.construir({"numeros": [NUM]}, v)["_ld"]["issn"], "1234-567X")

    def test_un_numero_retirado_no_sale_y_no_se_borra(self):
        d = {"numeros": [NUM, dict(NUM, id="2027-s01", fecha="2027-01-04", titular="Otro", retirado=True)]}
        self.assertEqual([n["id"] for n in S.visibles(d)], ["2026-s53"])
        self.assertNotIn("Otro", S.construir(d, V)["html"])

    def test_apagada_no_toca_la_web(self):
        v = copy.deepcopy(V)
        v["revista"]["semanal"]["activa"] = False
        self.assertEqual(S.al_dia("https://x", "k", v), {"ok": True, "apagada": True})

    def test_un_numero_de_prueba_no_se_publica(self):
        pruebas = [f[:-5] for f in sorted(os.listdir(os.path.join(ROOT, "revista", "numeros")))
                   if json.load(open(os.path.join(ROOT, "revista", "numeros", f), encoding="utf-8")).get("prueba")]
        if pruebas:
            with self.assertRaises(SystemExit):
                S.publicar(pruebas[0])

    def test_lo_publicado_esta_entero(self):
        d = S.leer()
        self.assertEqual(S.validar(d, S.cfg(V)), [])
        self.assertTrue(S.visibles(d))


if __name__ == "__main__":
    unittest.main()

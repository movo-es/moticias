"""La doble comprobación antes de publicar (cambio doble-comprobacion). Sin red."""
import copy, os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import comprobado as C  # noqa: E402

BUENA = {"id": "a", "titular": "T", "tipo": "norma europea", "modelo": "fable", "consultado": "2026-12-29T06:50", "resultado": "conforme", "decision": "publicada",
         "datos": [{"dato": "entra en vigor el 1 de enero", "fuente": "https://eur-lex.europa.eu/x", "resultado": "conforme"}]}


def doc(**cambios):
    p = copy.deepcopy(BUENA)
    p.update(cambios)
    return {"fecha": "2026-12-29", "piezas": [p]}


class Comprobado(unittest.TestCase):
    def test_que_piezas_pasan(self):
        self.assertTrue(C.le_toca({"id": "x", "section": "licitaciones", "importancia": 2}))
        self.assertTrue(C.le_toca({"id": "x", "section": "regulacion"}))
        self.assertTrue(C.le_toca({"id": "x", "section": "mar", "relevance": "ALTA"}))
        self.assertTrue(C.le_toca({"id": "x", "section": "mar", "importancia": 2}, lead="x"))
        self.assertFalse(C.le_toca({"id": "x", "section": "mar", "importancia": 3}))
        self.assertFalse(C.le_toca({"id": "x", "section": "analisis", "importancia": 5, "kind": "opinion"}))

    def test_orden_y_no_repetir(self):
        arts = [{"id": "a", "section": "regulacion", "importancia": 3}, {"id": "b", "section": "aire", "importancia": 5},
                {"id": "c", "section": "tierra", "importancia": 3}, {"id": "d", "section": "mar", "importancia": 4}]
        self.assertEqual([p["id"] for p in C.lista(arts, {}, "c")], ["c", "b", "d", "a"])
        self.assertEqual([p["id"] for p in C.lista(arts, doc())], ["b", "d"])
        arts[0]["revised_at"] = "2026-12-30T09:00"
        self.assertEqual([p["id"] for p in C.lista(arts, doc())], ["b", "d", "a"])

    def test_formato(self):
        self.assertEqual(C.fallos(doc(), "2026-12-29"), [])
        self.assertTrue(C.fallos(doc(), "2026-12-30"))
        self.assertTrue(C.fallos(doc(resultado="ok")))
        self.assertTrue(C.fallos(doc(datos=[])))
        self.assertTrue(C.fallos(doc(datos=[{"dato": "x", "resultado": "conforme"}])))
        self.assertTrue(C.fallos(doc(datos=BUENA["datos"] + [{"dato": "x", "resultado": "no coincide"}])))
        self.assertEqual(C.fallos(doc(datos=BUENA["datos"] + [{"dato": "secundario", "resultado": "sin comprobar"}])), [])
        self.assertTrue(C.fallos(doc(titular="escribe a x@y.es")))

    def test_lo_que_no_coincide_no_sale_igual(self):
        self.assertTrue(C.fallos(doc(resultado="no coincide", motivo="m", decision="publicada")))
        self.assertEqual(C.fallos(doc(resultado="no coincide", motivo="m", decision="retenida")), [])
        self.assertTrue(C.fallos(doc(resultado="sin comprobar")))

    def test_resumen(self):
        self.assertIn("sin hacer", C.resumen({"piezas": []}))
        self.assertEqual(C.resumen(doc()), "Doble comprobación: 1 pieza, 1 conforme")
        self.assertIn("retenida", C.resumen(doc(resultado="no coincide", motivo="otra fecha", decision="retenida")))


if __name__ == "__main__":
    unittest.main()

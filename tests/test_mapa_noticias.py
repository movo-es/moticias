"""El mapa de noticias para Google (cambio mas-visitas). Sin red."""
import datetime, os, sys, unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import mapa_noticias as M  # noqa: E402

AHORA = datetime.datetime(2026, 12, 25, 12, 0, tzinfo=datetime.timezone.utc)


def p(slug, cuando, *tags):
    return {"title": "A & B <c>", "url": "https://www.moticias.com/%s/" % slug, "published_at": cuando, "tags": [{"slug": t} for t in tags]}


class Mapa(unittest.TestCase):
    def test_solo_noticias_de_dos_dias(self):
        t = M.xml([p("nueva", "2026-12-25T09:00:00.000+01:00", "m-tren", "hash-tipo-noticia"), p("analisis", "2026-12-24T09:00:00Z", "hash-tipo-editorial"),
                   p("vieja", "2026-12-23T09:00:00Z", "hash-tipo-noticia"), p("futura", "2026-12-26T09:00:00Z", "hash-tipo-noticia"),
                   p("nota", "2026-12-25T09:00:00Z", "hash-tipo-nota-de-prensa"), p("feria", "2026-12-25T09:00:00Z", "hash-agenda")], AHORA)
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "n": "http://www.google.com/schemas/sitemap-news/0.9"}
        r = ET.fromstring(t.encode())
        self.assertEqual([x.text.split("/")[-2] for x in r.findall("s:url/s:loc", ns)], ["nueva", "analisis"])
        self.assertEqual(r.find("s:url/n:news/n:title", ns).text, "A & B <c>")
        self.assertEqual(r.find("s:url/n:news/n:publication_date", ns).text, "2026-12-25T08:00:00+00:00")

    def test_vacio_es_valido(self):
        ET.fromstring(M.xml([], AHORA).encode())


if __name__ == "__main__":
    unittest.main()

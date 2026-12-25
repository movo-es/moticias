"""MOTICIAS · Mapa de noticias para Google (cambio `mas-visitas`, 25-12-2026): lo publicado en los dos últimos días.

Es el formato que pide Google para descubrir noticias recientes (sitemap de noticias: 48 horas y 1.000 direcciones como mucho).
Se lee de lo que Ghost tiene publicado, con su clave pública de lectura (verticals → ghost.content_key): así nunca anuncia una
pieza que todavía no está en la web. Fuera quedan las notas de prensa y el contenido patrocinado, que no son noticias de la
redacción, y las fichas de la agenda. Lo sirve api/noticias.py en https://app.moticias.com/noticias.xml y lo declara el
robots.txt de www.moticias.com (src/tema_portada.py). Solo biblioteca estándar.
"""
import datetime, json, os, urllib.parse, urllib.request
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIPOS = ("hash-tipo-noticia", "hash-tipo-editorial")  # etiquetas internas que pone src/ghost_publish.py
MAXIMO = 1000


def vertical():
    return json.load(open(os.path.join(ROOT, "verticals", "movilidad.json"), encoding="utf-8"))


def fecha(s):
    t = datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)


def leer(v, ahora, abrir=urllib.request.urlopen):
    desde = (ahora - datetime.timedelta(hours=48)).strftime("%Y-%m-%d %H:%M:%S")
    q = urllib.parse.urlencode({"key": v["ghost"]["content_key"], "filter": "published_at:>'%s'" % desde, "limit": "100",
                                "include": "tags", "fields": "id,title,url,published_at", "order": "published_at desc"})
    posts, pagina = [], 1
    while pagina and len(posts) < MAXIMO:
        req = urllib.request.Request("%s/ghost/api/content/posts/?%s&page=%d" % (v["ghost"]["admin_url"].rstrip("/"), q, pagina),
                                     headers={"User-Agent": "moticias-gestor/1.0", "Accept-Version": "v5.0"})
        with abrir(req, timeout=20) as r:
            j = json.loads(r.read())
        posts += j.get("posts") or []
        pagina = ((j.get("meta") or {}).get("pagination") or {}).get("next")
    return posts


def es_noticia(p):
    slugs = {(t.get("slug") or "") for t in p.get("tags") or []}
    return "hash-agenda" not in slugs and all(s in TIPOS for s in slugs if s.startswith("hash-tipo-"))


def xml(posts, ahora, nombre="MOTICIAS", idioma="es"):
    limite, filas = ahora - datetime.timedelta(hours=48), []
    for p in posts:
        cuando = fecha(p["published_at"])
        if not limite <= cuando <= ahora or not es_noticia(p):
            continue
        filas.append("<url><loc>%s</loc><news:news><news:publication><news:name>%s</news:name><news:language>%s</news:language></news:publication>"
                     "<news:publication_date>%s</news:publication_date><news:title>%s</news:title></news:news></url>"
                     % (escape(p["url"]), escape(nombre), idioma, cuando.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00"), escape(p["title"])))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n' + "\n".join(filas[:MAXIMO]) + "\n</urlset>\n")

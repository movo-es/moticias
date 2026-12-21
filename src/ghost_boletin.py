#!/usr/bin/env python3
"""Boletín diario de moticias.com por el correo de Ghost: la edición de la mañana, en un correo.

Nace apagado (`verticals/movilidad.json → boletin_diario.activo: false`): escribe a personas de verdad, así que solo lo
enciende Rainer. Encendido, el cron `ghost_al_dia` lo manda una vez al día, cuando la edición de hoy está en la portada.

- Lleva noticias y piezas editoriales (tipos.en_boletin); nunca comunicados ni contenido patrocinado.
- Un correo por edición: el slug `boletin-AAAA-MM-DD` ya existente impide mandarlo dos veces.
- Es `email_only`: no crea página en la web ni en los buscadores.
- Los lectores que marcaron temas o regiones reciben hoy lo mismo que todos: segmentar es otro cambio (docs/PENDIENTE.md).

  python3 -I src/ghost_boletin.py [--fecha AAAA-MM-DD]     # vista previa en work/boletin/, sin enviar nada
"""
import argparse
import datetime
import html
import json
import os
import sys
import urllib.parse
import zoneinfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tipos as T  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TZ = zoneinfo.ZoneInfo("Europe/Madrid")
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
DIAS = "lunes martes miércoles jueves viernes sábado domingo".split()


def vertical():
    with open(os.path.join(ROOT, "verticals", "movilidad.json"), encoding="utf-8") as f:
        return json.load(f)


def cfg(v=None):
    return (v or vertical()).get("boletin_diario") or {}


def _json(*ruta):
    with open(os.path.join(ROOT, *ruta), encoding="utf-8") as f:
        return json.load(f)


def _hora(iso):
    d = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=TZ)


def piezas_de(ahora, articulos, v):
    """Lo publicado desde el boletín de ayer (24 horas), ya visible, de los tipos que entran en el boletín."""
    desde, out = ahora - datetime.timedelta(hours=24), []
    for a in articulos:
        if a.get("status") != "publicado" or not a.get("published_at") or not a.get("image"):
            continue
        try:
            h = _hora(a["published_at"])
        except ValueError:
            continue
        if desde < h <= ahora and T.en_boletin(a, "articles", v):
            out.append(a)
    return out


def construir(edicion, piezas, v, base="https://www.moticias.com"):
    """El correo: la apertura entera, las demás por importancia y el enlace a la portada. None si no hay nada que mandar."""
    if not piezas:
        return None
    c = cfg(v)
    d = datetime.date.fromisoformat(edicion["date"])
    orden = sorted(piezas, key=lambda a: (a["id"] != edicion.get("lead_id"), -int(a.get("importancia") or 0), a["published_at"]))
    e, medios = html.escape, {m["id"]: m["nombre"] for m in v["taxonomia"]["medios"]}
    q = "?utm_source=boletin&utm_medium=email&utm_campaign=diario"

    def url(a):
        return "%s/%s/%s" % (base, a["id"], q)

    ap, resto, tope = orden[0], orden[1:], int(c.get("maximo") or 12)
    p = ["<p><strong>%s</strong></p>" % e("%s, %d de %s de %d" % (DIAS[d.weekday()].capitalize(), d.day, MESES[d.month - 1], d.year)),
         '<h2><a href="%s">%s</a></h2>' % (url(ap), e(ap["title"])), "<p>%s</p>" % e(ap.get("summary") or ap.get("subtitle") or "")]
    if resto:
        p.append("<h3>Lo demás de hoy</h3>")
        for a in resto[:tope - 1]:
            p.append('<p><strong><a href="%s">%s</a></strong><br>%s%s</p>' % (
                url(a), e(a["title"]), "%s · " % e(medios[a["medio"]]) if a.get("medio") in medios else "", e(a.get("subtitle") or "")))
    sobran = len(orden) - tope
    p.append('<p><a href="%s/%s">%s</a></p>' % (base, q, "Ver %d noticias más en la portada" % sobran if sobran > 1 else "Ver la portada"))
    return {"title": ap["title"][:180], "slug": "boletin-" + edicion["date"], "html": "\n".join(p), "email_only": True,
            "custom_excerpt": "La edición de MOTICIAS del %d de %s" % (d.day, MESES[d.month - 1]), "tags": [{"name": "#boletin"}]}


def toca(ahora, v):
    c = cfg(v)
    return c.get("activo") is True and c["desde"] <= ahora.strftime("%H:%M") <= c["hasta"]


def al_dia(base_url, admin_key, v=None, ahora=None, G=None):
    """Una pasada del cron. Manda como mucho un correo por edición y no reintenta a ciegas: si el post de hoy ya existe
    (enviado, enviándose o a medias), no hace nada y lo dice."""
    if G is None:
        import ghost_publish as G
    v, ahora = v or vertical(), ahora or datetime.datetime.now(TZ)
    if cfg(v).get("activo") is not True:
        return {"ok": True, "apagado": True}
    if not toca(ahora, v):
        return {"ok": True, "fuera_de_hora": True}
    try:
        ed = _json("data", "editions", ahora.date().isoformat() + ".json")
    except FileNotFoundError:
        return {"ok": True, "sin_edicion": True}
    art = [_json("data", "articles", n) for n in sorted(os.listdir(os.path.join(ROOT, "data", "articles"))) if n.endswith(".json")]
    post = construir(ed, piezas_de(ahora, art, v), v, base_url.rstrip("/"))
    if not post:
        return {"ok": True, "sin_piezas": True}
    b = G.admin_base(base_url.rstrip("/"))
    st, r = G.api("GET", "%s/ghost/api/admin/posts/slug/%s/?fields=id,status" % (b, post["slug"]), G.ghost_token(admin_key))
    if st == 200:
        estado = (r.get("posts") or [{}])[0].get("status")
        return {"ok": estado != "draft", "ya": estado, "error": "quedó en borrador: mirarlo en Ghost" if estado == "draft" else None}
    if st != 404:  # si Ghost no contesta con claridad, no se arriesga un segundo correo
        return {"ok": False, "error": "Ghost %s al comprobar si ya salió" % st}
    st, r = G.api("POST", "%s/ghost/api/admin/posts/?source=html" % b, G.ghost_token(admin_key), {"posts": [dict(post, status="draft")]})
    if st >= 300:
        return {"ok": False, "error": "no se creó: %s" % str(r)[:200]}
    p = r["posts"][0]
    q = urllib.parse.urlencode({"newsletter": cfg(v)["newsletter"], "email_segment": "all"})
    st, r = G.api("PUT", "%s/ghost/api/admin/posts/%s/?%s" % (b, p["id"], q), G.ghost_token(admin_key),
                  {"posts": [{"status": "published", "updated_at": p["updated_at"]}]})
    return {"ok": st < 300, "enviado": st < 300, "error": None if st < 300 else str(r)[:200]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fecha", help="AAAA-MM-DD (por defecto, hoy)")
    a = ap.parse_args()
    v = vertical()
    d = a.fecha or datetime.datetime.now(TZ).date().isoformat()
    ahora = datetime.datetime.fromisoformat("%sT%s" % (d, cfg(v)["desde"])).replace(tzinfo=TZ)
    art = [_json("data", "articles", n) for n in sorted(os.listdir(os.path.join(ROOT, "data", "articles"))) if n.endswith(".json")]
    post = construir(_json("data", "editions", d + ".json"), piezas_de(ahora, art, v), v)
    if not post:
        sys.exit("Sin piezas para el %s" % d)
    os.makedirs(os.path.join(ROOT, "work", "boletin"), exist_ok=True)
    f = os.path.join(ROOT, "work", "boletin", d + ".html")
    with open(f, "w", encoding="utf-8") as fh:
        fh.write('<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>%s</title>%s</html>'
                 % (html.escape(post["title"]), post["html"]))
    print("Vista previa:", os.path.relpath(f, ROOT), "·", post["title"], "· no se ha enviado nada")


if __name__ == "__main__":
    main()

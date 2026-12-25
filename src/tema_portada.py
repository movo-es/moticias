"""MOTICIAS · El tema de moticias.com: se compone aquí, se sube y se activa solo (cambio `mas-visitas`, 25-12-2026; petición de
Rainer).

El tema vive entero en `ghost/theme/` (fuente de verdad). A `default.hbs` se le pone la cabecera que sale de los ajustes
(título, descripción e imagen de la portada, etiquetas con pocas piezas fuera de buscadores), y se añaden `robots.txt` y la
imagen para compartir. La clave de integración de Ghost puede SUBIR y ACTIVAR temas, pero no listarlos ni bajarlos (403), así
que qué versión está puesta se lee en la propia portada: `<meta name="moticias-tema" content="moticias-web-…">`.
Cada versión se sube con un nombre propio, sacado de su contenido; la anterior se queda instalada. Si tras activarla la
portada o una pieza no responden bien, se vuelve en el acto a la anterior y esa versión no se reintenta.
Todo en memoria: en Vercel el disco es de solo lectura.

Ajustes en `verticals/<v>.json → portada_web` (`activo: false` lo para). Solo biblioteca estándar.
"""
import hashlib, html, io, json, os, re, time, urllib.request, uuid, zipfile

import ghost_publish as G

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMA = os.path.join(ROOT, "ghost", "theme")
IMAGEN = os.path.join(ROOT, "src", "tema", "portada.jpg")
INI, FIN = "{{!-- moticias:cabecera --}}", "{{!-- /moticias:cabecera --}}"
PREFIJO, ORIGINAL = "moticias-web-", "moticias"  # ORIGINAL: el tema instalado antes de este cambio
MARCA = "<!--version-->"


def ajustes(v):
    return (v or {}).get("portada_web") or {}


def cabecera(c):
    """El trozo de `default.hbs` que sustituye a `<title>{{meta_title}}</title>`. Tres casos: la portada, con sus textos; las
    páginas de etiqueta, con descripción siempre y fuera de buscadores mientras tengan pocas piezas; y lo demás, como estaba."""
    e = lambda s: html.escape(str(s), quote=True).replace("{", "&#123;")  # noqa: E731
    # Dirección fija y entera: en moticias.com `{{asset}}` ya devuelve el dominio, así que ponérselo delante lo repetía (25-12-2026).
    with open(IMAGEN, "rb") as f:
        img = c["url"].rstrip("/") + "/assets/marca/portada.jpg?v=" + hashlib.sha256(f.read()).hexdigest()[:8]
    # JSON-LD: el espacio tras cada llave evita que Handlebars lea «}}» o «{{» dentro del guion.
    ld = json.dumps({"@context": "https://schema.org", "@type": "WebSite", "@id": c["url"] + "#web", "url": c["url"], "name": c["nombre"],
                     "alternateName": c.get("otros_nombres") or [], "description": c["descripcion"], "inLanguage": "es-ES",
                     "publisher": {"@id": c["url"] + "#organizacion"}}, ensure_ascii=False, indent=1).replace("</", "<\\/")
    social = lambda t, d, u: (  # noqa: E731
        '<meta property="og:site_name" content="%s">\n<meta property="og:type" content="website">\n<meta property="og:locale" content="es_ES">\n'
        '<meta property="og:title" content="%s">\n<meta property="og:description" content="%s">\n<meta property="og:url" content="%s">\n'
        '<meta property="og:image" content="%s">\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
        '<meta name="twitter:card" content="summary_large_image">\n<meta name="twitter:title" content="%s">\n<meta name="twitter:description" content="%s">\n'
        '<meta name="twitter:image" content="%s">\n' % (e(c["nombre"]), t, d, u, img, t, d, img))
    desc_tag = ("{{#if tag.meta_description}}{{tag.meta_description}}{{else}}{{#if tag.description}}{{tag.description}}{{else}}"
                "Noticias sobre {{tag.name}} en MOTICIAS: qué ha pasado, a quién afecta y qué puede pasar ahora, con sus fuentes enlazadas.{{/if}}{{/if}}")
    return "\n".join([
        INI,
        '{{#is "home"}}',
        "<title>%s</title>" % e(c["titulo"]),
        '<meta name="description" content="%s">' % e(c["descripcion"]),
        '<link rel="canonical" href="%s">' % e(c["url"]),
        '<meta name="robots" content="max-image-preview:large">',
        '<meta name="referrer" content="no-referrer-when-downgrade">',
        social(e(c["titulo"]), e(c["descripcion"]), e(c["url"])) + '<script type="application/ld+json">\n' + ld + "\n</script>",
        '{{ghost_head exclude="metadata,social_data,schema"}}',
        "{{else}}",
        "<title>{{meta_title}}</title>",
        '{{#is "tag"}}',
        '{{#unless tag.meta_description}}{{#unless tag.description}}<meta name="description" content="%s">{{/unless}}{{/unless}}' % desc_tag,
        '{{#match pagination.total "<" %d}}<meta name="robots" content="noindex, follow">{{/match}}' % int(c.get("etiqueta_minimo") or 3),
        social("{{meta_title}}", desc_tag, '{{#tag}}{{url absolute="true"}}{{/tag}}') + '{{ghost_head exclude="social_data"}}',
        "{{else}}",
        # Una pieza sin foto se comparte con la imagen de MOTICIAS y no con la de muestra de Ghost: manda la primera etiqueta.
        "{{#unless post.feature_image}}{{#unless post.og_image}}"
        '<meta property="og:image" content="%s"><meta name="twitter:image" content="%s">{{/unless}}{{/unless}}' % (img, img),
        "{{ghost_head}}",
        "{{/is}}",
        "{{/is}}",
        FIN])


def robots(c):
    lineas = ["User-agent: *"] + ["Disallow: " + r for r in c["robots_no"]] + [""] + ["Sitemap: " + m for m in c["mapas"]]
    return "\n".join(lineas) + "\n"


def parchear(plantilla, c):
    """`default.hbs` con la cabecera de los ajustes. Si no reconoce la plantilla, ValueError (mejor no tocar nada)."""
    if plantilla.count("<title>{{meta_title}}</title>\n") != 1 or len(re.findall(r"^\{\{ghost_head\}\}$", plantilla, re.M)) != 1:
        raise ValueError("default.hbs no tiene el título o la cabecera de Ghost que se esperaban")
    sin = plantilla.replace("<title>{{meta_title}}</title>\n", MARCA + "\n", 1)
    return re.sub(r"^\{\{ghost_head\}\}$", lambda _: cabecera(c), sin, count=1, flags=re.M)


def componer(c, carpeta=TEMA, imagen=IMAGEN):
    """(nombre de la versión, zip). El nombre sale del contenido: si nada cambia, es el mismo."""
    fich = {}
    for d, _, fs in os.walk(carpeta):
        for f in fs:
            p = os.path.join(d, f)
            fich[os.path.relpath(p, carpeta).replace(os.sep, "/")] = open(p, "rb").read()
    if not {"default.hbs", "home.hbs", "post.hbs", "package.json"} <= set(fich):
        raise ValueError("falta el tema en ghost/theme/")
    fich["default.hbs"] = parchear(fich["default.hbs"].decode("utf-8"), c).encode("utf-8")
    fich["robots.txt"] = robots(c).encode("utf-8")
    fich["assets/marca/portada.jpg"] = open(imagen, "rb").read()
    h = hashlib.sha256()
    for n in sorted(fich):
        h.update(n.encode("utf-8") + b"\0" + hashlib.sha256(fich[n]).digest())
    nom = PREFIJO + h.hexdigest()[:10]
    fich["default.hbs"] = fich["default.hbs"].replace(MARCA.encode(), ('<meta name="moticias-tema" content="%s">' % nom).encode(), 1)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for n in sorted(fich):
            z.writestr(n, fich[n])
    return nom, out.getvalue()


def _pedir(url, key, datos=None, tipo=None, metodo=None):
    cab = {"Authorization": "Ghost " + G.ghost_token(key), "Accept-Version": "v5.0", "User-Agent": G.UA}
    if tipo:
        cab["Content-Type"] = tipo
    with urllib.request.urlopen(urllib.request.Request(url, data=datos, headers=cab, method=metodo), timeout=90) as r:
        return r.read()


def _subir(adm, key, nom, datos):
    limite = "----moticias" + uuid.uuid4().hex
    cuerpo = (('--%s\r\nContent-Disposition: form-data; name="file"; filename="%s.zip"\r\nContent-Type: application/zip\r\n\r\n' % (limite, nom)).encode()
              + datos + ("\r\n--%s--\r\n" % limite).encode())
    return json.loads(_pedir(adm + "/ghost/api/admin/themes/upload/", key, cuerpo, "multipart/form-data; boundary=" + limite))["themes"][0]["name"]


def _leer(url):
    """Una página de la web sin caché, o "" si no responde bien."""
    try:
        req = urllib.request.Request("%s?v=%s" % (url, uuid.uuid4().hex[:8]), headers={"User-Agent": "moticias-gestor/1.0"})
        with urllib.request.urlopen(req, timeout=45) as r:
            return r.read().decode("utf-8", "replace") if r.status == 200 else ""
    except Exception:  # noqa: BLE001
        return ""


def puesta(t):
    """La versión del tema con la que se ha pintado una página, o None si es el tema original."""
    m = re.search(r'<meta name="moticias-tema" content="(%s[0-9a-f]{10})">' % PREFIJO, t)
    return m.group(1) if m else None


def _bien(base, c, nom):
    """¿Responden enteras, con la versión nueva, la portada y la primera pieza que enlaza?"""
    t = _leer(base + "/")
    if puesta(t) != nom or html.escape(c["titulo"], quote=True) not in t or "</footer>" not in t or "<article" not in t:
        return False
    foto = re.search(r'<meta property="og:image" content="([^"]*)"', t)
    if not foto or foto.group(1).count("://") != 1:
        return False
    m = re.search(r'<h2><a href="(?:https?://[^/"]+)?(/[a-z0-9-]+/)"', t)
    if not m:
        return False
    p = _leer(base + m.group(1))
    return puesta(p) == nom and "article-main" in p and "</footer>" in p


def al_dia(url, key, v, revertido=lambda nom: False, registrar=lambda accion, nom, d: None, esperar=time.sleep):
    """Deja activo el tema del repositorio. No hace nada si ya lo está o si esa misma versión se retiró por fallar."""
    c, base = ajustes(v), url.rstrip("/")
    if not c.get("activo"):
        return {"ok": True, "apagada": True}
    nom, datos = componer(c)
    hoy = _leer(base + "/")
    if not hoy:
        return {"ok": False, "error": "la portada no responde; no se toca el tema"}
    antes = puesta(hoy)
    if antes == nom:
        return {"ok": True, "al_dia": True}
    if revertido(nom):
        return {"ok": False, "error": "la versión %s se retiró porque la web no respondía bien; hay que revisarla" % nom}
    adm = G.admin_base(base)
    activar = lambda t: _pedir(adm + "/ghost/api/admin/themes/%s/activate/" % t, key, b"", metodo="PUT")  # noqa: E731
    if not antes:  # la clave no puede listar temas: activar el original, que ya lo está, confirma que se podrá volver a él
        antes = ORIGINAL
        activar(antes)
    subido = _subir(adm, key, nom, datos)
    if subido != nom:
        return {"ok": False, "error": "Ghost guardó el tema con otro nombre: %s" % subido}
    activar(nom)
    for espera in (3, 10, 20):  # Ghost tarda unos segundos en recargar el tema
        esperar(espera)
        if _bien(base, c, nom):
            registrar("tema_activado", nom, {"antes": antes})
            return {"ok": True, "activado": nom, "antes": antes}
    registrar("tema_revertido", nom, {"antes": antes})  # primero se apunta: si volver falla, esta versión no se reintenta
    activar(antes)
    return {"ok": False, "error": "la web no respondía bien con %s; se ha vuelto a %s" % (nom, antes)}

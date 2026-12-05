#!/usr/bin/env python3
"""MOTICIAS · Directorio de operadores socios (cambio OpenSpec `edicion-apetam`, 05-12-2026). Solo biblioteca estándar.

Cada socio (asociación) tiene su configuración en `verticals/socios/<socio>.json` y sus fichas en
`data/operadores/<socio>/<operador>.json`. Una ficha solo lleva datos de la EMPRESA; lo privado (persona de contacto,
tecnología, capacidad libre, intereses) vive en la base privada (migración 019) y nunca en el repositorio.

  python3 -I src/operadores.py validar [--socio apetam]           comprueba todas las fichas (sale con 1 si alguna falla)
  python3 -I src/operadores.py html directorio|alta|<operador>     imprime el HTML de una página (para revisarla)
  python3 -I src/operadores.py sello verificado|disponible|compatible   imprime el SVG del sello
  python3 -I src/operadores.py maqueta work/maqueta-apetam [--hasta AAAA-MM-DD]   maqueta navegable sin Ghost
  python3 -I src/operadores.py publicar                            sube páginas y fichas a Ghost (GHOST_URL, GHOST_ADMIN_KEY)

Reglas que hace cumplir (spec `perfiles-de-operadores`):
- solo se publican fichas en estado «publicado» y con fuentes; sin esperar a la empresa, con datos públicos
  (decisión de Rainer, 05-12-2026): la ficha lo dice y la empresa puede corregirla o pedir que se retire. Si la
  empresa la aprueba, constan `aprobada_at` y `permiso_publicacion_at`, las dos. Una ficha de un autónomo (una persona)
  necesita siempre su permiso expreso, `permiso_autonomo`;
- ningún campo fuera de la lista pública del socio (ni nombres de personas, ni domicilios, ni NIF de personas);
- los sellos de Movenbus solo se pintan si el socio los tiene activos (`movenbus.sello_activo`) y el sello está
  concedido y en vigor; una ficha de ejemplo nunca se publica.
"""
import argparse, datetime, glob, hashlib, html, json, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

E = lambda s: html.escape(str(s if s is not None else ""), quote=True)  # noqa: E731
BASE = "https://www.moticias.com/"
API = "https://app.moticias.com/api/socios"
ID_OK = re.compile(r"^[a-z0-9-]{2,80}$")
URL_OK = re.compile(r"^https://[^\s<>\"']{4,300}$")
FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ESTADOS = ("borrador", "pendiente_empresa", "publicado", "retirado", "ejemplo")
SELLOS = {
    "verificado": {"texto": "Operador verificado", "por": "por Movenbus"},  # «verificado», no «certificado» (decisión de Rainer, 05-12-2026)
    "disponible": {"texto": "Disponible en", "por": "Movenbus"},
    "compatible": {"texto": "Compatible con", "por": "Movenbus"},
}
# Lo que nunca puede aparecer en una ficha pública, aunque alguien lo añada a la lista del socio.
PROHIBIDOS = {"dni", "nif_persona", "domicilio", "direccion_particular", "contacto_persona", "persona", "movil_personal", "correo_personal",
              "tecnologia", "capacidad_libre", "intereses", "notas_movenbus"}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


# ---------- datos ----------
def config(socio="apetam"):
    with open(os.path.join(ROOT, "verticals", "socios", socio + ".json"), encoding="utf-8") as f:
        return json.load(f)


def cargar(socio="apetam", incluir_ejemplos=True):
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "operadores", socio, "*.json"))):
        if os.path.basename(p).startswith("_"):
            continue
        with open(p, encoding="utf-8") as f:
            o = json.load(f)
        o["_fichero"] = os.path.relpath(p, ROOT)
        if incluir_ejemplos or o.get("estado") != "ejemplo":
            out.append(o)
    return out


def hoy():
    return datetime.date.today().isoformat()


def fecha_larga(f):
    d = datetime.date.fromisoformat(f[:10])
    return "%d de %s de %d" % (d.day, MESES[d.month - 1], d.year)


def validar(o, c):
    """Devuelve la lista de problemas de una ficha (vacía si está bien)."""
    d, err = c["directorio"], []
    publicos = set(d["campos_publicos"]) - PROHIBIDOS
    meta = {"id", "estado", "socio", "aprobada_at", "permiso_publicacion_at", "permiso_autonomo", "es_autonomo", "fuentes", "actualizado_at",
            "_fichero", "nota"}
    if not ID_OK.match(str(o.get("id") or "")):
        err.append("id no válido (minúsculas, cifras y guiones)")
    elif o.get("_fichero") and os.path.basename(o["_fichero"]) != o["id"] + ".json":
        err.append("el fichero debe llamarse %s.json" % o["id"])
    if o.get("id") and os.path.exists(os.path.join(ROOT, "data", "articles", str(o["id"]) + ".json")):
        err.append("el id coincide con el de una pieza: en Ghost chocarían (cambia el id)")
    if o.get("socio") != c["id"]:
        err.append("socio distinto del de la carpeta")
    if o.get("estado") not in ESTADOS:
        err.append("estado no válido: %s" % o.get("estado"))
    for k in o:
        if k in PROHIBIDOS:
            err.append("campo privado o personal en la ficha pública: %s" % k)
        elif k not in publicos and k not in meta:
            err.append("campo desconocido: %s" % k)
    if not str(o.get("nombre") or "").strip():
        err.append("falta el nombre de la empresa")
    if not str(o.get("municipio") or "").strip():
        err.append("falta el municipio")
    serv = {s["id"] for s in d["servicios"]}
    for s in o.get("servicios") or []:
        if s not in serv:
            err.append("servicio desconocido: %s" % s)
    veh = {v["id"] for v in d["vehiculos"]}
    for k, n in (o.get("flota") or {}).items():
        if k not in veh:
            err.append("vehículo desconocido: %s" % k)
        if not isinstance(n, int) or n < 0 or n > 5000:
            err.append("número de vehículos no válido en %s" % k)
    for cert in o.get("certificados") or []:
        if cert not in d["certificados"]:
            err.append("certificado desconocido: %s" % cert)
    for k in ("web", "logo_url"):
        if o.get(k) and not URL_OK.match(o[k]):
            err.append("%s debe empezar por https://" % k)
    if o.get("correo_empresa") and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", o["correo_empresa"]):
        err.append("correo de la empresa no válido")
    if o.get("telefono_empresa") and not (9 <= len(re.sub(r"\D", "", o["telefono_empresa"])) <= 15):
        err.append("teléfono de la empresa no válido")
    if o.get("desde") and not re.fullmatch(r"(18|19|20)\d{2}", str(o["desde"])):
        err.append("año de fundación no válido")
    if len(str(o.get("presentacion") or "").split()) > 120:
        err.append("la presentación pasa de 120 palabras")
    if o.get("estado") == "publicado":
        # Sin aprobación se publica con datos públicos; si consta la aprobación, constan las dos fechas.
        apr = [k for k in ("aprobada_at", "permiso_publicacion_at") if o.get(k)]
        if apr and len(apr) == 1:
            err.append("aprobación a medias: hacen falta aprobada_at y permiso_publicacion_at")
        for k in apr:
            if not FECHA.match(str(o.get(k) or "")[:10]):
                err.append("%s no es una fecha" % k)
        if o.get("es_autonomo") and not o.get("permiso_autonomo"):
            err.append("autónomo publicado sin su permiso expreso")
        if not o.get("fuentes"):
            err.append("publicada sin fuentes (de dónde sale cada dato)")
    for s in o.get("sello") or []:
        if s.get("tipo") not in SELLOS:
            err.append("sello desconocido: %s" % s.get("tipo"))
        if not (FECHA.match(str(s.get("desde") or "")) and FECHA.match(str(s.get("hasta") or ""))):
            err.append("sello sin fechas de vigencia")
        if not str(s.get("verificar") or "").startswith("https://"):
            err.append("sello sin enlace de verificación")
    return err


def sellos_vigentes(o, c, dia=None):
    """Sellos que se pueden pintar hoy: socio con sellos activos, ficha que no es de ejemplo y sello en vigor."""
    dia = dia or hoy()
    activo = c["movenbus"].get("sello_activo") or o.get("estado") == "ejemplo"
    if not activo:
        return []
    return [s for s in o.get("sello") or [] if s.get("tipo") in SELLOS and s.get("desde", "9999") <= dia <= s.get("hasta", "0000")]


def publicables(fichas, c):
    return [o for o in fichas if o.get("estado") == "publicado" and not validar(o, c)]


# ---------- piezas visuales ----------
def sello_svg(tipo, tam=148):
    """Sello en negativo (fondo oscuro, letra blanca, acento naranja de Movenbus). Accesible: role=img y título."""
    s = SELLOS[tipo]
    alto = round(tam * 62 / 180)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 62" width="%d" height="%d" role="img" aria-label="%s %s">'
            '<title>%s %s</title><rect x="1" y="1" width="178" height="60" rx="10" fill="#0b1b2b" stroke="#f26b1d" stroke-width="2"/>'
            '<circle cx="27" cy="31" r="15" fill="#f26b1d"/><path d="M19 31.5l5.5 5.5 11-12" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
            '<text x="50" y="27" fill="#fff" font-family="Inter,Arial,sans-serif" font-size="11" font-weight="600">%s</text>'
            '<text x="50" y="44" fill="#f26b1d" font-family="Inter,Arial,sans-serif" font-size="13" font-weight="800" letter-spacing=".3">%s</text></svg>') % (
        tam, alto, E(s["texto"]), E(s["por"]), E(s["texto"]), E(s["por"]), E(s["texto"]), E(s["por"]))


def ld(obj):
    return '<script type="application/ld+json">%s</script>' % json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def url_ficha(o, c):
    return "%s%s/" % (c["directorio"]["url"], o["id"])


def operador_ld(o, c):
    s = c["socio"]
    x = {"@context": "https://schema.org", "@type": "Organization", "name": o["nombre"], "url": o.get("web") or url_ficha(o, c),
         "address": {"@type": "PostalAddress", "addressLocality": o["municipio"], "addressRegion": "Andalucía", "addressCountry": "ES"},
         "memberOf": {"@type": "Organization", "name": s["nombre"], "url": s["web"]},
         "areaServed": o.get("zona") or o["municipio"], "mainEntityOfPage": url_ficha(o, c)}
    if o.get("nombre_comercial"):
        x["alternateName"] = o["nombre_comercial"]
    if o.get("desde"):
        x["foundingDate"] = str(o["desde"])
    if o.get("telefono_empresa"):
        x["telephone"] = o["telefono_empresa"]
    if o.get("correo_empresa"):
        x["email"] = o["correo_empresa"]
    if o.get("logo_url"):
        x["logo"] = o["logo_url"]
    nombres = {v["id"]: v["nombre"] for v in c["directorio"]["servicios"]}
    if o.get("servicios"):
        x["knowsAbout"] = [nombres[s] for s in o["servicios"] if s in nombres]
    return x


ESTILO = """<style>
.m-socios{--ms-fondo:#0b1b2b;--ms-tinta:#14213d;--ms-suave:#5b6474;--ms-linea:#dfe3ea;--ms-acento:%(acento)s;--ms-mtx:#0B5FFF;--ms-mb:#f26b1d;font-size:1rem;color:var(--ms-tinta)}
.m-socios *{box-sizing:border-box}
.m-socios .ms-cabecera{background:var(--ms-fondo);color:#fff;border-radius:12px;padding:22px 22px 18px;display:flex;flex-wrap:wrap;gap:14px 22px;align-items:center}
.m-socios .ms-marcas{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.m-socios .ms-marcas img{height:44px;width:auto;background:#fff;border-radius:6px;padding:4px 8px}
.m-socios .ms-mtx{font:800 20px/1 system-ui,sans-serif;letter-spacing:.06em}.m-socios .ms-mtx span{color:var(--ms-mb)}
.m-socios .ms-x{opacity:.6}
.m-socios .ms-socio{font:800 20px/1 system-ui,sans-serif;letter-spacing:.04em}
.m-socios .ms-lema{flex:1 1 260px;margin:0;color:#dbe4ef;font-size:.98rem;line-height:1.45}
.m-socios .respuesta-directa{font-size:1.05rem;line-height:1.55;margin:18px 0}
.m-socios .ms-rejilla{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px;margin:16px 0;padding:0;list-style:none}
.m-socios .ms-tarjeta{border:1px solid var(--ms-linea);border-radius:12px;padding:16px;display:flex;flex-direction:column;gap:8px;background:#fff}
.m-socios .ms-tarjeta h3{margin:0;font-size:1.1rem}
.m-socios .ms-tarjeta a{color:inherit;text-decoration:none}
.m-socios .ms-tarjeta a:hover h3,.m-socios .ms-tarjeta a:focus-visible h3{text-decoration:underline}
.m-socios .ms-lugar{color:var(--ms-suave);font-size:.9rem;margin:0}
.m-socios .ms-chips{display:flex;flex-wrap:wrap;gap:6px;margin:0;padding:0;list-style:none}
.m-socios .ms-chips li{font-size:.8rem;border:1px solid var(--ms-linea);border-radius:999px;padding:3px 9px;color:var(--ms-tinta)}
.m-socios .ms-ejemplo{display:inline-block;font-size:.75rem;font-weight:700;text-transform:uppercase;letter-spacing:.06em;background:#fff4ec;color:#7a3a10;border-radius:4px;padding:2px 6px}
.m-socios .ms-flota{width:100%%;border-collapse:collapse;font-size:.95rem}
.m-socios .ms-flota td,.m-socios .ms-flota th{border-bottom:1px solid var(--ms-linea);padding:8px 4px;text-align:left}
.m-socios .ms-flota td:last-child{text-align:right;font-variant-numeric:tabular-nums}
.m-socios .ms-boton{display:inline-flex;align-items:center;min-height:44px;padding:10px 18px;border-radius:22px;background:var(--ms-acento);color:#fff;text-decoration:none;font-weight:600;border:0;font:inherit;cursor:pointer}
.m-socios .ms-boton:focus-visible,.m-socios a:focus-visible,.m-socios input:focus-visible,.m-socios select:focus-visible,.m-socios textarea:focus-visible{outline:3px solid #FFE14D;outline-offset:2px}
.m-socios .ms-nota{font-size:.85rem;color:var(--ms-suave);line-height:1.45}
.m-socios .ms-sellos{display:flex;gap:10px;flex-wrap:wrap}
.m-socios form label{display:block;font-weight:600;margin:14px 0 4px}
.m-socios form input[type=text],.m-socios form input[type=email],.m-socios form input[type=tel],.m-socios form input[type=url],.m-socios form input[type=number],.m-socios form textarea{width:100%%;min-height:44px;padding:10px;border:1px solid #b9c1ce;border-radius:8px;font:inherit}
.m-socios fieldset{border:1px solid var(--ms-linea);border-radius:10px;padding:12px 14px;margin:16px 0}
.m-socios legend{font-weight:700;padding:0 6px}
.m-socios .ms-casilla{display:flex;gap:10px;align-items:flex-start;font-weight:400;margin:10px 0}
.m-socios .ms-casilla input{width:22px;height:22px;flex:none;margin-top:2px}
.m-socios .ms-opciones{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:2px 14px}
.m-socios .ms-num{display:grid;grid-template-columns:1fr 90px;gap:8px;align-items:center}
.m-socios .ms-trampa{position:absolute;left:-9999px}
.m-socios .ms-pie{margin-top:24px;border-top:1px solid var(--ms-linea);padding-top:12px}
.m-socios .ms-marcas img.ms-logo-neg{background:none;padding:0;height:46px}
.m-socios .ms-hero{position:relative;overflow:hidden;border-radius:18px;background:var(--ms-fondo);color:#fff;min-height:400px;padding:30px 30px 28px;display:flex;flex-direction:column;justify-content:flex-end;gap:12px}
.m-socios .ms-hero>img.ms-fondo{position:absolute;inset:0;z-index:0;width:100%%;height:100%%;object-fit:cover;object-position:70%% 60%%}
.m-socios .ms-hero::before{content:'';position:absolute;inset:0;z-index:1;background:linear-gradient(90deg,rgba(11,27,43,.92) 0%%,rgba(11,27,43,.8) 42%%,rgba(11,27,43,.1) 78%%)}
.m-socios .ms-hero>*:not(img){position:relative;z-index:2}
.m-socios .ms-hero .ms-marcas{margin-bottom:auto}
.m-socios .ms-sello-mini{display:inline-block;font:700 .72rem/1 system-ui,sans-serif;letter-spacing:.1em;text-transform:uppercase;background:var(--ms-acento);color:#fff;border-radius:6px;padding:6px 10px;align-self:flex-start}
.m-socios .ms-hero h2{margin:0;font-size:2.3rem;line-height:1.08;color:#fff;max-width:640px}
.m-socios .ms-hero p.ms-lema{flex:none;max-width:560px;font-size:1.05rem}
.m-socios .ms-hero .ms-boton{background:#ffa12d;color:#0b1b2b;font-weight:800;align-self:flex-start;font-family:system-ui,sans-serif}
.m-socios .ms-pasos{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:26px 0 8px;padding:0;list-style:none;counter-reset:paso}
.m-socios .ms-pasos li{background:#fff;border:1px solid var(--ms-linea);border-radius:14px;padding:18px 18px 16px;position:relative;font-family:system-ui,sans-serif}
.m-socios .ms-pasos li::before{counter-increment:paso;content:counter(paso);position:absolute;top:14px;right:16px;font:800 2.2rem/1 system-ui,sans-serif;color:var(--ms-linea)}
.m-socios .ms-pasos svg{width:44px;height:44px;display:block;margin-bottom:10px}
.m-socios .ms-pasos b{display:block;font-size:1.02rem;margin-bottom:4px;color:var(--ms-tinta)}
.m-socios .ms-pasos span{font-size:.9rem;color:var(--ms-suave);line-height:1.45}
.m-socios .ms-banda{display:grid;grid-template-columns:1.2fr 1fr;gap:22px;align-items:center;background:var(--ms-fondo);color:#fff;border-radius:16px;padding:22px 24px;margin:22px 0;font-family:system-ui,sans-serif}
.m-socios .ms-banda h3{margin:0 0 10px;color:#fff;font-size:1.15rem}
.m-socios .ms-banda .ms-chips li{border-color:rgba(255,255,255,.28);color:#e6eef5}
.m-socios .ms-banda .ms-nota{color:#b9c7d4;margin:10px 0 0}
.m-socios .ms-vacio{margin:16px 0;border:2px dashed var(--ms-linea);border-radius:14px;padding:22px;text-align:center;color:var(--ms-suave);font-family:system-ui,sans-serif}
.m-socios .ms-vacio b{display:block;color:var(--ms-tinta);font-size:1.05rem;margin-bottom:6px}
@media (max-width:760px){.m-socios .ms-pasos{grid-template-columns:1fr}.m-socios .ms-banda{grid-template-columns:1fr}.m-socios .ms-hero{min-height:300px;padding:22px 18px}.m-socios .ms-hero h2{font-size:1.7rem}.m-socios .ms-hero::before{background:linear-gradient(180deg,rgba(11,27,43,.55) 0%%,rgba(11,27,43,.93) 60%%)}}
@media (max-width:600px){.m-socios .ms-cabecera{padding:16px}}
</style>"""


def estilo(c):
    return ESTILO % {"acento": c["marca"]["acento"]}


def cabecera(c, titulo=None):
    s, m = c["socio"], c["marca"]
    return ('<header class="ms-cabecera"><div class="ms-marcas"><span class="ms-mtx" translate="no">MO<span>TICIAS</span></span><span class="ms-x" aria-hidden="true">×</span>'
            '%s</div><p class="ms-lema"><b>%s</b><br>%s</p></header>') % (
        logo(s), E(titulo or m["nombre_edicion"]), E(m["lema"]))


def heroe(c, titulo, lema=None, boton=None):
    """Portada visual: la ilustración del socio de fondo (`marca.portada`), las dos marcas, el título y una llamada."""
    s, m = c["socio"], c["marca"]
    if not str(m.get("portada") or "").startswith("https://"):
        return cabecera(c, titulo)
    return ('<header class="ms-hero"><img class="ms-fondo" src="%s" alt="" fetchpriority="high" onerror="this.remove()">'
            '<div class="ms-marcas"><span class="ms-mtx" translate="no">MO<span>TICIAS</span></span><span class="ms-x" aria-hidden="true">×</span>%s</div>'
            '<span class="ms-sello-mini">%s</span><h2>%s</h2><p class="ms-lema">%s</p>%s</header>') % (
        E(m["portada"]), logo(s), E(m["nombre_edicion"]), E(titulo), E(lema or m["lema"]),
        ('<a class="ms-boton" href="%s">%s →</a>' % (E(boton[0]), E(boton[1]))) if boton else "")


ICONOS = {
    "ficha": '<svg viewBox="0 0 48 48" aria-hidden="true"><rect x="8" y="6" width="32" height="36" rx="5" fill="%(a)s"/><rect x="14" y="14" width="20" height="3" rx="1.5" fill="#fff"/><rect x="14" y="21" width="14" height="3" rx="1.5" fill="#fff" opacity=".8"/><rect x="14" y="28" width="17" height="3" rx="1.5" fill="#fff" opacity=".8"/><circle cx="36" cy="36" r="9" fill="#ffa12d"/><path d="M32 36h8M36 32v8" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/></svg>',
    "sello": '<svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="22" r="15" fill="#0b1b2b"/><circle cx="24" cy="22" r="15" fill="none" stroke="#f26b1d" stroke-width="3"/><path d="M17 22.5l5 5 9-10" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/><path d="M16 34l-3 10 6-3 4 5 1-9M32 34l3 10-6-3-4 5-1-9" fill="#f26b1d"/></svg>',
    "mapa": '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M6 12l11-4 14 5 11-4v27l-11 4-14-5-11 4z" fill="%(a)s" opacity=".18"/><path d="M6 12l11-4 14 5 11-4v27l-11 4-14-5-11 4z" fill="none" stroke="%(a)s" stroke-width="2.4" stroke-linejoin="round"/><path d="M24 30s-7-7-7-12a7 7 0 0114 0c0 5-7 12-7 12z" fill="#ffa12d"/><circle cx="24" cy="18" r="2.6" fill="#fff"/></svg>',
}


def pasos(c):
    """Cómo funciona el directorio, en tres pasos con icono (sin cifras que no sean del propio directorio)."""
    a = c["marca"]["acento"]
    p = [("ficha", "Crea o corrige tu ficha", "Flota, servicios y zona de trabajo. Gratis para los socios de %s; la puedes corregir o retirar cuando quieras." % c["socio"]["nombre_corto"]),
         ("sello", "Movenbus la comprueba", "Si lo pides, Movenbus revisa lo que declaras y la ficha lleva su sello «Operador verificado por Movenbus», con fecha."),
         ("mapa", "Te encuentran", "Tu empresa sale en este directorio de MOTICIAS, junto a las noticias del sector en Málaga y Andalucía.")]
    return '<ol class="ms-pasos">%s</ol>' % "".join('<li>%s<b>%s</b><span>%s</span></li>' % (ICONOS[i] % {"a": E(a)}, E(t), E(x)) for i, t, x in p)


def logo(s):
    """Logotipo en negativo si el socio lo ha mandado (`logo_negativo_url`); si no, su nombre como marca de texto, nunca un
    logo en color sobre el fondo oscuro ni una imagen rota."""
    if s.get("logo_negativo_url"):
        return '<img class="ms-logo-neg" src="%s" alt="%s" loading="lazy" onerror="this.remove()">' % (E(s["logo_negativo_url"]), E(s["nombre_corto"]))
    return '<span class="ms-socio">%s</span>' % E(s["nombre_corto"])


def pie(c):
    return '<footer class="ms-pie ms-nota">%s <a href="%s">Cómo tratamos los datos</a>.</footer>' % (E(c["marca"]["pie"]), E(BASE + "privacidad/"))


def chips(ids, catalogo):
    n = {x["id"]: x["nombre"] for x in catalogo}
    return '<ul class="ms-chips">%s</ul>' % "".join("<li>%s</li>" % E(n.get(i, i)) for i in ids)


def total_flota(o):
    return sum(v for k, v in (o.get("flota") or {}).items() if k not in ("adaptado", "cero_emisiones"))


def tarjeta(o, c, enlazar=True):
    d = c["directorio"]
    cab = "<h3>%s</h3>" % E(o.get("nombre_comercial") or o["nombre"])
    if enlazar:
        cab = '<a href="%s">%s</a>' % (E(url_ficha(o, c)), cab)
    n = total_flota(o)
    lugar = E(o["municipio"]) + (" · %d vehículos" % n if n else "")
    sel = "".join(sello_svg(s["tipo"], 120) for s in sellos_vigentes(o, c))
    ej = '<span class="ms-ejemplo">Ficha de ejemplo</span>' if o.get("estado") == "ejemplo" else ""
    return '<li class="ms-tarjeta">%s%s<p class="ms-lugar">%s</p>%s%s</li>' % (
        ej, cab, lugar, chips((o.get("servicios") or [])[:5], d["servicios"]), '<div class="ms-sellos">%s</div>' % sel if sel else "")


def respuesta_directorio(fichas, c):
    n = len(fichas)
    if not n:
        return ("%s Todavía no hay fichas publicadas: las empresas socias de %s pueden crear o completar la suya gratis."
                % (c["directorio"]["entradilla"], c["socio"]["nombre_corto"]))
    veh = sum(total_flota(o) for o in fichas)
    muni = sorted({o["municipio"] for o in fichas})
    return "%s Hay %d %s, con %d vehículos declarados, en %s." % (
        c["directorio"]["entradilla"], n, "empresa" if n == 1 else "empresas", veh, ", ".join(muni[:6]) + ("…" if len(muni) > 6 else ""))


def directorio(fichas, c):
    d = c["directorio"]
    lista = sorted(fichas, key=lambda o: (o.get("estado") == "ejemplo", (o.get("nombre_comercial") or o["nombre"]).lower()))
    item = {"@context": "https://schema.org", "@type": "ItemList", "name": d["titulo"], "url": d["url"],
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": url_ficha(o, c), "name": o["nombre"]}
                                for i, o in enumerate(lista) if o.get("estado") == "publicado"]}
    vacio = ('<div class="ms-vacio"><b>Las primeras fichas, muy pronto</b>La redacción las prepara con datos públicos y cada empresa puede completarlas. '
             '<a href="%salta/">Adelántate y crea la tuya</a>.</div>' % E(d["url"])) if not lista else ""
    banda = ('<section class="ms-banda"><div><h3>Qué servicios puede mostrar cada empresa</h3>%s</div>'
             '<div>%s<p class="ms-nota">Así se ve el sello en las fichas que Movenbus ha comprobado.</p></div></section>'
             % (chips([x["id"] for x in d["servicios"]], d["servicios"]), sello_svg("verificado", 220)))
    h = ['<!--kg-card-begin: html-->', '<div class="m-socios">', estilo(c),
         heroe(c, d["titulo"], boton=(d["url"] + "alta/", "¿Eres socio? Crea la ficha de tu empresa")),
         '<p class="respuesta-directa">%s</p>' % E(respuesta_directorio([o for o in lista if o.get("estado") == "publicado"], c)),
         pasos(c), vacio,
         '<ul class="ms-rejilla">%s</ul>' % "".join(tarjeta(o, c) for o in lista) if lista else "", banda,
         '<p class="ms-nota">Los sellos de Movenbus dicen qué ha comprobado Movenbus y hasta cuándo; cada uno enlaza a su verificación. '
         'MOTICIAS no recomienda empresas: el directorio es un servicio a los socios de %s, y sus noticias no dependen de él.</p>' % E(c["socio"]["nombre_corto"]),
         pie(c), ld(item), '</div>', '<!--kg-card-end: html-->']
    return "\n".join(h)


def ficha(o, c):
    d = c["directorio"]
    filas = "".join("<tr><td>%s</td><td>%d</td></tr>" % (E(v["nombre"]), o["flota"][v["id"]]) for v in d["vehiculos"] if (o.get("flota") or {}).get(v["id"]))
    datos = []
    for k, t in (("municipio", "Sede"), ("zona", "Zona en la que trabaja"), ("desde", "Desde"), ("idiomas", "Idiomas a bordo")):
        if o.get(k):
            datos.append("<dt>%s</dt><dd>%s</dd>" % (t, E(", ".join(o[k]) if isinstance(o[k], list) else o[k])))
    contacto = []
    if o.get("web"):
        contacto.append('<a href="%s" rel="noopener">%s</a>' % (E(o["web"]), E(re.sub(r"^https://(www\.)?", "", o["web"]).rstrip("/"))))
    if o.get("telefono_empresa"):
        contacto.append('<a href="tel:%s">%s</a>' % (E(re.sub(r"[^\d+]", "", o["telefono_empresa"])), E(o["telefono_empresa"])))
    if o.get("correo_empresa"):
        contacto.append('<a href="mailto:%s">%s</a>' % (E(o["correo_empresa"]), E(o["correo_empresa"])))
    sel = sellos_vigentes(o, c)
    sel_html = "".join('<a href="%s" title="Comprobar este sello">%s</a><p class="ms-nota">%s hasta el %s.</p>' % (
        E(s["verificar"]), sello_svg(s["tipo"]), E(s.get("alcance") or SELLOS[s["tipo"]]["texto"]), E(fecha_larga(s["hasta"]))) for s in sel)
    nombre = o.get("nombre_comercial") or o["nombre"]
    resp = "%s es una empresa de transporte de viajeros en autobús con sede en %s%s, socia de %s.%s" % (
        nombre, o["municipio"], " (%s)" % o["zona"] if o.get("zona") else "", c["socio"]["nombre_corto"],
        " Declara %d vehículos." % total_flota(o) if total_flota(o) else "")
    act = o.get("actualizado_at") or o.get("aprobada_at")
    h = ['<!--kg-card-begin: html-->', '<div class="m-socios">', estilo(c), cabecera(c, d["titulo"]),
         '<span class="ms-ejemplo">Ficha de ejemplo · empresa inventada</span>' if o.get("estado") == "ejemplo" else "",
         '<p class="respuesta-directa">%s</p>' % E(resp),
         '<p>%s</p>' % E(o["presentacion"]) if o.get("presentacion") else "",
         '<h2>Servicios</h2>%s' % chips(o.get("servicios") or [], d["servicios"]),
         '<h2>Flota</h2><table class="ms-flota"><tbody>%s</tbody></table>' % filas if filas else "",
         '<h2>Datos</h2><dl>%s</dl>' % "".join(datos) if datos else "",
         '<h2>Certificados</h2>%s' % chips(o["certificados"], [{"id": x, "nombre": x} for x in d["certificados"]]) if o.get("certificados") else "",
         '<h2>Sellos de Movenbus</h2><div class="ms-sellos">%s</div>' % sel_html if sel_html else "",
         '<h2>Contacto de la empresa</h2><p>%s</p>' % " · ".join(contacto) if contacto else "",
         ('<p class="ms-nota">Ficha aprobada por la propia empresa%s. ¿Algo no está bien? <a href="%salta/?corregir=%s">Pide la corrección</a>.</p>' % (
             " el " + fecha_larga(act) if act else "", E(d["url"]), E(o["id"]))) if o.get("aprobada_at") else
         ('<p class="ms-nota">Ficha hecha por la redacción con datos públicos (%s)%s. Si eres de la empresa, '
          '<a href="%salta/?corregir=%s">corrígela, complétala o pide que se retire</a>.</p>' % (
             E(", ".join(dict.fromkeys(re.sub(r"^https?://(www\.)?", "", str(f.get("fuente") if isinstance(f, dict) else f)).split("/")[0] for f in (o.get("fuentes") or [])))),
             ", al día el " + fecha_larga(act) if act else "", E(d["url"]), E(o["id"]))),
         '<p><a href="%s">← Todos los operadores socios</a></p>' % E(d["url"]),
         pie(c), ld(operador_ld(o, c)) if o.get("estado") == "publicado" else "", '</div>', '<!--kg-card-end: html-->']
    return "\n".join(x for x in h if x)


def alta(c):
    d, f = c["directorio"], c["formulario"]
    serv = "".join('<label class="ms-casilla"><input type="checkbox" name="servicios" value="%s"> %s</label>' % (E(s["id"]), E(s["nombre"])) for s in d["servicios"])
    veh = "".join('<label class="ms-num"><span>%s</span><input type="number" min="0" max="5000" inputmode="numeric" name="flota_%s" aria-label="%s"></label>' % (
        E(v["nombre"]), E(v["id"]), E(v["nombre"])) for v in d["vehiculos"])
    cert = "".join('<label class="ms-casilla"><input type="checkbox" name="certificados" value="%s"> %s</label>' % (E(x), E(x)) for x in d["certificados"])
    perm = f["permisos"]
    casilla = lambda k, oblig=False: '<label class="ms-casilla"><input type="checkbox" name="permiso_%s"%s> %s</label>' % (k, " required" if oblig else "", E(perm[k]))  # noqa: E731
    h = ['<!--kg-card-begin: html-->', '<div class="m-socios">', estilo(c), heroe(c, "Crea la ficha de tu empresa", "Gratis para los socios de %s. La revisas antes de que salga y la corriges o retiras cuando quieras." % c["socio"]["nombre_corto"]), pasos(c),
         '<p class="respuesta-directa">Si tu empresa es socia de %s, rellena esto en cinco minutos. Te enviaremos la ficha para que la revises; '
         'puedes corregirla o retirarla cuando quieras. Es gratis.</p>' % E(c["socio"]["nombre_corto"]),
         '<form class="ms-alta" method="post" action="%s?a=alta&amp;socio=%s" data-t0="">' % (E(API), E(c["id"])),
         '<fieldset><legend>Tu empresa (lo que se publica)</legend>',
         '<label for="ms-nombre">Razón social *</label><input id="ms-nombre" type="text" name="nombre" required maxlength="200" autocomplete="organization">',
         '<label for="ms-comercial">Nombre comercial</label><input id="ms-comercial" type="text" name="nombre_comercial" maxlength="120">',
         '<label for="ms-muni">Municipio de la sede *</label><input id="ms-muni" type="text" name="municipio" required maxlength="120">',
         '<label for="ms-zona">Zona en la que trabajáis</label><input id="ms-zona" type="text" name="zona" maxlength="160" placeholder="Por ejemplo: Costa del Sol y Serranía de Ronda">',
         '<label for="ms-web">Web</label><input id="ms-web" type="url" name="web" maxlength="300" placeholder="https://">',
         '<label for="ms-tel">Teléfono de la empresa</label><input id="ms-tel" type="tel" name="telefono_empresa" maxlength="40">',
         '<label for="ms-correo-emp">Correo general de la empresa</label><input id="ms-correo-emp" type="email" name="correo_empresa" maxlength="200" placeholder="info@…">',
         '<label for="ms-desde">Año de fundación</label><input id="ms-desde" type="number" name="desde" min="1850" max="2100" inputmode="numeric">',
         '<label for="ms-pres">Presentación (hasta 120 palabras)</label><textarea id="ms-pres" name="presentacion" rows="4" maxlength="900"></textarea>',
         '<label class="ms-casilla"><input type="checkbox" name="es_autonomo"> Soy autónomo (persona física, no sociedad)</label>',
         '</fieldset><fieldset><legend>Servicios</legend><div class="ms-opciones">%s</div></fieldset>' % serv,
         '<fieldset><legend>Flota (número de vehículos de cada tipo)</legend>%s</fieldset>' % veh,
         '<fieldset><legend>Certificados</legend><div class="ms-opciones">%s</div></fieldset>' % cert,
         '<fieldset><legend>Para conocerte mejor (no se publica)</legend>',
         '<label for="ms-tecno">¿Qué programas usáis para gestionar, vender o localizar la flota?</label><input id="ms-tecno" type="text" name="tecnologia" maxlength="300">',
         '<label for="ms-cap">¿Tenéis capacidad libre que os gustaría vender?</label><input id="ms-cap" type="text" name="capacidad_libre" maxlength="300" placeholder="Por ejemplo: dos autocares entre semana en verano">',
         '</fieldset><fieldset><legend>Quién lo rellena (no se publica)</legend>',
         '<label for="ms-per">Tu nombre *</label><input id="ms-per" type="text" name="persona" required maxlength="120" autocomplete="name">',
         '<label for="ms-cargo">Cargo</label><input id="ms-cargo" type="text" name="cargo" maxlength="160" autocomplete="organization-title">',
         '<label for="ms-correo">Tu correo *</label><input id="ms-correo" type="email" name="correo" required maxlength="200" autocomplete="email">',
         '<label for="ms-movil">Teléfono</label><input id="ms-movil" type="tel" name="telefono" maxlength="40" autocomplete="tel">',
         '<input class="ms-trampa" type="text" name="web2" tabindex="-1" autocomplete="off" aria-hidden="true">',
         '</fieldset><fieldset><legend>Permisos</legend>', casilla("tratamiento", True), casilla("publicacion"), casilla("movenbus"), casilla("boletin"),
         '<p class="ms-nota">Responsable: Avionline S.L. (MOTICIAS). Usamos estos datos para preparar tu ficha y, solo si lo marcas, para publicarla, '
         'para enviarte la edición o para comunicarlos a Movenbus. Nada se vende a terceros. Puedes pedir acceso, corrección o baja respondiendo a cualquier correo nuestro. '
         '<a href="%sprivacidad/">Información completa</a>.</p></fieldset>' % E(BASE),
         '<p><button class="ms-boton" type="submit">Enviar para revisar</button></p><p class="ms-resultado" role="status" aria-live="polite"></p></form>',
         ALTA_JS, pie(c), '</div>', '<!--kg-card-end: html-->']
    return "\n".join(h)


ALTA_JS = """<script>(function(){var f=document.querySelector('.m-socios form.ms-alta');if(!f)return;var t0=Date.now();
f.addEventListener('submit',function(ev){ev.preventDefault();var d={},fd=new FormData(f);fd.forEach(function(v,k){if(d[k]===undefined)d[k]=v;else d[k]=[].concat(d[k],v)});
['servicios','certificados'].forEach(function(k){if(d[k]&&!Array.isArray(d[k]))d[k]=[d[k]]});d.t=Math.round((Date.now()-t0)/1000);
var r=f.querySelector('.ms-resultado'),b=f.querySelector('button[type=submit]');b.disabled=true;r.textContent='Enviando…';
fetch(f.action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)}).then(function(x){return x.json().then(function(j){return[x.ok,j]})})
.then(function(a){r.textContent=a[0]?a[1].mensaje:(a[1].error||'No se ha podido enviar.');if(a[0])f.reset();b.disabled=false})
.catch(function(){r.textContent='No se ha podido enviar. Escríbenos a redaccion@moticias.com.';b.disabled=false})});})();</script>"""


# ---------- formulario «Crear la ficha» → base privada ----------
_ORIGEN = {}


def _t(d, k, n):
    return " ".join(str(d.get(k) or "").split())[:n]


def _si(x):
    return x is True or str(x).lower() in ("1", "true", "on", "si", "sí")


def slug(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\b(s\.?\s?l\.?u?|s\.?\s?a\.?|s\.?\s?coop\.?)\b\.?", " ", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:80] or "operador"


def recibir(d, ip, socio="apetam", c=None, bd=None):
    """Envío de «Crear la ficha» → operadores_envios (estado `recibido`) y sus permisos. Nunca publica. Devuelve (HTTP, cuerpo)."""
    c = c or config(socio)
    f, dr = c["formulario"], c["directorio"]
    if d.get("web2"):
        return 200, {"ok": True, "mensaje": "Gracias. Te escribiremos con la ficha para que la revises."}
    try:
        seg = int(d.get("t") or 0)
    except (TypeError, ValueError):
        seg = 0
    if seg < f["segundos_minimos"]:
        return 400, {"error": "Revisa los datos y vuelve a enviarlo dentro de unos segundos."}
    if not _si(d.get("permiso_tratamiento")):
        return 400, {"error": "Sin el permiso de tratamiento no podemos preparar la ficha."}
    fi = {k: _t(d, k, n) for k, n in (("nombre", 200), ("nombre_comercial", 120), ("municipio", 120), ("zona", 160), ("web", 300),
                                      ("telefono_empresa", 40), ("correo_empresa", 200), ("desde", 4), ("presentacion", 900))}
    fi = {k: v for k, v in fi.items() if v}
    fi["servicios"] = [s for s in (d.get("servicios") or []) if s in {x["id"] for x in dr["servicios"]}]
    fi["certificados"] = [s for s in (d.get("certificados") or []) if s in dr["certificados"]]
    flota = {}
    for v in dr["vehiculos"]:
        try:
            n = int(d.get("flota_" + v["id"]) or 0)
        except (TypeError, ValueError):
            n = 0
        if 0 < n <= 5000:
            flota[v["id"]] = n
    fi["flota"] = flota
    if fi.get("web") and "://" not in fi["web"]:
        fi["web"] = "https://" + fi["web"]
    pr = {"tecnologia": _t(d, "tecnologia", 300), "capacidad_libre": _t(d, "capacidad_libre", 300)}
    per = {"nombre": _t(d, "persona", 120), "cargo": _t(d, "cargo", 160), "correo": _t(d, "correo", 200).lower(), "telefono": _t(d, "telefono", 40)}
    faltan = [n for k, n in (("nombre", "razón social"), ("municipio", "municipio")) if not fi.get(k)]
    faltan += [n for k, n in (("nombre", "tu nombre"), ("correo", "tu correo")) if not per[k]]
    if faltan:
        return 400, {"error": "Falta: " + ", ".join(faltan) + "."}
    prueba = dict(fi, id=slug(fi["nombre_comercial"] if fi.get("nombre_comercial") else fi["nombre"]), socio=c["id"], estado="borrador")
    errores = [e for e in validar(prueba, c) if not e.startswith("el fichero")]
    if errores:
        return 400, {"error": "Revisa: " + "; ".join(errores) + "."}
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", per["correo"]):
        return 400, {"error": "Tu correo no es válido."}
    if per["telefono"] and not (9 <= len(re.sub(r"\D", "", per["telefono"])) <= 15):
        return 400, {"error": "Tu teléfono no es válido."}
    huella = hashlib.sha256(("%s|%s" % (ip or "?", hoy())).encode()).hexdigest()[:40]
    t = time.time()
    _ORIGEN[huella] = [x for x in _ORIGEN.get(huella, []) if t - x < 86400] + [t]
    if len(_ORIGEN[huella]) > f["maximo_por_origen_dia"]:
        return 429, {"error": "Has enviado muchas fichas hoy. Escríbenos a redaccion@moticias.com."}
    if bd is None:
        import bd as bd  # noqa: PLC0415
    if not bd.configurada():
        return 503, {"error": "El formulario no está disponible ahora mismo. Escríbenos a redaccion@moticias.com."}
    marca = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    textos = {k: {"texto": f["permisos"][k], "marcado": k == "tratamiento" or _si(d.get("permiso_" + k))} for k in f["permisos"]}
    try:
        fila = bd.insertar("operadores_envios", {
            "socio": c["id"], "estado": "recibido", "operador_id": prueba["id"], "ficha": fi, "privado": pr, "nombre": per["nombre"],
            "cargo": per["cargo"] or None, "correo": per["correo"], "telefono": per["telefono"] or None, "es_autonomo": _si(d.get("es_autonomo")),
            "permisos_texto": textos, "huella_origen": huella, "historial": [{"cuando": marca, "quien": "formulario", "que": "recibido"}]})[0]
        apuntes = [{"operador_id": prueba["id"], "permiso": k, "dado": True, "texto": textos[k]["texto"], "quien": "formulario", "envio_id": fila["id"]}
                   for k in ("publicacion", "movenbus", "boletin") if textos[k]["marcado"]]
        if apuntes:
            bd.insertar("operadores_permisos", apuntes)
    except bd.ErrorBD as e:
        return 502, {"error": "No hemos podido guardarlo (%s). Escríbenos a redaccion@moticias.com." % e}
    return 200, {"ok": True, "id": fila["id"], "operador": prueba["id"],
                 "mensaje": "Recibido. Preparamos la ficha y te la enviamos para que la revises; no se publica nada sin tu aprobación."}


# ---------- maqueta sin Ghost ----------
def _pagina(titulo, cuerpo):
    return ('<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="robots" content="noindex"><title>%s</title><style>body{margin:0;font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;'
            'background:#f6f7f9;color:#14213d}main{max-width:980px;margin:0 auto;padding:18px}h1,h2{font-family:Georgia,"Times New Roman",serif}'
            'a{color:#0B5FFF}.maq{background:#0B1F3A;color:#fff;font-size:.85rem;padding:8px 14px}.maq a{color:#FFE14D;margin-right:12px}'
            'img{max-width:100%%}</style></head><body><div class="maq">MAQUETA · datos de ejemplo · <a href="index.html">Edición</a><a href="socios.html">Socios</a>'
            '<a href="alta.html">Crear ficha</a><a href="sellos.html">Sellos</a></div><main>%s</main></body></html>') % (E(titulo), cuerpo)


def corta(t, n):
    t = " ".join(str(t or "").split())
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def edicion_maqueta(c, hasta=None):
    """Vista previa de la página /apetam/ con las piezas reales que pasan el filtro (la real la genera `ediciones-co-branded`)."""
    import selector as S
    with open(os.path.join(ROOT, c["boletin"]["perfil"]), encoding="utf-8") as f:
        perfil = json.load(f)
    perfil["filters"]["days"] = 45
    sel = S.seleccionar(perfil, hasta=hasta, base_url=BASE)
    arts = sel["articles"]
    malaga = [x.lower() for x in c["edicion"]["secciones"][0]["palabras"]]
    def es_malaga(a):  # noqa: E306
        t = (a.get("title", "") + " " + a.get("summary", "")).lower()
        return any(p in t for p in malaga)
    arts.sort(key=lambda a: (not es_malaga(a), a.get("date", "")), reverse=False)
    arts = [a for a in arts if es_malaga(a)] + sorted([a for a in arts if not es_malaga(a)], key=lambda a: a.get("date", ""), reverse=True)
    lis = "".join('<li class="ms-tarjeta"><p class="ms-lugar">%s</p><a href="%s"><h3>%s</h3></a><p>%s</p></li>' % (
        E(fecha_larga(a["date"])), E(a.get("url") or BASE), E(a["title"]), E(corta(a.get("summary", ""), 220))) for a in arts)
    resp = ("Las noticias de MOTICIAS sobre autobuses, autocares, transporte público y a la demanda que importan a las empresas de Málaga y Andalucía: "
            "concesiones, contratos, transporte escolar y normativa. Cada día, con fuente primaria y redacción independiente. Hoy hay %d piezas en la selección." % len(arts))
    sub = ('<div class="ms-tarjeta" style="margin-top:18px"><h3>Recíbela por correo</h3><p>Un resumen a la semana. Sin publicidad de terceros.</p>'
           '<form data-members-form="subscribe"><input type="hidden" data-members-label value="%s"><label for="m-c">Tu correo</label>'
           '<input id="m-c" type="email" data-members-email required placeholder="tu@empresa.es"><label class="ms-casilla"><input type="checkbox" required> '
           'Acepto recibir la edición «Moticias Apetam». Puedo darme de baja con un clic en cada envío.</label><button class="ms-boton" type="submit">Suscribirme</button></form></div>') % E(c["edicion"]["etiqueta_origen"])
    cuerpo = "\n".join(['<div class="m-socios">', estilo(c), cabecera(c), '<p class="respuesta-directa">%s</p>' % E(resp),
                        '<p><a class="ms-boton" href="socios.html">Operadores socios de %s</a></p>' % E(c["socio"]["nombre_corto"]),
                        '<ul class="ms-rejilla">%s</ul>' % lis, sub, pie(c), '</div>'])
    return cuerpo, len(arts)


def maqueta(destino, socio="apetam", hasta=None):
    c = config(socio)
    os.makedirs(destino, exist_ok=True)
    fichas = cargar(socio)
    try:  # la página real de la edición es de `ediciones-co-branded`; sin ella, una vista previa con el selector
        import ediciones_especiales as ES
        v = ES.vertical()
        e = next(x for x in ES.ediciones(v) if x["slug"] == c["edicion"]["slug"])
        ps = ES.piezas_de(e, ES.indice_piezas())
        ed, n = ES.construir(e, ps)["html"].replace(c["directorio"]["url"], "socios.html"), len(ps)
    except Exception:  # noqa: BLE001
        ed, n = edicion_maqueta(c, hasta)
    ficheros = {"index.html": _pagina("Moticias Apetam", ed),
                "socios.html": _pagina("Operadores socios", directorio(fichas, c).replace('href="%s' % c["directorio"]["url"], 'href="socio-')),
                "alta.html": _pagina("Crea la ficha de tu empresa", alta(c))}
    for o in fichas:
        ficheros["socio-%s.html" % o["id"]] = _pagina(o["nombre"], ficha(o, c))
    ficheros["sellos.html"] = _pagina("Sellos de Movenbus", '<div class="m-socios">%s%s<h1>Los tres sellos de Movenbus</h1>%s<p class="ms-nota">Reglas: docs/movenbus/sello.md. '
                                      'Nacen apagados: no se pinta ninguno en una ficha real hasta que Rainer apruebe las reglas.</p></div>' % (
                                          estilo(c), cabecera(c, "Sellos de Movenbus"),
                                          "".join('<h2>%s %s</h2>%s' % (E(v["texto"]), E(v["por"]), sello_svg(k, 260)) for k, v in SELLOS.items())))
    # Los enlaces de las tarjetas apuntan a socio-<id>/ en la maqueta: se quita la barra final.
    for k, v in ficheros.items():
        v = re.sub(r'href="socio-([a-z0-9-]+)/"', r'href="socio-\1.html"', v).replace('href="socio-alta/"', 'href="alta.html"')
        v = v.replace('href="%s"' % c["directorio"]["url"], 'href="socios.html"').replace('href="%salta/' % c["directorio"]["url"], 'href="alta.html')
        with open(os.path.join(destino, k), "w", encoding="utf-8") as f:
            f.write(v)
    return sorted(ficheros), n


# ---------- Ghost ----------
def huella(socio):
    """Huella de lo que se publicaría (páginas y fichas): el cron solo rehace Ghost si cambia."""
    import hashlib
    c = config(socio)
    pub = publicables(cargar(socio, incluir_ejemplos=False), c)
    txt = directorio(pub, c) + alta(c) + "".join(ficha(o, c) for o in pub) + json.dumps([o.get("estado") for o in cargar(socio, incluir_ejemplos=False)])
    return hashlib.sha256(txt.encode("utf-8")).hexdigest()[:16]


def rutas_activas(socio, base_url, admin_key):
    """¿Tiene Ghost ya las rutas del directorio? Sin ellas, las fichas saldrían en la portada: no se publican."""
    import ghost_publish as G
    import urllib.request
    try:
        r = urllib.request.urlopen(urllib.request.Request(G.admin_base(base_url.rstrip("/")) + "/ghost/api/admin/settings/routes/yaml/",
                                                          headers={"Authorization": "Ghost " + G.ghost_token(admin_key), "Accept-Version": "v5.0"}), timeout=30)
        return ("tag:hash-%s-socio" % socio) in r.read().decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return False


def socios_activos():
    """Socios cuyo directorio se publica: los que ya no están en «propuesta» (decisión de Rainer, 05-12-2026: el prototipo sale ya)."""
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "verticals", "socios", "*.json"))):
        c = json.load(open(f, encoding="utf-8"))
        if c.get("estado") in ("prototipo", "activa"):
            out.append(os.path.basename(f)[:-5])
    return out


def al_dia(base_url, admin_key):
    """Cron ghost_al_dia: rehace en Ghost el directorio de cada socio activo si cambió su huella."""
    import ghost_publish as G
    tok, b = G.ghost_token(admin_key), G.admin_base(base_url.rstrip("/"))
    res = {}
    for socio in socios_activos():
        h = huella(socio)
        st, r = G.api("GET", "%s/ghost/api/admin/pages/slug/%s-socios/?formats=html&fields=id,html" % (b, socio), tok)
        actual = ((r or {}).get("pages") or [{}])[0].get("html", "") if st == 200 else ""
        rutas = rutas_activas(socio, base_url, admin_key)
        marca = 'data-huella="%s-%d"' % (h, int(rutas))
        if marca in actual:
            res[socio] = "al día"
            continue
        r = publicar(socio, base_url, admin_key, marca=marca, con_fichas=rutas)
        res[socio] = [x[0] for x in r]
    return res


def publicar(socio, base_url, admin_key, marca="", con_fichas=True):
    """Páginas «<socio>-socios» y «<socio>-socios-alta» y una entrada por ficha publicada (etiqueta interna #<socio>-socio).
    Una ficha retirada vuelve a borrador en Ghost; nunca se borra. Las rutas están en ghost/routes.yaml; sin ellas
    (con_fichas=False) solo salen las dos páginas, para que ninguna ficha aparezca en la portada."""
    import ghost_publish as G
    c = config(socio)
    fichas = cargar(socio, incluir_ejemplos=False)
    pub = publicables(fichas, c)
    tok, b = G.ghost_token(admin_key), G.admin_base(base_url.rstrip("/"))
    res = []

    def up(tipo, obj):
        st, f = G.api("GET", "%s/ghost/api/admin/%s/slug/%s/?fields=id,updated_at" % (b, tipo, obj["slug"]), tok)
        p = dict(obj, status="published")
        if st == 200 and f.get(tipo):
            p["updated_at"] = f[tipo][0]["updated_at"]
            return G.api("PUT", "%s/ghost/api/admin/%s/%s/?source=html" % (b, tipo, f[tipo][0]["id"]), tok, {tipo: [p]})
        return G.api("POST", "%s/ghost/api/admin/%s/?source=html" % (b, tipo), tok, {tipo: [p]})

    d = c["directorio"]
    dir_html = directorio(pub if con_fichas else [], c)
    if marca:
        dir_html = dir_html.replace('<div class="m-socios">', '<div class="m-socios" %s>' % marca, 1)
    res.append(up("pages", {"slug": "%s-socios" % socio, "title": d["titulo"], "html": dir_html, "custom_excerpt": d["entradilla"][:300]}))
    res.append(up("pages", {"slug": "%s-socios-alta" % socio, "title": "Crea la ficha de tu empresa", "html": alta(c),
                            "custom_excerpt": "Ficha gratuita para las empresas socias de %s." % c["socio"]["nombre_corto"]}))
    for o in (pub if con_fichas else []):
        res.append(up("posts", {"slug": o["id"], "title": o.get("nombre_comercial") or o["nombre"], "html": ficha(o, c),
                                "tags": [{"name": "#%s-socio" % socio}], "custom_excerpt": (o.get("presentacion") or "")[:300] or None}))
    for o in fichas:
        if o.get("estado") == "retirado":
            st, f = G.api("GET", "%s/ghost/api/admin/posts/slug/%s/?fields=id,updated_at,status" % (b, o["id"]), tok)
            if st == 200 and f.get("posts") and f["posts"][0]["status"] == "published":
                res.append(G.api("PUT", "%s/ghost/api/admin/posts/%s/" % (b, f["posts"][0]["id"]), tok,
                                 {"posts": [{"status": "draft", "updated_at": f["posts"][0]["updated_at"]}]}))
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("orden", choices=["validar", "html", "sello", "maqueta", "publicar"])
    ap.add_argument("que", nargs="?")
    ap.add_argument("--socio", default="apetam")
    ap.add_argument("--hasta")
    a = ap.parse_args()
    c = config(a.socio)
    if a.orden == "validar":
        mal = 0
        for o in cargar(a.socio):
            e = validar(o, c)
            print("%-40s %s" % (o["_fichero"], "bien" if not e else "MAL: " + "; ".join(e)))
            mal += bool(e)
        print("%d fichas, %d con problemas" % (len(cargar(a.socio)), mal))
        sys.exit(1 if mal else 0)
    if a.orden == "sello":
        print(sello_svg(a.que or "verificado"))
    elif a.orden == "html":
        fichas = cargar(a.socio)
        if a.que == "directorio":
            print(directorio(fichas, c))
        elif a.que == "alta":
            print(alta(c))
        else:
            o = next((x for x in fichas if x["id"] == a.que), None)
            if not o:
                sys.exit("No hay ficha «%s»" % a.que)
            print(ficha(o, c))
    elif a.orden == "maqueta":
        fs, n = maqueta(a.que or os.path.join(ROOT, "work", "maqueta-" + a.socio), a.socio, a.hasta)
        print("Maqueta con %d páginas y %d piezas en la edición: %s" % (len(fs), n, ", ".join(fs)))
    elif a.orden == "publicar":
        url, key = os.environ.get("GHOST_URL"), os.environ.get("GHOST_ADMIN_KEY")
        if not (url and key):
            sys.exit("Faltan GHOST_URL y GHOST_ADMIN_KEY")
        for st, r in publicar(a.socio, url, key):
            print(st)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Página pública de moticias.com/suscriptores/ (Transport IQ by movo; cambio transport-iq-suscriptores, 22-12-2026).

Cuenta qué hay dentro, enseña los recuentos del día y tres cifras con su fuente, y lleva al alta de
app.moticias.com/suscriptores/. No recoge ningún dato. Solo se publica con
`verticals/movilidad.json → transport_iq.activo: true` (encendida el 23-12-2026 con el sí de Rainer). El cron `ghost_al_dia` la rehace cuando
cambia su huella (una vez al día, con la lectura nueva); nunca la borra.

  python3 -I src/ghost_iq.py paquete.json      # vista previa en work/iq/suscriptores.html, con la lectura de ese fichero
"""
import datetime
import hashlib
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iq as IQ  # noqa: E402
from ghost_legales import MESES, fecha_larga  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://www.moticias.com"
E = html.escape

RESPUESTA = ("Transport IQ es la lectura diaria del transporte de viajeros en autobús en España: concursos abiertos, normas nuevas, costes, "
             "demanda y lo que pasa fuera y acaba llegando. Cada mañana reúne datos de fuentes oficiales, dice cuáles se salen de lo normal y "
             "qué significan para ti. Mientras dure la prueba, la suscripción es gratuita y sin tarjeta.")
DENTRO = [
    ("Licitaciones", "Los concursos abiertos de transporte escolar, laboral, discrecional y público, con su importe, su comunidad y los días que quedan."),
    ("Nuevas regulaciones", "Lo que publica el BOE para el sector y las normas en vigor, con el enlace a cada texto oficial."),
    ("Costes", "Cuánto cuesta un autocar con el gasóleo de esta semana, y una calculadora para poner tus propios kilómetros, horas y salarios."),
    ("Demanda", "Viajeros por tipo de servicio, noches de hotel y puestos sin cubrir, comparados con su propia historia."),
    ("Lo que pasa fuera", "Petróleo, gas, caucho, aranceles, cadenas de suministro y riesgo geopolítico: lo que hoy es noticia y mañana es coste."),
    ("Informes", "Un informe del sector a tu medida, que se compone al momento con la lectura del día y se guarda en PDF."),
]
QUIEN = [
    ("Operadores de autobús", "A qué concurso llegas a tiempo y cuánto te cuesta de verdad el servicio."),
    ("Administraciones", "Por qué un contrato se queda desierto y qué pasa con los que se parecen al tuyo."),
    ("Prestadores de servicios y tecnología", "Qué va a necesitar el sector y cuándo sale a concurso."),
    ("Fabricantes y concesionarios", "Qué autobuses entran en España, de qué país vienen y qué flotas toca renovar."),
    ("Empresas, colegios y agencias que contratan autobuses", "Qué hay detrás del precio que te dan."),
]
PREGUNTAS = [
    ("¿Cuánto cuesta?", "Nada mientras dure la prueba, y no pedimos tarjeta. Si algún día pasa a ser de pago, te avisaremos antes y no te cobraremos sin tu sí."),
    ("¿Por qué pedís tantos datos?", "Porque la suscripción es para profesionales y lo que ves cambia según quién eres. Con tu empresa, tu cargo y tus intereses "
     "ordenamos la información y decidimos qué añadir. No vendemos tus datos y puedes darte de baja cuando quieras."),
    ("¿De dónde salen los datos?", "De fuentes oficiales: Boletín Oficial del Estado, Plataforma de Contratación del Sector Público, INE, Eurostat, "
     "ministerios y bancos centrales, entre otras. Cada dato lleva su fuente, su fecha y su enlace."),
    ("¿Lo escribe una inteligencia artificial?", "No. Los indicadores y los modelos se calculan con reglas fijas que puedes leer en «Método». No predicen ni opinan: "
     "ordenan datos públicos y dicen qué confianza merecen."),
    ("¿Sirve como asesoría?", "No. Es información, no asesoría legal ni fiscal. Antes de decidir, consulta con tu profesional."),
]
CSS = (
    ".mtx-iqp{--b:#12329b;--r:#f8b0c9;--t:#10182f;--s:#4c5670;--l:#d6dcec;--f:#f4f6fc;color:var(--t);font:17px/1.55 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif}"
    ".mtx-iqp *{box-sizing:border-box}.mtx-iqp p{margin:0 0 12px;font:inherit}"
    ".mtx-iqp h2,.mtx-iqp h3{font-family:inherit;color:inherit;letter-spacing:-.02em;text-transform:none}"
    ".mtx-iqp .q-portada{background:var(--b);color:#fff;border-radius:18px;padding:clamp(26px,5vw,56px);display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:36px;align-items:center;overflow:hidden}"
    ".mtx-iqp .q-nuevo{display:inline-block;background:var(--r);color:#3a0a1e;font-size:14px;line-height:1;font-weight:800;padding:8px 13px;border-radius:999px;margin:0 0 18px}"
    ".mtx-iqp h2.q-t{font-size:clamp(40px,6.4vw,72px);line-height:.98;font-weight:800;margin:0 0 16px;color:#fff}.mtx-iqp h2.q-t i{display:block;font-size:.42em;font-weight:500;margin-top:8px}"
    ".mtx-iqp .q-portada p{font-size:19px;color:#dfe6fb;max-width:34em}"
    ".mtx-iqp a.q-si{display:inline-block;background:var(--r);color:#3a0a1e!important;font-weight:800;font-size:18px;line-height:1.2;text-decoration:none;padding:16px 26px;border-radius:10px;margin:10px 0 12px}"
    ".mtx-iqp a.q-si:hover{background:#fff}.mtx-iqp .q-portada small,.mtx-iqp .q-fin small{display:block;font-size:14px;color:#dfe6fb}"
    ".mtx-iqp .q-foto{margin:0 calc(-1*clamp(26px,5vw,56px)) calc(-1*clamp(26px,5vw,56px)) 0;align-self:end}.mtx-iqp .q-foto img{display:block;width:100%;margin:0;border-radius:12px 0 0 0;box-shadow:0 20px 60px rgba(0,0,0,.35)}"
    ".mtx-iqp .q-resp{font-size:20px;line-height:1.5;margin:34px 0 0;max-width:42em}"
    ".mtx-iqp .q-n{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px;margin:32px 0 0}.mtx-iqp .q-n>div{border-top:3px solid var(--b);padding-top:12px}"
    ".mtx-iqp .q-n b{display:block;font-size:clamp(24px,3.6vw,38px);line-height:1.05;letter-spacing:-.03em;font-weight:800}.mtx-iqp .q-n span{display:block;margin-top:6px;line-height:1.35}.mtx-iqp .q-n small{display:block;color:var(--s);font-size:14px;margin-top:4px}"
    ".mtx-iqp h3.q-h{font-size:clamp(26px,3.6vw,36px);line-height:1.1;font-weight:800;margin:56px 0 18px}"
    ".mtx-iqp .q-d{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 36px;margin:0;padding:0;list-style:none}.mtx-iqp .q-d li{border-top:1px solid var(--l);padding:16px 0;margin:0}"
    ".mtx-iqp .q-d b{display:block;font-size:19px;letter-spacing:-.01em}.mtx-iqp .q-d span{color:var(--s)}"
    ".mtx-iqp .q-m{color:var(--s);font-size:15px;margin-top:18px}.mtx-iqp .q-m a{color:var(--b);text-decoration:underline}"
    ".mtx-iqp details{border-top:1px solid var(--l);padding:14px 0}.mtx-iqp details:last-of-type{border-bottom:1px solid var(--l)}.mtx-iqp summary{cursor:pointer;font-weight:700;font-size:18px}.mtx-iqp details p{margin:10px 0 0;max-width:42em}"
    ".mtx-iqp .q-fin{background:var(--b);color:#fff;border-radius:18px;padding:clamp(26px,4vw,44px);margin:56px 0 0}.mtx-iqp .q-fin h3{color:#fff;font-size:clamp(26px,3.6vw,36px);line-height:1.1;margin:0 0 6px}"
    "@media(max-width:760px){.mtx-iqp .q-portada{grid-template-columns:minmax(0,1fr);gap:22px}.mtx-iqp .q-foto{margin-left:0}.mtx-iqp .q-d{grid-template-columns:minmax(0,1fr)}"
    ".mtx-iqp .q-n{gap:14px}.mtx-iqp .q-n span{font-size:15px}.mtx-iqp a.q-si{display:block;text-align:center}}"
)


def numero(x, decimales=0):
    """Número como se escribe en España: coma decimal y punto de millar, también en cuatro cifras."""
    return "{:,.{}f}".format(x, decimales).translate(str.maketrans(",.", ".,"))


def cuando(iso):
    d = datetime.date.fromisoformat((iso + "-01")[:10])
    return "%s de %d" % (MESES[d.month - 1], d.year)


def _cifra(c):
    unidad = c["unidad"]
    valor = numero(c["valor"], c["decimales"]) + (" " + unidad if unidad else "")
    cambio = "%s%s %s en un año" % ("+" if c["variacion"] >= 0 else "", numero(c["variacion"], 1), "puntos" if c["variacion_en"] == "puntos" else "%")
    return "<div><b>%s</b><span>%s</span><small>%s · %s<br>Fuente: %s</small></div>" % (E(valor), E(c["nombre"]), E(cambio), E(cuando(c["fecha"])), E(c["fuente"]))


def construir(muestra, c=None):
    """La página como diccionario de Ghost (title, slug, html, metadatos)."""
    from ediciones_especiales import CSS_CABECERA, JS_CABECERA, _ld
    c = c or IQ.config()
    r, slug = c["recuadro"], c["pagina"]
    alta = "%s/%s/?de=pagina#puerta" % (c["aplicacion"], slug)
    boton = '<a class="q-si" href="%s">%s</a><small>%s</small>' % (E(alta), E(r["boton"]), E(r["nota"]))
    titulo = "%s %s" % (r["titulo"], r["marca"])
    cuerpo = (
        '<section class="q-portada"><div><span class="q-nuevo">%s</span><h2 class="q-t">%s <i>%s</i></h2><p>%s. %s.</p>%s</div>'
        '<div class="q-foto"><img src="%s/%s/panel.webp" width="1280" height="900" alt="El panel de Transport IQ: lo que se mueve hoy en el transporte de viajeros" fetchpriority="high"></div></section>'
        % (E(r["nuevo"]), E(r["titulo"]), E(r["marca"]), E(", ".join([r["temas"][0]] + [t.lower() for t in r["temas"][1:-1]]) + " y " + r["temas"][-1].lower()), E(r["ritmo"]), boton, E(c["aplicacion"]), slug)
        + '<p class="q-resp">%s</p>' % E(RESPUESTA)
        + '<h3 class="q-h">Hoy, sin entrar</h3><div class="q-n">%s</div>' % "".join(_cifra(x) for x in muestra["cifras"])
        + '<p class="q-m">Lectura del %s. Dentro hay %d indicadores, %d concursos abiertos y %d normas en vigor.</p>'
        % (E(fecha_larga(muestra["dia"])), muestra["indicadores"], muestra["concursos"], muestra["normas"])
        + '<h3 class="q-h">Qué encuentras dentro</h3><ul class="q-d">%s</ul>' % "".join("<li><b>%s</b><span>%s</span></li>" % (E(a), E(b)) for a, b in DENTRO)
        + '<h3 class="q-h">Para quién es</h3><ul class="q-d">%s</ul>' % "".join("<li><b>%s</b><span>%s</span></li>" % (E(a), E(b)) for a, b in QUIEN)
        + '<h3 class="q-h">Preguntas</h3>' + "".join("<details><summary>%s</summary><p>%s</p></details>" % (E(a), E(b)) for a, b in PREGUNTAS)
        + '<section class="q-fin"><h3>%s</h3><p>%s</p>%s</section>' % (E(titulo), E(c["aviso_prueba"]), boton)
        + '<p class="q-m">Transport IQ lo hace MOVO y se entra desde MOTICIAS; las dos son de Avionline S.L. Qué hacemos con tus datos: <a href="%s/privacidad/">Privacidad</a>.</p>' % BASE)
    datos = [{"@context": "https://schema.org", "@type": "Service", "name": titulo, "serviceType": "Información del transporte de viajeros", "url": "%s/%s/" % (BASE, slug),
              "description": RESPUESTA, "areaServed": "ES", "isAccessibleForFree": True,
              "provider": {"@type": "Organization", "name": "MOVO", "url": "https://movo.es/", "parentOrganization": {"@type": "Organization", "name": "Avionline S.L."}}},
             {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                 {"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in PREGUNTAS]}]
    ld = "".join(_ld(x) for x in datos)
    huella = hashlib.sha1((titulo + CSS + cuerpo + ld).encode("utf-8")).hexdigest()[:12]
    html_ = ('<!--kg-card-begin: html--><div class="mtx-edicion mtx-iqp" data-huella="%s" data-titulo="%s"><style>%s</style>%s%s</div><!--kg-card-end: html-->'
             % (huella, E(titulo), CSS, cuerpo, JS_CABECERA))
    return {"title": titulo, "slug": slug, "html": html_, "custom_excerpt": RESPUESTA[:300], "codeinjection_head": CSS_CABECERA + ld,
            "meta_title": "Transport IQ: licitaciones, normas y costes del autobús, cada día",
            "meta_description": "Licitaciones, nuevas regulaciones, costes y demanda del transporte de viajeros, leídos cada mañana en fuentes oficiales. Prueba gratuita, sin tarjeta.",
            "_huella": huella}


def al_dia(base_url, admin_key, c=None, bd=None):
    from ediciones_especiales import _html_en_ghost, _upsert_pagina
    c = c or IQ.config()
    if not IQ.activo(c):
        return {"ok": True, "apagada": True}
    pag = construir(IQ.muestra(IQ.paquete(bd)), c)
    if 'data-huella="%s"' % pag["_huella"] in _html_en_ghost(pag["slug"], base_url, admin_key):
        return {"ok": True, "al_dia": True}
    st, r = _upsert_pagina(pag, base_url, admin_key)
    return {"ok": st in (200, 201), "estado": st, "error": None if st in (200, 201) else str(r)[:300]}


def main():
    with open(sys.argv[1], encoding="utf-8") as f:
        pag = construir(IQ.muestra(json.load(f)))
    d = os.path.join(ROOT, "work", "iq")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "suscriptores.html"), "w", encoding="utf-8") as f:
        f.write(pag["html"])
    print(pag["title"], "·", pag["_huella"], "·", len(pag["html"]), "caracteres")


if __name__ == "__main__":
    main()

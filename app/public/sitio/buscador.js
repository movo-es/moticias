/* MOTICIAS · buscador de www.moticias.com (cambio lupa-en-la-cabecera, 28-12-2026).
   Lo carga m.js (apartado 14) la primera vez que alguien pulsa la lupa; hasta entonces no se descarga nada.
   Busca dentro del navegador, sobre app.moticias.com/buscador/index.json (lo genera src/export_search_index.py): lo que
   escribe el lector no se envía a ningún sitio. Mismas reglas que src/buscador.py (spec openspec/specs/buscador-web/spec.md):
   sinónimos del sector, topónimo como filtro, comunidades vecinas y erratas. Si cambia una, cambia la otra: las compara
   tests/test_buscador_web.py. */
(function (raiz_) {
  "use strict";
  var VACIAS = {};
  ("a al algo ante bajo cabe como con contra cual cuales cuando de del desde donde dos e el ella ellas ellos en entre era es esa esas ese eso " +
   "esos esta estan este esto estos fue ha hace hasta hay la las le les lo los mas me mi mis muy nos o otra otras otro otros para pero por que " +
   "quien se segun ser si sin sobre son su sus tambien te tiene tras tu un una unas uno unos y ya noticias noticia acerca ultimas ultimo ultima " +
   "informacion busco buscar quiero saber").split(" ").forEach(function (w) { VACIAS[w] = 1; });
  var tiene = function (o, k) { return Object.prototype.hasOwnProperty.call(o, k); };

  function plano(s) {
    return String(s == null ? "" : s).normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9\/ ]+/g, " ");
  }
  function palabras(s) { return plano(s).split(" ").filter(Boolean); }
  function terminos(q) {
    var vistos = {};
    return palabras(q).filter(function (w) {
      if (tiene(VACIAS, w) || !(w.length >= 3 || /^\d+$/.test(w)) || tiene(vistos, w)) return false;
      return (vistos[w] = true);
    });
  }
  function raiz(w) {
    var suf = ["ciones", "siones", "iones", "es", "s"];
    for (var i = 0; i < suf.length; i++) {
      if (w.slice(-suf[i].length) === suf[i] && w.length - suf[i].length >= 4) { w = w.slice(0, -suf[i].length) + (i < 3 ? "ion" : ""); break; }
    }
    return w.slice(0, 7);
  }
  function distancia(a, b, tope) {  // distancia de edición; corta en cuanto pasa del tope
    if (Math.abs(a.length - b.length) > tope) return tope + 1;
    var fila = [], i, j;
    for (j = 0; j <= b.length; j++) fila[j] = j;
    for (i = 1; i <= a.length; i++) {
      var diag = fila[0], min = (fila[0] = i);
      for (j = 1; j <= b.length; j++) {
        var x = fila[j];
        fila[j] = Math.min(fila[j] + 1, fila[j - 1] + 1, diag + (a[i - 1] === b[j - 1] ? 0 : 1));
        diag = x; if (fila[j] < min) min = fila[j];
      }
      if (min > tope) return tope + 1;
    }
    return fila[b.length];
  }

  function crear(ix) {
    var texto = function (s) { var p = palabras(s), r = {}; p.forEach(function (w) { r[raiz(w)] = 1; }); return {t: " " + p.join(" ") + " ", r: r}; };
    var docs = (ix.piezas || []).map(function (p) { return {p: p, tit: texto(p.t), cab: texto([p.t, p.s, p.r, p.k].join(" ")), todo: texto(p.x)}; });
    var terr = {}, alias = [];
    ((ix.taxonomia || {}).territorios || []).forEach(function (t) {
      terr[t.id] = t;
      if (t.tipo === "ccaa") (t.alias || []).forEach(function (a) { alias.push([palabras(a).join(" "), t.id]); });
    });
    var grupos = (ix.sinonimos || []).map(function (g) { return g.map(function (w) { return palabras(w).join(" "); }); }), sin = {};
    grupos.forEach(function (g, i) { g.forEach(function (w) { [w, raiz(w)].forEach(function (k) { (tiene(sin, k) ? sin[k] : (sin[k] = [])).push(i); }); }); });
    var expandir = function (t) {
      var out = {};
      [t, raiz(t)].forEach(function (k) { if (tiene(sin, k)) sin[k].forEach(function (i) { grupos[i].forEach(function (w) { out[w] = 1; }); }); });
      return Object.keys(out);
    };
    var hits = function (x, terms) {
      return terms.filter(function (t) {
        return tiene(x.r, raiz(t)) || expandir(t).some(function (e) { return e.indexOf(" ") > 0 ? x.t.indexOf(" " + e + " ") >= 0 : e.length >= 4 && tiene(x.r, raiz(e)); });
      });
    };
    var territorioEn = function (q) {
      var t = " " + palabras(q).join(" ") + " ", n = {}, mejor = null;
      alias.forEach(function (a) { if (t.indexOf(" " + a[0] + " ") >= 0) n[a[1]] = (n[a[1]] || 0) + (a[0].indexOf(" ") > 0 ? 2 : 1); });
      Object.keys(n).forEach(function (k) { if (mejor === null || n[k] > n[mejor]) mejor = k; });
      return mejor;
    };
    var voc = null;
    var vocabulario = function () {
      if (voc) return voc;
      voc = {};
      docs.forEach(function (x) { x.cab.t.split(" ").forEach(function (w) { if (w.length >= 4 && !/^\d+$/.test(w)) voc[w] = (tiene(voc, w) ? voc[w] : 0) + 1; }); });
      return voc;
    };
    // Prudente a propósito: las siglas (menos de cinco letras) no se tocan y dos letras cambiadas solo valen en palabras largas;
    // si no, el nombre de una empresa acaba convertido en el de otra.
    var corregir = function (terms) {
      var corr = {};
      return {corr: corr, terms: terms.map(function (t) {
        if (t.length < 5 || /^\d+$/.test(t) || docs.some(function (x) { return hits(x.cab, [t]).length || hits(x.todo, [t]).length; })) return t;
        var tope = t.length >= 9 ? 2 : 1, v = vocabulario(), mejor = null, dm = tope + 1;
        Object.keys(v).forEach(function (w) { var k = distancia(t, w, tope); if (k < dm || (k === dm && mejor && v[w] > v[mejor])) { dm = k; mejor = w; } });
        if (mejor && dm <= tope) { corr[t] = mejor; return mejor; }
        return t;
      })};
    };

    // Devuelve {terminos, territorio, territorioNombre, correcciones, vecinos, aviso, pedir, resultados}
    function buscar(q, hoy) {
      var c = {terminos: terminos(q), territorio: null, territorioNombre: null, correcciones: {}, vecinos: [], aviso: null, pedir: false, resultados: []};
      var te = territorioEn(q), resto = q;
      if (te) {
        c.territorio = te; c.territorioNombre = terr[te].nombre;
        // El topónimo pasa a ser filtro. También los de varias palabras («país vasco»): se quita la expresión entera.
        resto = " " + palabras(q).join(" ") + " ";
        alias.filter(function (a) { return a[1] === te; }).sort(function (a, b) { return b[0].length - a[0].length; })
          .forEach(function (a) { resto = resto.split(" " + a[0] + " ").join(" "); });
        c.terminos = terminos(resto);
      }
      if (!c.terminos.length && !te) return c;
      var k = corregir(c.terminos); c.terminos = k.terms; c.correcciones = k.corr;
      var frase = c.terminos.length > 1 ? " " + palabras(resto).join(" ") + " " : null;
      var ahora = hoy ? Date.parse(hoy) : Date.now();
      var puntuar = function (filtro) {
        var out = [];
        docs.forEach(function (x) {
          if (filtro && (x.p.tr || []).indexOf(filtro) < 0) return;
          var hc = hits(x.cab, c.terminos), hb = hits(x.todo, c.terminos).filter(function (t) { return hc.indexOf(t) < 0; });
          if (c.terminos.length && !hc.length && !hb.length) return;
          var dias = (ahora - Date.parse(x.p.d)) / 864e5;
          out.push({p: x.p, puntos: 5 * hc.length + 2 * hb.length + titular(x) + (filtro ? 4 : 0) + (dias <= 30 ? 2 : 0),
            cobertura: c.terminos.length ? (hc.length + hb.length) / c.terminos.length : 1, cab: hc.length});
        });
        return ordenar(out);
      };
      // Lo que el lector ha escrito, tal cual en el titular, va delante de lo que solo acierta por un sinónimo o en el resumen.
      var titular = function (x) {
        var n = 0; c.terminos.forEach(function (t) { if (tiene(x.tit.r, raiz(t))) n += 4; });
        return n + (frase && x.cab.t.indexOf(frase) >= 0 ? 4 : 0);
      };
      var ordenar = function (l) { return l.sort(function (a, b) { return b.puntos - a.puntos || (a.p.d < b.p.d ? 1 : a.p.d > b.p.d ? -1 : 0); }); };
      var res = puntuar(te);
      if (te && c.terminos.length && (!res.length || res[0].cobertura < 0.99 || !res[0].cab)) {
        var propias = res.length, vistos = {}, otras = [];
        res.forEach(function (r) { vistos[r.p.id] = 1; });
        (terr[te].vecinos || []).forEach(function (v) {
          var rv = puntuar(v).filter(function (r) { return r.cobertura >= 0.99 && r.cab; });
          if (!rv.length) return;
          c.vecinos.push(terr[v].nombre);
          rv.forEach(function (r) { if (!vistos[r.p.id]) { vistos[r.p.id] = 1; otras.push(r); } });
        });
        if (c.vecinos.length) {
          res = ordenar(res.concat(otras)); c.pedir = !propias;
          c.aviso = (propias ? "Poco" : "Nada") + " de " + c.territorioNombre + "; sí de " + c.vecinos.join(", ") + " (vecina" + (c.vecinos.length > 1 ? "s" : "") + ").";
        } else if (!res.length) {
          res = puntuar(null); c.pedir = true;
          c.aviso = "No hay noticias de " + c.territorioNombre + " ni de sus comunidades vecinas sobre esto." + (res.length ? " Esto es lo que hay del asunto en otros sitios." : "");
        }
      }
      // Con tres o más noticias que lo tratan todo, sobran las que solo tocan una de las palabras.
      var enteras = res.filter(function (r) { return r.cobertura >= 0.99; });
      if (enteras.length >= 3) res = enteras;
      if (!res.length) c.pedir = true;
      c.resultados = res;
      return c;
    }
    return {buscar: buscar};
  }

  if (typeof module === "object" && module.exports) { module.exports = {crear: crear, distancia: distancia}; return; }

  // ---------- El cuadro ----------
  var d = document, API = raiz_.MTX_API || "https://app.moticias.com";
  var E = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]; }); };
  var MES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  var fecha = function (iso) { var x = String(iso || "").split("-"); return x.length === 3 ? (+x[2]) + " " + MES[+x[1] - 1] + " " + x[0] : ""; };
  var LUPA = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg>';
  var EJEMPLOS = ["Licitaciones de autobús", "Huelgas de tren", "Puertos de Canarias", "Bajas emisiones"], TANDA = 10;
  var st = d.createElement("style");
  st.textContent =
    "dialog.mtb{border:0;padding:0;margin:0 auto;width:100%;max-width:820px;height:auto;max-height:100vh;max-height:100dvh;background:#fff;color:#0B1B3F;border-radius:0 0 18px 18px;box-shadow:0 24px 70px rgba(11,27,63,.35);font-family:var(--font-brand,'Plus Jakarta Sans'),system-ui,sans-serif;overflow:hidden}" +
    "dialog.mtb[open]{display:flex;flex-direction:column}dialog.mtb::backdrop{background:rgba(11,27,63,.55)}html.mtb-si{overflow:hidden}" +
    ".mtb *{box-sizing:border-box}.mtb-top{padding:18px 24px 14px;border-bottom:1px solid #dfe4f0}" +
    ".mtb-cab{display:flex;align-items:center;justify-content:space-between;margin:0 0 10px}.mtb-cab h2{margin:0;font-weight:800;font-size:20px;line-height:1.2;font-family:inherit;color:#0B1B3F}" +
    ".mtb-x{width:44px;height:44px;margin:-6px -10px -6px 0;border:0;background:none;color:#0B1B3F;font:400 30px/1 system-ui,sans-serif;cursor:pointer;border-radius:50%}.mtb-x:hover{background:#eef1f9}" +
    ".mtb form{display:flex;gap:8px;margin:0}.mtb input{flex:1 1 auto;min-width:0;height:50px;border:2px solid #0033A1;border-radius:12px;padding:0 14px;font-weight:500;font-size:17px;line-height:1;font-family:inherit;color:#0B1B3F;background:#fff;-webkit-appearance:none;appearance:none}" +
    ".mtb form button{flex:none;height:50px;display:inline-flex;align-items:center;gap:8px;border:0;border-radius:12px;background:#0033A1;color:#fff;padding:0 18px;font-weight:700;font-size:16px;line-height:1;font-family:inherit;cursor:pointer}.mtb form button:hover{background:#0a40bd}" +
    ".mtb :focus-visible{outline:3px solid #F26A1B;outline-offset:2px}" +
    ".mtb-res{overflow:auto;-webkit-overflow-scrolling:touch;overscroll-behavior:contain;padding:14px 24px 26px;min-height:120px}" +
    ".mtb-res p{margin:0 0 12px;font-size:15px;line-height:1.45}.mtb-n{color:#5a6785}.mtb-n b{color:#0B1B3F}" +
    ".mtb-av{background:#fff4ec;border-left:4px solid #F26A1B;border-radius:6px;padding:10px 12px}" +
    ".mtb-ej{display:flex;flex-wrap:wrap;gap:8px}.mtb-ej button,.mtb-mas{border:1px solid #c5cde0;background:#fff;color:#0B1B3F;border-radius:999px;min-height:44px;padding:0 16px;font-weight:600;font-size:15px;line-height:1.2;font-family:inherit;cursor:pointer}.mtb-ej button:hover,.mtb-mas:hover{background:#eef1f9}" +
    ".mtb ul{list-style:none;margin:0;padding:0}.mtb li{margin:0;border-top:1px solid #e6eaf3}.mtb li a{display:grid;grid-template-columns:112px 1fr;gap:16px;padding:14px 0;color:inherit;text-decoration:none;align-items:start}" +
    ".mtb li img,.mtb li .sf{display:block;width:112px;height:76px;object-fit:cover;border-radius:8px;background:#0B1B3F}.mtb li .sf{display:flex;align-items:center;justify-content:center;color:#fff;font-size:11px;font-weight:700;letter-spacing:.08em}" +
    ".mtb li .k{display:block;font-size:13px;line-height:1.3;color:#5a6785;margin:0 0 4px}.mtb li .k b{color:#0033A1}" +
    ".mtb li .t{display:block;font:600 18px/1.28 var(--font-display,Newsreader),Georgia,serif;color:#0B1B3F}.mtb li a:hover .t{text-decoration:underline}" +
    ".mtb-pide{margin-top:16px;border:1px solid #c5cde0;border-radius:12px;padding:14px 16px}.mtb-pide p{margin:0 0 10px}.mtb-pide a{display:inline-flex;align-items:center;min-height:44px;padding:0 18px;border-radius:12px;background:#0033A1;color:#fff;font-weight:700;font-size:15px;text-decoration:none}" +
    ".mtb-mas{display:block;margin:14px auto 0}" +
    "@media(max-width:640px){dialog.mtb{height:100vh;height:100dvh;max-width:none;border-radius:0}.mtb-top{padding:12px 16px}.mtb-res{padding:12px 16px 28px;flex:1}.mtb form button{padding:0 15px}.mtb form button span{display:none}" +
    ".mtb li a{grid-template-columns:92px 1fr;gap:12px}.mtb li img,.mtb li .sf{width:92px;height:68px}.mtb li .t{font-size:17px}}";
  d.head.appendChild(st);
  var dlg = d.createElement("dialog"); dlg.className = "mtb"; dlg.setAttribute("aria-labelledby", "mtb-h");
  dlg.innerHTML = '<div class="mtb-top"><div class="mtb-cab"><h2 id="mtb-h">Buscar en MOTICIAS</h2><button type="button" class="mtb-x" aria-label="Cerrar el buscador">×</button></div>' +
    '<form role="search"><input type="search" name="q" autocomplete="off" enterkeyhint="search" maxlength="120" aria-label="Qué quieres buscar" placeholder="Empresa, tema o lugar"><button type="submit" aria-label="Buscar">' + LUPA + "<span>Buscar</span></button></form></div>" +
    '<div class="mtb-res" aria-live="polite"></div>';
  d.body.appendChild(dlg);
  var campo = dlg.querySelector("input"), caja = dlg.querySelector(".mtb-res"), motor = null, turno = 0;

  function cargar() {
    return motor || (motor = fetch(API + "/buscador/index.json").then(function (r) { if (!r.ok) throw new Error("índice " + r.status); return r.json(); })
      .then(function (ix) { if (!ix || !ix.piezas || !ix.piezas.length) throw new Error("índice vacío"); return crear(ix); })
      .catch(function (e) { motor = null; throw e; }));
  }
  function inicio() {
    caja.innerHTML = '<p class="mtb-n">Prueba, por ejemplo:</p><div class="mtb-ej">' + EJEMPLOS.map(function (x) { return '<button type="button" data-q="' + E(x) + '">' + E(x) + "</button>"; }).join("") + "</div>";
  }
  function ficha(r) {
    var p = r.p;
    return '<li><a href="' + E(p.url) + '">' + (p.gi ? '<img src="' + E(p.gi.replace("/content/images/", "/content/images/size/w400/")) + '" data-o="' + E(p.gi) + '" alt="" loading="lazy">' : '<span class="sf">MOTICIAS</span>') +
      '<span><span class="k"><b>' + E(p.mc || "Noticia") + "</b> · " + E(fecha(p.d)) + '</span><span class="t">' + E(p.t) + "</span></span></a></li>";
  }
  function pinta(q, c) {
    var h = "", malas = Object.keys(c.correcciones), n = c.resultados.length;
    if (!c.terminos.length && !c.territorio) { inicio(); caja.insertAdjacentHTML("afterbegin", "<p>Escribe algo más concreto: una empresa, un tema o un lugar.</p>"); return; }
    if (malas.length) h += "<p>¿Quisiste decir " + malas.map(function (m) { return "<b>«" + E(c.correcciones[m]) + "»</b>"; }).join(" y ") + "? No hay nada con " + malas.map(function (m) { return "«" + E(m) + "»"; }).join(" ni ") + ".</p>";
    // Se repiten las palabras del lector con sus tildes; las corregidas, ya corregidas.
    var dicho = [];
    q.split(/\s+/).forEach(function (w) { var k = plano(w).trim(), b = c.correcciones[k] || (c.terminos.indexOf(k) >= 0 ? w : null); if (b && dicho.indexOf(b) < 0) dicho.push(b); });
    if (c.territorio) h += '<p class="mtb-n">Buscas ' + (c.terminos.length ? "<b>" + E((dicho.length ? dicho : c.terminos).join(" ")) + "</b>" : "todo") + " en <b>" + E(c.territorioNombre) + "</b></p>";
    if (c.aviso) h += '<p class="mtb-av">' + E(c.aviso) + "</p>";
    h += n ? '<p class="mtb-n">' + (n === 1 ? "1 resultado" : n + " resultados") + "</p><ul></ul>" : "<p>No hemos publicado nada sobre «" + E(q) + "».</p>";
    if (c.pedir) h += '<div class="mtb-pide"><p><b>¿Echas en falta este tema?</b> Díselo a la redacción.</p><a href="mailto:redaccion@moticias.com?subject=' + encodeURIComponent("Propongo un tema: " + q) + "&body=" +
      encodeURIComponent("He buscado «" + q + "» en moticias.com y no lo he encontrado.\n\nMe interesa porque: ") + '">Proponer este tema</a></div>';
    caja.innerHTML = h; caja.scrollTop = 0;
    var ul = caja.querySelector("ul"), v = 0;
    if (!ul) return;
    var mas = function () {
      ul.insertAdjacentHTML("beforeend", c.resultados.slice(v, v + TANDA).map(ficha).join("")); v += TANDA;
      var b = caja.querySelector(".mtb-mas");
      if (v >= n) { if (b) b.remove(); return; }
      if (!b) { b = d.createElement("button"); b.type = "button"; b.className = "mtb-mas"; b.textContent = "Ver más"; b.onclick = mas; ul.insertAdjacentElement("afterend", b); }
    };
    mas();
  }
  function lanza() {
    var q = campo.value.trim(), yo = ++turno;
    if (!q) { inicio(); return; }
    if (caja.querySelector("ul") === null) caja.innerHTML = '<p class="mtb-n">Buscando…</p>';
    cargar().then(function (m) { if (yo === turno) pinta(q, m.buscar(q)); }).catch(function () {
      if (yo !== turno) return;  // sin índice: la búsqueda propia de Ghost, y se dice
      caja.innerHTML = '<p class="mtb-n">Ahora mismo solo funciona la búsqueda sencilla, por palabras del titular.</p><div class="mtb-ej"><button type="button" class="mtb-gh">Abrir la búsqueda sencilla</button></div>';
      caja.querySelector(".mtb-gh").onclick = function () { cierra(); location.hash = "#/search"; };
    });
  }
  function cierra() { if (dlg.open) dlg.close(); }
  function abre() {
    if (dlg.open) return;
    dlg.showModal(); d.documentElement.classList.add("mtb-si");
    if (!campo.value) inicio();
    campo.focus(); campo.select();
    cargar().catch(function () {});  // se adelanta mientras el lector escribe
  }
  dlg.addEventListener("close", function () { d.documentElement.classList.remove("mtb-si"); });  // Escape y foco de vuelta: los da <dialog>
  dlg.addEventListener("click", function (e) {
    if (e.target === dlg || e.target.closest(".mtb-x")) { cierra(); return; }
    var b = e.target.closest("[data-q]"); if (b) { campo.value = b.getAttribute("data-q"); lanza(); }
  });
  caja.addEventListener("error", function (e) { var i = e.target; if (i.tagName === "IMG" && i.dataset.o) { i.src = i.dataset.o; delete i.dataset.o; } }, true);
  dlg.querySelector("form").addEventListener("submit", function (e) { e.preventDefault(); lanza(); if (matchMedia("(hover:none)").matches) campo.blur(); });
  raiz_.MTX_BUSCADOR = {abre: abre};
})(typeof window === "undefined" ? this : window);

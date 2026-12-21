/*! Guía interactiva · versión 1.1.6
 *
 * Una sola pieza, sin dependencias ni red (solo lee el guion del propio sitio), para cualquier proyecto:
 * Next.js, PHP, Ghost o una página suelta. Tres cosas con el mismo guion:
 *   1. «Empezar»: el onboarding de entrada, distinto para cada rol.
 *   2. «¿Qué quieres hacer?»: la persona escribe o elige una tarea y la guía la lleva paso a paso,
 *      señalando en la pantalla dónde tocar y avanzando sola cuando el paso está hecho.
 *   3. «Manual»: cada función descrita con su enlace directo y «Enséñamelo».
 * Se ve con la página partida: la guía a un lado y la aplicación al otro (en el móvil, abajo).
 *
 * Uso dentro de la aplicación:
 *   <script src="/guia/guia.js" data-guion="/guia/guion.json" defer></script>
 *   El rol sale, por orden, de: data-papel del script · un elemento [data-guia-papel] en la página ·
 *   papelPorRuta del guion · el último rol visto en este navegador · se pregunta.
 * Uso en página partida con la aplicación en un marco (visor de demostración o de formación):
 *   Guia.iniciar({ guion: "/guia/guion.json", contenedor: elemento, marco: iframe, papel: "planificador" })
 *
 * No guarda nada fuera del navegador (localStorage, clave «guia:<producto>») ni manda datos a nadie.
 */
(function () {
  "use strict";
  var VERSION = "1.1.6";
  if (window.Guia && window.Guia.version) return;

  // ---------- utilidades ----------
  function el(tag, attrs, hijos) {
    var n = document.createElement(tag);
    if (attrs) for (var k in attrs) {
      if (attrs[k] == null || attrs[k] === false) continue;
      if (k === "texto") n.textContent = attrs[k];
      else if (k.slice(0, 2) === "on") n.addEventListener(k.slice(2), attrs[k]);
      else n.setAttribute(k, attrs[k] === true ? "" : attrs[k]);
    }
    (hijos || []).forEach(function (h) { if (h != null) n.appendChild(typeof h === "string" ? document.createTextNode(h) : h); });
    return n;
  }
  function normal(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9\u00f1 ]/g, " "); }
  function guarda(clave, valor) { try { localStorage.setItem(clave, JSON.stringify(valor)); } catch (e) {} }
  function lee(clave, defecto) { try { var v = localStorage.getItem(clave); return v ? JSON.parse(v) : defecto; } catch (e) { return defecto; } }

  // Texto con **negrita** y enlaces [texto](url), sin HTML del guion.
  function rico(texto) {
    var frag = document.createDocumentFragment();
    String(texto || "").split(/(\*\*[^*]+\*\*|\[[^\]]+\]\([^)]+\))/).forEach(function (t) {
      if (!t) return;
      var b = t.match(/^\*\*([^*]+)\*\*$/), a = t.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
      if (b) frag.appendChild(el("b", { texto: b[1] }));
      else if (a) frag.appendChild(el("a", { href: a[2], texto: a[1] }));
      else frag.appendChild(document.createTextNode(t));
    });
    return frag;
  }

  var CSS = [
    ".guia-boton{position:fixed;right:16px;bottom:16px;z-index:2147483000;display:flex;align-items:center;gap:8px;border:0;border-radius:999px;padding:12px 18px 12px 14px;background:var(--guia-color);color:#fff;font:600 15px/1 var(--guia-letra);box-shadow:0 6px 20px rgba(10,20,40,.25);cursor:pointer}",
    ".guia-boton:focus-visible,.guia button:focus-visible,.guia a:focus-visible,.guia input:focus-visible{outline:3px solid var(--guia-color2);outline-offset:2px}",
    ".guia[hidden],.guia-boton[hidden]{display:none!important}",
    // En el m\u00f3vil, pesta\u00f1a peque\u00f1a en el borde derecho, a media altura: abajo a la derecha suelen estar \u00abEnviar\u00bb y \u00abSiguiente\u00bb.
    // Y la página deja libre esa franja (html.guia-pestana) para que la pestaña no tape el final de las líneas (1.1.5).
    "@media (max-width:820px){html.guia-pestana{padding-right:22px}.guia-boton{top:50%;bottom:auto;right:0;transform:translateY(-50%);border-radius:10px 0 0 10px;padding:12px 5px;width:22px;justify-content:center;font-size:14px}.guia-boton span+span{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}}",
    ".guia{--guia-ancho:380px;box-sizing:border-box;display:flex;flex-direction:column;background:#fff;color:#12192a;font:15px/1.5 var(--guia-letra);border-left:1px solid #e1e7f0;z-index:2147483001}",
    ".guia *{box-sizing:border-box}",
    ".guia.flotante{position:fixed;top:0;right:0;bottom:0;width:var(--guia-ancho);box-shadow:-8px 0 30px rgba(10,20,40,.08)}",
    ".guia.incrustada{position:relative;height:100%;width:100%;border-left:0;border-right:1px solid #e1e7f0}",
    "@media (max-width:820px){.guia.flotante{top:auto;left:0;width:auto;height:58vh;border-left:0;border-top:1px solid #e1e7f0;border-radius:18px 18px 0 0;box-shadow:0 -8px 30px rgba(10,20,40,.15)}}",
    ".guia-cab{display:flex;align-items:center;gap:10px;padding:14px 16px 10px;border-bottom:1px solid #eef1f6}",
    ".guia-cab img{height:28px;width:auto}",
    ".guia-cab .guia-titulo{flex:1;min-width:0}",
    ".guia-cab .guia-titulo b{display:block;font-size:16px}",
    ".guia-cab .guia-titulo span{font-size:13px;color:#4f5b73}",
    ".guia-x{border:0;background:transparent;font-size:22px;line-height:1;padding:6px 8px;border-radius:8px;cursor:pointer;color:#4f5b73}",
    ".guia-x:hover{background:#eef1f6}",
    ".guia-pestanas{display:flex;gap:4px;padding:8px 12px 0;border-bottom:1px solid #eef1f6}",
    ".guia-pestanas button{flex:auto;white-space:nowrap;border:0;background:transparent;padding:10px 6px;font:600 14px/1.2 var(--guia-letra);color:#4f5b73;border-bottom:3px solid transparent;cursor:pointer}",
    ".guia-pestanas button[aria-selected=true]{color:var(--guia-tinta);border-bottom-color:var(--guia-color)}",
    ".guia-cuerpo{flex:1;overflow:auto;padding:16px}",
    ".guia-cuerpo h3{font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:#4f5b73;margin:18px 0 8px}",
    ".guia-cuerpo h3:first-child{margin-top:0}",
    ".guia-burbuja{background:var(--guia-suave);border-radius:14px 14px 14px 4px;padding:12px 14px;margin:0 0 12px}",
    ".guia-burbuja p{margin:0 0 6px}.guia-burbuja p:last-child{margin:0}",
    ".guia-lista{list-style:none;margin:0;padding:0;display:grid;gap:8px}",
    ".guia-item{display:flex;gap:10px;align-items:flex-start;width:100%;text-align:left;border:1px solid #e1e7f0;background:#fff;border-radius:12px;padding:11px 12px;font:inherit;color:inherit;cursor:pointer}",
    ".guia-item:hover{border-color:var(--guia-color2);background:#fbfcfe}",
    ".guia-item b{display:block}.guia-item small{display:block;color:#4f5b73;font-size:13px}",
    ".guia-item .guia-ico{flex:none;width:28px;height:28px;border-radius:8px;background:var(--guia-suave);color:var(--guia-tinta);display:grid;place-items:center;font-weight:700}",
    ".guia-buscar{display:flex;gap:8px;margin:0 0 14px}",
    ".guia-buscar input{flex:1;min-width:0;border:1px solid #cfd6e3;border-radius:12px;padding:11px 12px;font:inherit}",
    ".guia-acciones{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}",
    ".guia-bt{border:1px solid #cfd6e3;background:#fff;color:#12192a;border-radius:10px;padding:9px 13px;font:600 14px/1.2 var(--guia-letra);cursor:pointer;text-decoration:none;display:inline-block}",
    ".guia-bt.p{background:var(--guia-color);border-color:var(--guia-color);color:#fff}",
    ".guia-bt:disabled{opacity:.45;cursor:default}",
    ".guia-pasos{list-style:none;margin:12px 0 0;padding:0;counter-reset:p}",
    ".guia-pasos li{position:relative;padding:0 0 14px 38px;color:#4f5b73}",
    ".guia-pasos li::before{counter-increment:p;content:counter(p);position:absolute;left:0;top:0;width:26px;height:26px;border-radius:50%;border:2px solid #cfd6e3;display:grid;place-items:center;font-size:13px;font-weight:700;background:#fff}",
    ".guia-pasos li.hecho::before{content:'\u2713';border-color:#157236;background:#157236;color:#fff}",
    ".guia-pasos li.ahora{color:#12192a}",
    ".guia-pasos li.ahora::before{border-color:var(--guia-color);background:var(--guia-color);color:#fff}",
    ".guia-pasos li.ahora .guia-paso{background:var(--guia-suave);border-radius:12px;padding:10px 12px;margin-top:-4px}",
    ".guia-aviso{font-size:13px;color:#4f5b73;margin-top:8px}",
    ".guia-pie{padding:10px 16px;border-top:1px solid #eef1f6;font-size:12px;color:#4f5b73;display:flex;justify-content:space-between;gap:8px}",
    ".guia-papel{display:inline-flex;align-items:center;gap:6px;border:1px solid #cfd6e3;border-radius:999px;padding:2px 10px;font-size:12px;background:#fff;color:#12192a;cursor:pointer}",
    ".guia-foco{position:fixed;z-index:2147482999;pointer-events:none;border-radius:12px;box-shadow:0 0 0 4px var(--guia-color2),0 0 0 9999px rgba(10,20,40,.28);transition:all .25s ease}",
    ".guia-foco-nota{position:fixed;z-index:2147483000;pointer-events:none;background:var(--guia-color);color:#fff;font:600 13px/1.3 var(--guia-letra);padding:6px 10px;border-radius:8px;max-width:260px}",
    "@media (prefers-reduced-motion:reduce){.guia-foco{transition:none}}",
    "@media print{.guia,.guia-boton,.guia-foco,.guia-foco-nota{display:none!important}}",
  ].join("\n");

  function ponCss(doc, marca) {
    if (doc.getElementById("guia-css")) return;
    var s = doc.createElement("style");
    s.id = "guia-css";
    s.textContent = ":root{--guia-color:" + (marca.color || "#1f4ea3") + ";--guia-color2:" + (marca.color2 || marca.color || "#3098d8") +
      ";--guia-suave:" + (marca.suave || "#eef3fb") + ";--guia-tinta:" + (marca.tinta || marca.color || "#1f4ea3") +
      ";--guia-letra:" + (marca.letra || "system-ui,-apple-system,'Segoe UI',sans-serif") + "}\n" + CSS;
    doc.head.appendChild(s);
  }

  // ---------- la guía ----------
  function Guia(opciones) {
    this.o = opciones || {};
    this.g = null;
    this.vista = "empezar";
  }

  Guia.prototype.ventana = function () { return this.o.marco ? this.o.marco.contentWindow : window; };
  Guia.prototype.ruta = function () {
    // «base» del guion: el prefijo del sitio (por ejemplo /hub en buq). Las rutas del guion se escriben sin él.
    try { var l = this.ventana().location, b = (this.g && this.g.base) || "", r = l.pathname;
      if (b && r.indexOf(b) === 0) r = r.slice(b.length) || "/";
      return r + l.search + l.hash; } catch (e) { return ""; }
  };
  Guia.prototype.estado = function () { return lee("guia:" + this.g.producto, {}); };
  Guia.prototype.guardaEstado = function (cambios) {
    var e = this.estado(); for (var k in cambios) e[k] = cambios[k]; guarda("guia:" + this.g.producto, e); return e;
  };

  Guia.prototype.cargar = function () {
    var self = this, o = this.o;
    var guion = typeof o.guion === "string" ? fetch(o.guion, { credentials: "same-origin" }).then(function (r) { return r.json(); }) : Promise.resolve(o.guion);
    return guion.then(function (g) { self.g = g; self.montar(); return self; });
  };

  Guia.prototype.papel = function () {
    var g = this.g, o = this.o, e = this.estado();
    if (o.papel && g.papeles[o.papel]) return o.papel;
    try {
      var marca = this.ventana().document.querySelector("[data-guia-papel]");
      if (marca && g.papeles[marca.getAttribute("data-guia-papel")]) {
        var p = marca.getAttribute("data-guia-papel");
        if (e.papel !== p) this.guardaEstado({ papel: p });
        return p;
      }
    } catch (x) {}
    var ruta = this.ruta();
    var porRuta = (g.papelPorRuta || []).filter(function (r) { return ruta.indexOf(r.prefijo) === 0; })[0];
    if (porRuta) return porRuta.papel;
    if (e.papel && g.papeles[e.papel]) return e.papel;
    var todos = Object.keys(g.papeles || {});
    return todos.length === 1 ? todos[0] : null;
  };

  // Lo que ve cada rol: «papeles» (nombre interno de los roles) o «categorias» comunes (0–8). Sin ninguna de las dos, lo ven todos.
  Guia.prototype.toca = function (cosa) {
    var p = this.papel();
    if (!p) return true;
    var cat = this.g.papeles[p].categoria;
    var porPapel = cosa.papeles && cosa.papeles.indexOf(p) >= 0;
    var porCat = cosa.categorias && cosa.categorias.indexOf(cat) >= 0;
    if (!cosa.papeles && !cosa.categorias) return true;
    return porPapel || porCat;
  };

  Guia.prototype.montar = function () {
    var self = this, g = this.g, o = this.o;
    ponCss(document, g.marca || {});
    var incrustada = !!o.contenedor;
    // «sinMarca»: rutas donde manda la marca de otro (p. ej. la web del viajero de MUFMI, que lleva el nombre del servicio público).
    var ruta = this.ruta(), neutra = (g.sinMarca || []).some(function (x) { return ruta.indexOf(x) === 0; });
    var titulo = neutra ? "Gu\u00eda" : "Gu\u00eda de " + g.nombre;
    this.panel = el("aside", { class: "guia " + (incrustada ? "incrustada" : "flotante"), role: "complementary", "aria-label": titulo });
    this.panel.hidden = !incrustada;
    var cab = el("div", { class: "guia-cab" }, [
      g.marca && g.marca.logo && !neutra ? el("img", { src: g.marca.logo, alt: "" }) : null,
      el("div", { class: "guia-titulo" }, [el("b", { texto: titulo }), el("span", { texto: neutra ? "Te acompa\u00f1o paso a paso." : (g.lema || "Te acompa\u00f1o paso a paso.") })]),
      incrustada ? null : el("button", { class: "guia-x", "aria-label": "Cerrar la gu\u00eda", texto: "\u00d7", onclick: function () { self.cerrar(); } }),
    ]);
    this.pestanas = el("div", { class: "guia-pestanas", role: "tablist" });
    [["empezar", "Empezar"], ["tareas", "\u00bfQu\u00e9 quieres hacer?"], ["manual", "Manual"]].forEach(function (t) {
      self.pestanas.appendChild(el("button", { role: "tab", "data-v": t[0], texto: t[1], onclick: function () { self.ver(t[0]); } }));
    });
    this.cuerpo = el("div", { class: "guia-cuerpo", role: "tabpanel" });
    this.pie = el("div", { class: "guia-pie" });
    this.panel.appendChild(cab); this.panel.appendChild(this.pestanas); this.panel.appendChild(this.cuerpo); this.panel.appendChild(this.pie);

    if (incrustada) o.contenedor.appendChild(this.panel);
    else {
      document.body.appendChild(this.panel);
      this.boton = el("button", { class: "guia-boton", "aria-expanded": "false", onclick: function () { self.abrir(); } }, [
        el("span", { "aria-hidden": "true", texto: "?" }), el("span", { texto: "Gu\u00eda" }),
      ]);
      document.body.appendChild(this.boton);
      document.documentElement.classList.add("guia-pestana");
      document.addEventListener("keydown", function (ev) { if (ev.key === "Escape" && !self.panel.hidden) self.cerrar(); });
    }

    // Vigila la página: cambios de pantalla (también los de Next.js sin recarga) y pasos hechos.
    var ultima = "";
    setInterval(function () {
      var r = self.ruta();
      if (r !== ultima) { ultima = r; self.alCambiarDePantalla(); }
      self.comprueba();
      self.recolocaFoco();
    }, 400);
    if (o.marco) o.marco.addEventListener("load", function () { self.engancharClics(); self.alCambiarDePantalla(); });
    this.engancharClics();
    window.addEventListener("resize", function () { self.recolocaFoco(); });

    var e = this.estado();
    var p = this.papel();
    // Un navegador automatizado (pruebas) no recibe la bienvenida sola: taparía la pantalla que se prueba.
    var primeraVez = p && !(e.vistos || {})[p] && !(navigator && navigator.webdriver);
    if (incrustada || e.abierta || e.tarea || primeraVez) this.abrir(e.tarea ? "tareas" : (primeraVez ? "empezar" : e.vista));
  };

  Guia.prototype.abrir = function (vista) {
    this.panel.hidden = false;
    if (this.boton) { this.boton.hidden = true; this.boton.setAttribute("aria-expanded", "true"); document.documentElement.classList.remove("guia-pestana"); }
    if (!this.o.contenedor) this.partir(true);
    this.guardaEstado({ abierta: true });
    this.ver(vista || this.estado().vista || "empezar");
  };
  Guia.prototype.cerrar = function () {
    this.panel.hidden = true;
    if (this.boton) { this.boton.hidden = false; this.boton.setAttribute("aria-expanded", "false"); document.documentElement.classList.add("guia-pestana"); this.boton.focus(); }
    this.partir(false);
    this.quitaFoco();
    this.guardaEstado({ abierta: false });
  };
  // Página partida: la aplicación se aparta para dejar sitio a la guía (a la derecha en pantalla ancha, abajo en el móvil).
  Guia.prototype.partir = function (si) {
    var html = document.documentElement, ancho = window.matchMedia("(max-width:820px)").matches;
    html.style.marginRight = si && !ancho ? "380px" : "";
    html.style.paddingBottom = si && ancho ? "58vh" : "";
  };

  Guia.prototype.ver = function (vista) {
    this.vista = vista;
    this.quitaFoco();
    this.guardaEstado({ vista: vista });
    Array.prototype.forEach.call(this.pestanas.children, function (b) { b.setAttribute("aria-selected", String(b.getAttribute("data-v") === vista)); });
    this.cuerpo.textContent = "";
    if (vista === "empezar") this.pintaEmpezar();
    else if (vista === "tareas") this.pintaTareas();
    else this.pintaManual();
    this.pintaPie();
    this.cuerpo.scrollTop = 0;
  };

  Guia.prototype.pintaPie = function () {
    var self = this, g = this.g, p = this.papel();
    this.pie.textContent = "";
    var chip = el("button", { class: "guia-papel", title: "Cambiar el rol de la gu\u00eda", onclick: function () { self.eligePapel(); } }, [
      p ? g.papeles[p].nombre : "Elige tu rol", el("span", { "aria-hidden": "true", texto: "\u25be" }),
    ]);
    this.pie.appendChild(el("span", null, ["Gu\u00eda para: ", chip]));
    this.pie.appendChild(el("span", { texto: "Gu\u00eda interactiva" }));
  };

  Guia.prototype.eligePapel = function () {
    var self = this, g = this.g;
    this.cuerpo.textContent = "";
    this.cuerpo.appendChild(el("div", { class: "guia-burbuja" }, [el("p", { texto: "\u00bfCon qu\u00e9 rol usas " + g.nombre + "? La gu\u00eda te ense\u00f1a solo lo tuyo." })]));
    var ul = el("ul", { class: "guia-lista" });
    Object.keys(g.papeles).forEach(function (k) {
      var pp = g.papeles[k];
      ul.appendChild(el("li", null, [el("button", { class: "guia-item", onclick: function () {
        self.o.papel = k; self.guardaEstado({ papel: k });
        var t = self.estado().tarea;
        if (t && !self.puedeHacer(t)) self.guardaEstado({ tarea: null, paso: 0 }); // una tarea a medias de otro rol no se arrastra
        self.ver("empezar");
      } }, [
        el("span", { class: "guia-ico", texto: pp.nombre.charAt(0) }),
        el("span", null, [el("b", { texto: pp.nombre }), el("small", { texto: pp.explicacion || "" })]),
      ])]));
    });
    this.cuerpo.appendChild(ul);
  };

  // 1. Empezar: el onboarding de este rol, en tarjetas que se recorren con «Siguiente».
  Guia.prototype.pintaEmpezar = function () {
    var self = this, g = this.g, p = this.papel();
    if (!p) return this.eligePapel();
    var pasos = (g.bienvenida && (g.bienvenida[p] || g.bienvenida["*"])) || [];
    var e = this.estado(), i = Math.min((e.bienvenida || {})[p] || 0, Math.max(pasos.length - 1, 0));
    var paso = pasos[i];
    if (!paso) { this.cuerpo.appendChild(el("p", { texto: "Esta gu\u00eda a\u00fan no tiene bienvenida para tu rol." })); return; }
    this.cuerpo.appendChild(el("h3", { texto: "Bienvenida \u00b7 " + (i + 1) + " de " + pasos.length }));
    var b = el("div", { class: "guia-burbuja" }, [el("p", null, [el("b", { texto: paso.titulo })]), el("p", null, [rico(paso.texto)])]);
    this.cuerpo.appendChild(b);
    if (paso.senala || paso.ir) this.llevaA(paso, true);
    var mueve = function (d) {
      var bv = self.estado().bienvenida || {}; bv[p] = i + d; self.guardaEstado({ bienvenida: bv }); self.ver("empezar");
    };
    var acc = el("div", { class: "guia-acciones" });
    if (paso.ir && !this.estaEn(paso.ir) && paso.ir.indexOf("*") < 0) acc.appendChild(el("button", { class: "guia-bt", texto: "Ver esa pantalla", onclick: function () { self.llevaA(paso); } }));
    if (i > 0) acc.appendChild(el("button", { class: "guia-bt", texto: "Anterior", onclick: function () { mueve(-1); } }));
    if (i < pasos.length - 1) acc.appendChild(el("button", { class: "guia-bt p", texto: "Siguiente", onclick: function () { mueve(1); } }));
    else acc.appendChild(el("button", { class: "guia-bt p", texto: "\u00bfQu\u00e9 quieres hacer ahora?", onclick: function () {
      var v = self.estado().vistos || {}; v[p] = true; self.guardaEstado({ vistos: v }); self.ver("tareas");
    } }));
    this.cuerpo.appendChild(acc);
    if (i === 0) this.cuerpo.appendChild(el("p", { class: "guia-aviso", texto: "La gu\u00eda se abre sola la primera vez. Despu\u00e9s la tienes siempre en el bot\u00f3n \u00abGu\u00eda\u00bb." }));
  };

  // 2. ¿Qué quieres hacer?: buscador de tareas y acompañamiento paso a paso.
  Guia.prototype.pintaTareas = function () {
    var self = this, g = this.g, e = this.estado();
    if (!this.papel()) return this.eligePapel();
    var tarea = e.tarea && this.tarea(e.tarea);
    if (tarea) return this.pintaAcompanar(tarea, e.paso || 0);
    this.cuerpo.appendChild(el("div", { class: "guia-burbuja" }, [el("p", { texto: "Dime qu\u00e9 quieres hacer y te llevo, paso a paso. Puedes escribirlo con tus palabras." })]));
    var lista = el("ul", { class: "guia-lista" });
    var caja = el("input", { type: "search", placeholder: "Por ejemplo: dar de alta un conductor", "aria-label": "\u00bfQu\u00e9 quieres hacer?" });
    var pinta = function () {
      lista.textContent = "";
      var q = normal(caja.value).split(" ").filter(function (w) { return w.length > 2; });
      var todas = (g.tareas || []).filter(function (t) { return self.toca(t); });
      var puntuadas = todas.map(function (t) {
        var hay = normal(t.titulo + " " + (t.palabras || []).join(" ") + " " + (t.resumen || ""));
        var n = q.filter(function (w) { return hay.indexOf(w) >= 0 || hay.indexOf(w.slice(0, -1)) >= 0; }).length;
        return { t: t, n: n };
      }).filter(function (x) { return !q.length || x.n > 0; }).sort(function (a, b) { return b.n - a.n; });
      puntuadas.forEach(function (x) {
        lista.appendChild(el("li", null, [el("button", { class: "guia-item", onclick: function () { self.empiezaTarea(x.t.id); } }, [
          el("span", { class: "guia-ico", "aria-hidden": "true", texto: "\u2192" }),
          el("span", null, [el("b", { texto: x.t.titulo }), el("small", { texto: x.t.resumen || (x.t.pasos.length + " pasos") })]),
        ])]));
      });
      if (!puntuadas.length) lista.appendChild(el("li", { class: "guia-aviso", texto: "No encuentro esa tarea para tu rol. Prueba con otras palabras o mira el Manual." }));
    };
    caja.addEventListener("input", pinta);
    this.cuerpo.appendChild(el("form", { class: "guia-buscar", onsubmit: function (ev) { ev.preventDefault(); var b = lista.querySelector("button"); if (b) b.click(); } }, [caja]));
    this.cuerpo.appendChild(el("h3", { texto: "Lo que m\u00e1s se hace con tu rol" }));
    this.cuerpo.appendChild(lista);
    pinta();
  };

  Guia.prototype.tarea = function (id) { return (this.g.tareas || []).filter(function (t) { return t.id === id; })[0]; };
  // Una función puede verla más gente que la que puede hacer su tarea: el acompañamiento solo se ofrece a quien le toca (1.1.6).
  Guia.prototype.puedeHacer = function (id) { var t = id && this.tarea(id); return !!t && this.toca(t); };
  Guia.prototype.empiezaTarea = function (id) {
    this.guardaEstado({ tarea: id, paso: 0 });
    this.ver("tareas");
  };
  Guia.prototype.dejaTarea = function () { this.guardaEstado({ tarea: null, paso: 0 }); this.quitaFoco(); this.ver("tareas"); };
  Guia.prototype.irAPaso = function (i) { this.guardaEstado({ paso: i }); this.ver("tareas"); };

  Guia.prototype.pintaAcompanar = function (tarea, i) {
    var self = this;
    this.cuerpo.appendChild(el("h3", { texto: "Te acompa\u00f1o" }));
    this.cuerpo.appendChild(el("div", { class: "guia-burbuja" }, [el("p", null, [el("b", { texto: tarea.titulo })]), tarea.resumen ? el("p", { texto: tarea.resumen }) : null]));
    var ol = el("ol", { class: "guia-pasos" });
    tarea.pasos.forEach(function (p, n) {
      var li = el("li", { class: n < i ? "hecho" : (n === i ? "ahora" : "") });
      if (n === i) {
        var caja = el("div", { class: "guia-paso" }, [el("div", null, [rico(p.texto)])]);
        var acc = el("div", { class: "guia-acciones" });
        if (p.ir && !self.estaEn(p.ir)) acc.appendChild(el("button", { class: "guia-bt p", texto: "Ll\u00e9vame", onclick: function () { self.llevaA(p); } }));
        else if (p.senala) acc.appendChild(el("button", { class: "guia-bt", texto: "\u00bfD\u00f3nde?", onclick: function () { self.llevaA(p); } }));
        acc.appendChild(el("button", { class: "guia-bt" + (p.ir && !self.estaEn(p.ir) ? "" : " p"), texto: n === tarea.pasos.length - 1 ? "Terminado" : "Hecho, siguiente", onclick: function () {
          if (n === tarea.pasos.length - 1) self.terminaTarea(tarea); else self.irAPaso(n + 1);
        } }));
        caja.appendChild(acc);
        if (p.hecho) caja.appendChild(el("p", { class: "guia-aviso", texto: "Avanzo sola cuando lo hagas." }));
        li.appendChild(caja);
      } else li.appendChild(el("div", null, [rico(p.texto)]));
      ol.appendChild(li);
    });
    this.cuerpo.appendChild(ol);
    var acc2 = el("div", { class: "guia-acciones" });
    if (i > 0) acc2.appendChild(el("button", { class: "guia-bt", texto: "Paso anterior", onclick: function () { self.irAPaso(i - 1); } }));
    acc2.appendChild(el("button", { class: "guia-bt", texto: "Otra tarea", onclick: function () { self.dejaTarea(); } }));
    this.cuerpo.appendChild(acc2);
    var actual = tarea.pasos[i];
    if (actual && actual.senala && (!actual.ir || this.estaEn(actual.ir))) this.llevaA(actual, true);
    else this.quitaFoco();
  };

  Guia.prototype.terminaTarea = function (tarea) {
    var self = this;
    this.guardaEstado({ tarea: null, paso: 0 });
    this.quitaFoco();
    this.cuerpo.textContent = "";
    this.cuerpo.appendChild(el("div", { class: "guia-burbuja" }, [el("p", null, [el("b", { texto: "\u00a1Hecho!" })]), el("p", { texto: tarea.final || "Ya est\u00e1. Si quieres, seguimos con otra cosa." })]));
    this.cuerpo.appendChild(el("div", { class: "guia-acciones" }, [el("button", { class: "guia-bt p", texto: "Otra tarea", onclick: function () { self.ver("tareas"); } })]));
  };

  // 3. Manual: cada función con su enlace directo y «Enséñamelo».
  Guia.prototype.pintaManual = function () {
    var self = this, g = this.g;
    var caja = el("input", { type: "search", placeholder: "Buscar en el manual", "aria-label": "Buscar en el manual" });
    var zona = el("div");
    var pinta = function () {
      zona.textContent = "";
      var q = normal(caja.value).trim();
      (g.secciones || []).forEach(function (s) {
        var fs = (s.funciones || []).filter(function (f) { return self.toca(f) && (!q || normal(f.titulo + " " + f.texto).indexOf(q) >= 0); });
        if (!fs.length) return;
        zona.appendChild(el("h3", { texto: s.titulo }));
        var ul = el("ul", { class: "guia-lista" });
        fs.forEach(function (f) {
          var acc = el("div", { class: "guia-acciones" });
          if (f.ir) acc.appendChild(el("a", { class: "guia-bt", href: self.url(f.ir), texto: "Abrir", onclick: function (ev) { ev.preventDefault(); self.llevaA({ ir: f.ir }); } }));
          if (f.senala) acc.appendChild(el("button", { class: "guia-bt", texto: "Ens\u00e9\u00f1amelo", onclick: function () { self.llevaA(f); } }));
          if (self.puedeHacer(f.tarea)) acc.appendChild(el("button", { class: "guia-bt p", texto: "Hazlo conmigo", onclick: function () { self.empiezaTarea(f.tarea); } }));
          ul.appendChild(el("li", { class: "guia-item", style: "cursor:default;display:block" }, [el("b", { texto: f.titulo }), el("small", null, [rico(f.texto)]), acc]));
        });
        zona.appendChild(ul);
      });
      if (!zona.childNodes.length) zona.appendChild(el("p", { class: "guia-aviso", texto: "Nada con esas palabras para tu rol." }));
    };
    caja.addEventListener("input", pinta);
    this.cuerpo.appendChild(el("div", { class: "guia-buscar" }, [caja]));
    this.cuerpo.appendChild(zona);
    pinta();
  };

  // ---------- moverse por la aplicación y señalar ----------
  Guia.prototype.estaEn = function (ir) {
    var limpia = function (x) { return x.length > 1 ? x.replace(/\/(?=$|\?)/, "") : x; };
    var r = limpia(this.ruta().split("#")[0]), destino = limpia(String(ir).split("#")[0]);
    if (destino.indexOf("*") >= 0) return new RegExp("^" + destino.replace(/[.?+^$()|[\]\\]/g, "\\$&").replace(/\*/g, ".*") + "$").test(r.split("?")[0]);
    return r === destino || r.split("?")[0] === destino;
  };
  Guia.prototype.url = function (ir) { var b = (this.g && this.g.base) || ""; return /^\/(?!\/)/.test(ir) ? b + ir : ir; };
  Guia.prototype.llevaA = function (cosa, soloSenalar) {
    var w = this.ventana();
    if (cosa.ir && !this.estaEn(cosa.ir)) {
      if (soloSenalar) return;
      if (cosa.ir.indexOf("*") >= 0) return; // pantalla con datos propios: la elige la persona
      this.guardaEstado({ foco: cosa.senala || null });
      try { w.location.assign(this.url(cosa.ir)); } catch (e) {}
      return;
    }
    this.senala(cosa.senala, cosa.nota);
  };
  Guia.prototype.alCambiarDePantalla = function () {
    var e = this.estado();
    if (e.foco) { this.guardaEstado({ foco: null }); this.senala(e.foco); }
    if (!this.panel || this.panel.hidden) return;
    if (this.vista === "tareas" || this.vista === "empezar") this.ver(this.vista);
  };

  Guia.prototype.busca = function (sel) {
    if (!sel) return null;
    try { var d = this.ventana().document, n = d.querySelector(sel); return n && n.getClientRects().length ? n : null; } catch (e) { return null; }
  };
  Guia.prototype.senala = function (sel, nota) {
    var self = this;
    this.quitaFoco();
    if (!sel) return;
    this.focoSel = sel; this.focoNota = nota;
    var intentos = 0;
    var prueba = function () {
      var n = self.busca(sel);
      if (n) { n.scrollIntoView({ block: "center", behavior: "smooth" }); setTimeout(function () { self.recolocaFoco(); }, 350); }
      else if (++intentos < 15) setTimeout(prueba, 300);
    };
    prueba();
  };
  Guia.prototype.recolocaFoco = function () {
    if (!this.focoSel) return;
    var n = this.busca(this.focoSel);
    var d; try { d = this.ventana().document; } catch (e) { return; }
    if (!n) { if (this.foco) this.foco.style.display = "none"; return; }
    if (!this.foco || this.foco.ownerDocument !== d) {
      ponCss(d, this.g.marca || {});
      this.foco = d.createElement("div"); this.foco.className = "guia-foco"; d.body.appendChild(this.foco);
    }
    var r = n.getBoundingClientRect(), m = 6;
    this.foco.style.display = "block";
    this.foco.style.left = (r.left - m) + "px"; this.foco.style.top = (r.top - m) + "px";
    this.foco.style.width = (r.width + 2 * m) + "px"; this.foco.style.height = (r.height + 2 * m) + "px";
  };
  Guia.prototype.quitaFoco = function () {
    this.focoSel = null;
    if (this.foco) { this.foco.remove(); this.foco = null; }
  };

  // Avance solo: un paso con «hecho» se da por hecho cuando se llega a una pantalla, aparece algo o se toca algo.
  Guia.prototype.comprueba = function () {
    var e = this.estado();
    if (!e.tarea || !this.panel || this.panel.hidden) return;
    var t = this.tarea(e.tarea); if (!t) return;
    var p = t.pasos[e.paso || 0]; if (!p || !p.hecho) return;
    var h = p.hecho, ok = false;
    if (h.ruta) ok = this.estaEn(h.ruta);
    if (h.existe) ok = !!this.busca(h.existe);
    if (h.clic) ok = this.clicado === h.clic;
    if (ok) {
      this.clicado = null;
      if ((e.paso || 0) >= t.pasos.length - 1) this.terminaTarea(t); else this.irAPaso((e.paso || 0) + 1);
    }
  };
  Guia.prototype.engancharClics = function () {
    var self = this, d;
    try { d = this.ventana().document; } catch (e) { return; }
    if (d.__guiaClics) return; d.__guiaClics = true;
    d.addEventListener("click", function (ev) {
      var e = self.estado(); if (!e.tarea) return;
      var t = self.tarea(e.tarea); if (!t || !ev.target.closest) return;
      // Si la persona se adelanta y toca lo de un paso posterior, la guía salta hasta allí.
      for (var k = e.paso || 0; k < t.pasos.length; k++) {
        var h = t.pasos[k].hecho;
        if (h && h.clic && ev.target.closest(h.clic)) {
          if (k === (e.paso || 0)) self.clicado = h.clic;
          else setTimeout(function (kk) { return function () { if (kk >= t.pasos.length - 1) self.terminaTarea(t); else self.irAPaso(kk + 1); }; }(k), 0);
          return;
        }
      }
    }, true);
  };

  // ---------- arranque ----------
  var api = {
    version: VERSION,
    iniciar: function (opciones) { var g = new Guia(opciones); return g.cargar(); },
  };
  window.Guia = api;

  var script = document.currentScript;
  // Dentro del visor de página partida, la guía ya está fuera, a un lado: aquí no se repite.
  var enVisor = false;
  try { enVisor = window.self !== window.top && !!window.top.Guia; } catch (e) {}
  if (script && script.getAttribute("data-guion") && !enVisor) {
    var arranca = function () {
      api.iniciar({ guion: script.getAttribute("data-guion"), papel: script.getAttribute("data-papel") || undefined })
        .then(function (g) { api.actual = g; })
        .catch(function (e) { if (window.console) console.warn("Gu\u00eda: no se pudo cargar el guion", e); });
    };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", arranca); else arranca();
  }
})();

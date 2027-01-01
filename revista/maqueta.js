// Reparte el texto de cada artículo por sus páginas, equilibra la última y avisa de lo que no quepa. Sin red y sin azar.
(function () {
  const avisos = [];
  const desborda = (t) => t.scrollWidth > t.clientWidth + 1 || t.scrollHeight > t.clientHeight + 1;
  function parte(p, caja) { // cuánto de este párrafo cabe: lo demás pasa a la página siguiente
    const total = p.textContent, cortes = [];
    for (let i = 0; i < total.length; i++) if (total[i] === " ") cortes.push(i);
    const quita = (nodo, desde) => {
      const r = document.createRange(), w = document.createTreeWalker(nodo, NodeFilter.SHOW_TEXT); let n, a = 0;
      while ((n = w.nextNode())) { if (a + n.length >= desde) { r.setStart(n, desde - a); break; } a += n.length; }
      r.setEndAfter(nodo.lastChild); return r.extractContents();
    };
    const prueba = (c) => { const q = p.cloneNode(true); quita(q, c); p.replaceWith(q); const m = desborda(caja); q.replaceWith(p); return !m; };
    let lo = -1, hi = cortes.length - 1;
    while (lo < hi) { const m = Math.ceil((lo + hi) / 2); if (prueba(cortes[m])) lo = m; else hi = m - 1; }
    if (lo < 0 || cortes[lo] < 90 || total.length - cortes[lo] < 60) return null;
    const q = document.createElement("p"); q.className = "sigue"; q.append(quita(p, cortes[lo])); return q;
  }
  function articulo(art) {
    const cuerpo = [...art.querySelector("template.cuerpo").content.children].map((n) => document.importNode(n, true));
    const modelo = art.querySelector("template.otra"), fin = art.querySelector("template.fin");
    let caja = art.querySelector(".texto"), n = 1;
    while (cuerpo.length) {
      const x = cuerpo.shift(); caja.append(x);
      if (!desborda(caja)) continue;
      let resto = x.tagName === "P" && !x.classList.contains("nota") ? parte(x, caja) : null;
      if (resto) cuerpo.unshift(resto); else { x.remove(); cuerpo.unshift(x); }
      while (caja.lastElementChild && caja.lastElementChild.tagName === "H3") { cuerpo.unshift(caja.lastElementChild); caja.lastElementChild.remove(); }
      const nueva = document.importNode(modelo.content, true).firstElementChild; art.append(nueva); caja = nueva.querySelector(".texto");
      if (++n > Number(art.dataset.hojas || 9)) { avisos.push("Bucle en " + art.dataset.id); return; }
    }
    caja.classList.add("final");
    const pag = caja.closest(".pag"), c = document.importNode(fin.content, true).firstElementChild; pag.append(c);
    const sobra = () => c.scrollHeight > c.clientHeight + 1;
    const datos = c.querySelector(".datos"), porque = c.querySelector(".porque");
    if (sobra() && porque) porque.classList.add("peq");
    if (sobra() && datos) while (datos.children.length > 3) datos.lastElementChild.remove();
    if (sobra() && porque) porque.remove();
    if (sobra() && datos) datos.remove();
    if (porque && porque.isConnected && !porque.classList.contains("peq")) { // si sobra sitio, la frase crece: nunca una caja vacía
      const q = porque.querySelector("p"); let t = 17;
      while (t < 34 && q.getBoundingClientRect().height < porque.clientHeight * 0.55) { q.style.fontSize = ++t + "pt"; if (sobra()) { q.style.fontSize = --t + "pt"; break; } }
    }
    if (sobra()) avisos.push("No cabe el cierre de " + art.dataset.id);
    const m = Number(art.dataset.paginas || 0); if (m && m !== n) avisos.push(art.dataset.id + ": ocupa " + n + " páginas y el plan dice " + m);
    const usado = caja.getBoundingClientRect().height / pag.getBoundingClientRect().height;
    if (usado < 0.14) avisos.push("Muy poco texto en la última página de " + art.dataset.id);
  }
  function ajusta(caja) { // listas que se recortan por el final hasta caber
    const it = [...caja.querySelectorAll("[data-quitable]")].sort((a, b) => a.dataset.quitable - b.dataset.quitable);
    const marco = caja.closest(".pag");
    const mal = () => desborda(caja) || caja.getBoundingClientRect().bottom > marco.getBoundingClientRect().bottom - Number(caja.dataset.margen || 45);
    let q = 0; while (it.length && mal()) { it.pop().remove(); q++; }
    caja.querySelectorAll("h3").forEach((h) => { if (!h.nextElementSibling || h.nextElementSibling.tagName === "H3") h.remove(); });
    if (mal()) avisos.push("No cabe: " + (caja.dataset.nombre || caja.className));
    if (q) caja.dataset.quitados = q;
  }
  function flujo() { // el diario: una sola fila de noticias, en su orden, por las dos páginas; si no caben, se aprietan primero las menos importantes
    const t = document.getElementById("flujo"); if (!t) return;
    const cajas = [...document.querySelectorAll(".flujo")], todo = [...t.content.children].map((n) => document.importNode(n, true));
    const ps = todo.filter((n) => n.classList.contains("np")), imp = (n) => +n.dataset.imp, ana = (n) => n.classList.contains("ana");
    const nivel = (n, v) => { n.dataset.n = v; };
    ps.forEach((n) => nivel(n, imp(n) >= 4 || ana(n) ? 3 : 2));
    const fijas = [...ps].sort((a, b) => !!b.querySelector("img") - !!a.querySelector("img") || imp(b) - imp(a)).slice(0, 5); // las cinco de más peso conservan su texto aunque el día venga cargado
    const titulo = (n) => /^H/.test(n.tagName);
    const lista = () => { const q = todo.filter((n) => n.dataset.n !== "0"); // sin títulos que se hayan quedado sin noticias
      return q.filter((n, i) => !titulo(n) || (q.slice(i + 1).find((x) => !titulo(x) || x.tagName <= n.tagName) || n).classList.contains("np")); };
    const pon = () => { // ¿cabe todo?
      const q = lista(); let hechos = 0;
      for (const c of cajas) {
        const resto = q.slice(hechos); if (!resto.length) { c.replaceChildren(); continue; }
        const sigue = [];
        if (hechos) for (const tag of ["H3", "H4"]) { // lo que sigue en la otra página repite su título
          if (titulo(resto[0]) && (resto[0].tagName === "H3" || tag === "H4")) break;
          const i = q.slice(0, hechos).map((n) => n.tagName).lastIndexOf(tag); if (i < 0 || (tag === "H4" && i < q.slice(0, hechos).map((n) => n.tagName).lastIndexOf("H3"))) continue;
          const k = q[i].cloneNode(true); delete k.dataset.m; if (tag === "H3") k.textContent += " · sigue"; sigue.push(k);
        }
        let lo = 0, hi = resto.length;
        while (lo < hi) { const m = Math.ceil((lo + hi) / 2); c.replaceChildren(...sigue, ...resto.slice(0, m)); if (desborda(c)) hi = m - 1; else lo = m; }
        while (lo && lo < resto.length && titulo(resto[lo - 1])) lo--;
        c.replaceChildren(...sigue, ...resto.slice(0, lo)); hechos += lo;
      }
      return hechos === q.length;
    };
    const baja = [[2, 2, 1], [3, 2, 1], [4, 3, 2], [1, 1, 0], [2, 1, 0], [4, 2, 1], [5, 3, 2], [3, 1, 0], [4, 1, 0]];
    let ok = pon();
    if (!ok) fijas.forEach((n) => { if (!ana(n) && !n.querySelector("img")) nivel(n, 2); });
    for (const [i, de, a] of baja) {
      const q = ps.filter((n) => !ana(n) && !fijas.includes(n) && imp(n) === i && +n.dataset.n === de).reverse();
      while (!ok && q.length) { nivel(q.shift(), a); ok = pon(); }
    }
    for (const n of fijas) if (!ok && !ana(n)) { nivel(n, 1); ok = pon(); }
    if (!ok) avisos.push("Las noticias no caben en las dos páginas");
    for (const n of [...ps].sort((a, b) => imp(b) - imp(a))) if (ok && n.dataset.n === "0") { nivel(n, 1); if (!pon()) { nivel(n, 0); pon(); } }
    for (const n of [...ps].sort((a, b) => imp(b) - imp(a))) while (ok && +n.dataset.n < 3 && +n.dataset.n > 0) { const v = +n.dataset.n; nivel(n, v + 1); if (!pon()) { nivel(n, v); pon(); break; } }
    cajas.at(-1).style.columnFill = "balance";
    if (desborda(cajas.at(-1))) cajas.at(-1).style.columnFill = "auto";
    const fuera = ps.filter((n) => n.dataset.n === "0").length, mas = document.querySelector("[data-mas]");
    if (fuera && mas) mas.textContent = fuera === 1 ? "Hay una noticia más en moticias.com. " : "Hay " + fuera + " noticias más en moticias.com. ";
    const pags = [...document.querySelectorAll(".pag")];
    document.querySelectorAll("[data-ir]").forEach((x) => {
      const d = document.querySelector('.flujo [data-m="' + x.dataset.ir + '"],[data-ancla="' + x.dataset.ir + '"]');
      if (!d) { x.closest("a").remove(); return; }
      d.id = x.dataset.ir; x.textContent = pags.indexOf(d.closest(".pag")) + 1;
    });
    document.querySelectorAll("[data-pg]").forEach((x) => { // las llamadas de la portada: en qué página ha quedado cada noticia; la que no cabe, remite a la web
      const d = document.querySelector('.flujo .np[data-id="' + x.dataset.pg + '"]');
      x.textContent = d && d.dataset.n !== "0" ? "Página " + (pags.indexOf(d.closest(".pag")) + 1) : "En moticias.com";
    });
  }
  window.maquetar = async function () {
    await Promise.all([...document.fonts].map((f) => f.load().catch(() => null))); // todas, también las que solo usa lo que aún no está en la página (las noticias del diario): si llegan después de medir, el texto cambia de alto
    await document.fonts.ready;
    await Promise.all([...document.images].map((i) => i.decode().catch(() => avisos.push("Foto que no carga: " + i.src))));
    const tf = document.getElementById("flujo"); // también en las noticias del diario antes de medirlas: el guion que no parte cambia las líneas
    [...document.querySelectorAll("h1,h2,h3,.t,a.it"), ...(tf ? tf.content.querySelectorAll("h1,h2,h3,.t,a.it") : [])].forEach((h) => { // «C-5» y «N-121-A» no se parten al final de una línea
      const w = document.createTreeWalker(h, NodeFilter.SHOW_TEXT); let t;
      while ((t = w.nextNode())) t.data = t.data.replace(/\b([A-Z]{1,3}|\d{1,3})-(?=[0-9A-Z])/g, "$1-\u2060");
    });
    flujo();
    document.querySelectorAll("article.art").forEach(articulo);
    document.querySelectorAll("[data-qr]").forEach((s) => { const q = qrcode(0, "M"); q.addData(s.dataset.qr); q.make(); s.outerHTML = q.createSvgTag({ cellSize: 2, margin: 0, scalable: true }); });
    document.querySelectorAll(".ajusta").forEach(ajusta);
    document.querySelectorAll(".lead").forEach((l) => { // la apertura entera: antes que taparla, se aprieta la página y se quita su última frase
      const mal = () => { const b = l.getBoundingClientRect().bottom + 1; return [...l.querySelectorAll("h1,p,figure")].some((x) => x.getBoundingClientRect().bottom > b); };
      if (mal()) l.closest(".pag").classList.add("justo");
      const p = l.querySelector("p");
      while (mal()) {
        const f = p.textContent.split(/(?<=[.!?»])\s+(?=[A-ZÁÉÍÓÚÑ«¿¡0-9])/); if (f.length < 2) break;
        f.pop(); p.textContent = f.join(" ");
      }
      if (mal()) avisos.push("La apertura no cabe en su sitio");
    });
    const sale = () => [...document.querySelectorAll(".flujo")].some((c) => c.scrollWidth > c.clientWidth + 1 || c.scrollHeight > c.clientHeight + 1);
    await document.fonts.ready;
    if (sale()) flujo(); // el pie, la apertura o una letra que llega tarde han cambiado el alto después de repartir
    if (sale()) avisos.push("Las noticias del diario se salen de su columna");
    const pags = [...document.querySelectorAll(".pag")];
    pags.forEach((p, i) => { const s = p.querySelector(".pie strong"); if (s) s.textContent = i + 1;
      const m = p.getBoundingClientRect(), pie = p.querySelector(":scope > .pie"), man = p.querySelector(":scope > .mancheta");
      if (pie && man && man.getBoundingClientRect().bottom > pie.getBoundingClientRect().top) avisos.push("El sumario no cabe en la página " + (i + 1));
      if (p.scrollHeight > p.clientHeight + 2) avisos.push("Contenido más alto que la página " + (i + 1));
      p.querySelectorAll("h1,h2,p,.datos,.leer,.fuente,figcaption,.graf,.it,.np").forEach((x) => { const r = x.getBoundingClientRect(); if (r.width && (r.bottom > m.bottom - 8 || r.right > m.right + 2)) avisos.push("Se sale en la página " + (i + 1) + ": " + x.textContent.trim().slice(0, 50)); });
    });
    const num = {}; document.querySelectorAll("[data-id]").forEach((x) => { const p = x.matches(".pag") ? x : x.querySelector(".pag"); num[x.dataset.id] = pags.indexOf(p) + 1; });
    document.querySelectorAll("[data-pag]").forEach((x) => { x.textContent = num[x.dataset.pag] || "?"; if (!num[x.dataset.pag]) avisos.push("Sumario sin página: " + x.dataset.pag); });
    return { paginas: pags.length, avisos: [...new Set(avisos)] };
  };
})();

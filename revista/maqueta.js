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
      if (++n > 9) { avisos.push("Bucle en " + art.dataset.id); return; }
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
  window.maquetar = async function () {
    await document.fonts.ready;
    await Promise.all([...document.images].map((i) => i.decode().catch(() => avisos.push("Foto que no carga: " + i.src))));
    document.querySelectorAll("h1,h2,h3").forEach((h) => { // «C-5» y «N-121-A» no se parten al final de una línea
      const w = document.createTreeWalker(h, NodeFilter.SHOW_TEXT); let t;
      while ((t = w.nextNode())) t.data = t.data.replace(/\b([A-Z]{1,3}|\d{1,3})-(?=[0-9A-Z])/g, "$1-\u2060");
    });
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
    const pags = [...document.querySelectorAll(".pag")];
    pags.forEach((p, i) => { const s = p.querySelector(".pie strong"); if (s) s.textContent = i + 1;
      const m = p.getBoundingClientRect();
      p.querySelectorAll("h1,h2,p,.datos,.leer,.fuente,figcaption,.graf,.it").forEach((x) => { const r = x.getBoundingClientRect(); if (r.width && (r.bottom > m.bottom - 8 || r.right > m.right + 2)) avisos.push("Se sale en la página " + (i + 1) + ": " + x.textContent.trim().slice(0, 50)); });
    });
    const num = {}; document.querySelectorAll("[data-id]").forEach((x) => { const p = x.matches(".pag") ? x : x.querySelector(".pag"); num[x.dataset.id] = pags.indexOf(p) + 1; });
    document.querySelectorAll("[data-pag]").forEach((x) => { x.textContent = num[x.dataset.pag] || "?"; if (!num[x.dataset.pag]) avisos.push("Sumario sin página: " + x.dataset.pag); });
    return { paginas: pags.length, avisos: [...new Set(avisos)] };
  };
})();

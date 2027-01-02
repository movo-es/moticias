/* Transport IQ by movo · panel de los suscriptores (cambio OpenSpec transport-iq-suscriptores, 22-12-2026).
   Todo lo que se enseña sale del paquete diario que prepara la biblioteca (movo-es/conocimiento); aquí no se inventa ni se redondea nada.
   Las frases salen de reglas fijas, sin IA. Todo texto de fuera pasa por H(), que lo escapa.
   Con window.IQ_DATOS (laboratorio) no usa la red: es como se ve en movo.es/pruebas. */
(() => {
  'use strict';

  // ---------------------------------------------------------------- piezas
  const $ = (s, d = document) => d.querySelector(s);
  const $$ = (s, d = document) => [...d.querySelectorAll(s)];
  const crudo = (s) => ({ crudo: s });
  const pon = (x) => x == null || x === false || x === true ? '' : Array.isArray(x) ? x.map(pon).join('')
    : typeof x === 'object' ? x.crudo : String(x).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
  const H = (trozos, ...v) => crudo(trozos.reduce((s, t, i) => s + t + (i < v.length ? pon(v[i]) : ''), ''));
  const dir = (u) => /^https?:\/\//.test(u || '') ? u : '#';
  const plano = (s) => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

  const N = (v, d = 0) => new Intl.NumberFormat('es-ES', { useGrouping: 'always', minimumFractionDigits: d, maximumFractionDigits: d }).format(v);
  const eur = (v, d = 0) => `${N(v, d)} €`;
  const signo = (v, d = 1) => `${v > 0 ? '+' : ''}${N(v, d)}`;
  const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
  const dia = (f) => { const [a, m, d] = f.split('-'); return `${+d} ${MESES[m - 1].slice(0, 3)} ${a}`; };
  const diaLargo = (f) => { const [a, m, d] = f.split('-'); return `${+d} de ${MESES[m - 1]} de ${a}`; };
  const periodo = (f, frecuencia) => {
    const [a, m] = f.split('-');
    if (frecuencia === 'semanal') return dia(f);
    if (frecuencia === 'trimestral') return `${Math.ceil(m / 3)}.º trimestre ${a}`;
    return `${MESES[m - 1].slice(0, 3)} ${a}`;
  };
  const hoy = () => new Date().toLocaleDateString('sv-SE', { timeZone: 'Europe/Madrid' });
  const faltan = (f) => Math.round((Date.parse(f) - Date.parse(hoy())) / 864e5);

  const ROLES = [['operador', 'Operador'], ['administracion', 'Administración'], ['proveedor', 'Proveedor o fabricante']];
  const ROL_DE = { administracion: 'administracion', comprador: 'administracion', proveedor: 'proveedor', fabricante: 'proveedor' };
  const SEGMENTOS = [['discrecional', 'Discrecional'], ['laboral', 'Especial laboral'], ['escolar', 'Especial escolar'], ['transfer', 'Traslados y aeropuertos'], ['publico', 'Transporte público']];
  const TIPO_CONCURSO = { escolar: 'Escolar', adaptado: 'Adaptado', publico: 'Transporte público', discrecional: 'Discrecional', laboral: 'Laboral', demanda: 'A demanda', consultoria: 'Consultoría', otros: 'Otros' };
  const VISTAS = [['hoy', 'Hoy'], ['parati', 'Para ti'], ['boletin', 'Boletín'], ['indicadores', 'Indicadores'], ['concursos', 'Concursos'], ['adjudicaciones', 'Adjudicaciones'], ['normas', 'Normas'], ['costes', 'Costes'], ['modelos', 'Modelos'], ['informes', 'Informes'], ['metodo', 'Método']];
  const LEGAL = 'https://www.moticias.com/privacidad/';

  const E = { modo: 'puerta', yo: null, datos: null, formulario: null, muestra: null, aviso: '', rol: 'operador', segmentos: SEGMENTOS.map((s) => s[0]), visto: new Set(), f: {} };

  // ---------------------------------------------------------------- red
  async function pide(accion, cuerpo) {
    let r;
    try {
      r = await fetch(`/api/iq?a=${accion}`, cuerpo ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) } : {});
    } catch {
      throw Object.assign(new Error('No hay conexión. Prueba otra vez dentro de un momento.'), { estado: 0 });
    }
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw Object.assign(new Error(d.error || 'Algo no ha funcionado. Prueba otra vez dentro de un momento.'), { estado: r.status });
    return d;
  }
  /* Qué se usa, para el informe semanal: una vez por cosa y visita, y sin molestar si falla. */
  function apunta(tipo, objeto) {
    const clave = `${tipo}:${objeto}`;
    if (E.modo !== 'dentro' || E.visto.has(clave)) return;
    E.visto.add(clave);
    pide('evento', { tipo, objeto: String(objeto).slice(0, 120) }).catch(() => {});
  }

  // ---------------------------------------------------------------- gráficos
  const chispa = (i) => {
    const v = i.serie.slice(-60).map((p) => p[1]);
    const min = Math.min(...v), alto = (Math.max(...v) - min) || 1;
    const puntos = v.map((y, k) => `${(k / (v.length - 1 || 1) * 146 + 2).toFixed(1)},${(31 - (y - min) / alto * 28).toFixed(1)}`).join(' ');
    return crudo(`<svg viewBox="0 0 150 34" preserveAspectRatio="none" aria-hidden="true"><polyline points="${puntos}" fill="none" stroke="var(--s1)" stroke-width="2" vector-effect="non-scaling-stroke"/></svg>`);
  };
  function escala(min, max) {
    const bruto = (max - min || Math.abs(max) || 1) / 4, base = 10 ** Math.floor(Math.log10(bruto));
    const paso = [1, 2, 2.5, 5, 10].map((m) => m * base).find((p) => p >= bruto);
    const marcas = [];
    for (let v = Math.floor(min / paso) * paso; v < max + paso * 0.999; v += paso) marcas.push(+v.toPrecision(12));
    return { marcas, paso };
  }
  /* Línea con cruz y etiqueta al pasar por encima; con teclado, las flechas. La tabla de debajo dice lo mismo. */
  function dibuja(caja) {
    const i = E.datos.indicadores.find((x) => x.id === caja.dataset.graf);
    const ancho = Math.max(280, caja.clientWidth), alto = ancho < 500 ? 230 : 300;
    const v = i.serie.map((p) => p[1]), { marcas, paso } = escala(Math.min(...v), Math.max(...v));
    const dec = Math.min(i.decimales, Math.max(0, -Math.floor(Math.log10(paso) + 1e-9)) + (paso.toString().includes('25') ? 1 : 0));
    const izq = Math.max(...marcas.map((m) => N(m, dec).length)) * 7.4 + 12, der = 10, arriba = 10, abajo = 28;
    const min = marcas[0], max = marcas.at(-1), n = i.serie.length;
    const X = (k) => izq + (n > 1 ? k / (n - 1) : 0.5) * (ancho - izq - der), Y = (y) => arriba + (max - y) / (max - min) * (alto - arriba - abajo);
    const cada = Math.max(1, Math.ceil(n / Math.max(2, Math.floor((ancho - izq) / 110))));
    const fechas = i.serie.map((p, k) => [p[0], k]).filter(([, k]) => k % cada === 0 && X(k) < ancho - 40);
    caja.innerHTML = `<svg viewBox="0 0 ${ancho} ${alto}" role="img" aria-label="${pon(`${i.nombre}, de ${periodo(i.serie[0][0], i.frecuencia)} a ${periodo(i.fecha, i.frecuencia)}. Último dato: ${N(i.valor, i.decimales)} ${i.unidad}.`)}">
      ${marcas.map((m) => `<line class="guia" x1="${izq}" x2="${ancho - der}" y1="${Y(m)}" y2="${Y(m)}"/><text x="${izq - 8}" y="${Y(m) + 4}" text-anchor="end">${N(m, dec)}</text>`).join('')}
      ${fechas.map(([f, k]) => `<text x="${X(k)}" y="${alto - 6}" text-anchor="${k ? 'middle' : 'start'}">${MESES[f.slice(5, 7) - 1].slice(0, 3)} ${f.slice(0, 4)}</text>`).join('')}
      <polyline class="linea" points="${i.serie.map((p, k) => `${X(k).toFixed(1)},${Y(p[1]).toFixed(1)}`).join(' ')}"/>
      <line class="cruz" y1="${arriba}" y2="${alto - abajo}" visibility="hidden"/><circle class="punto" r="5" cx="${X(n - 1)}" cy="${Y(v[n - 1])}"/></svg><div class="globo" hidden></div>`;
    const cruz = $('.cruz', caja), punto = $('.punto', caja), globo = $('.globo', caja);
    let k = n - 1;
    const pinta = (nuevo) => {
      k = Math.max(0, Math.min(n - 1, nuevo));
      cruz.setAttribute('x1', X(k)); cruz.setAttribute('x2', X(k)); cruz.setAttribute('visibility', 'visible');
      punto.setAttribute('cx', X(k)); punto.setAttribute('cy', Y(v[k]));
      globo.textContent = `${periodo(i.serie[k][0], i.frecuencia)}: ${N(v[k], i.decimales)} ${i.unidad}`;
      globo.hidden = false;
      const medio = globo.offsetWidth / 2;
      globo.style.left = `${Math.max(medio, Math.min(ancho - medio, X(k)))}px`;
      globo.style.top = `${Math.max(44, Y(v[k]))}px`;
    };
    const quita = () => { cruz.setAttribute('visibility', 'hidden'); globo.hidden = true; punto.setAttribute('cx', X(n - 1)); punto.setAttribute('cy', Y(v[n - 1])); };
    caja.onpointermove = caja.onpointerdown = (e) => pinta(Math.round((e.clientX - caja.getBoundingClientRect().left - izq) / (ancho - izq - der) * (n - 1)));
    caja.onpointerleave = caja.onblur = quita;
    caja.onkeydown = (e) => { const paso = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (paso) { e.preventDefault(); pinta(k + paso); } };
  }
  /* Barras horizontales; lo negativo sale a la izquierda del cero y en rosa, siempre con su cifra. `marca` es la raya de comparación. */
  /* «tope» fija el final de la escala cuando lo hay (una correlación llega como mucho a 1); sin él, la barra más larga llena el hueco. */
  function barras(filas, tope = 0) {
    const todo = filas.flatMap((f) => [f.v, f.marca ?? 0]).concat(0, tope), min = Math.min(...todo), max = Math.max(...todo);
    const p = (v) => (v - min) / (max - min || 1) * 100;
    return H`<div class="barras">${filas.map((f) => H`<div><span>${f.nombre}</span><u><i class="${f.v < 0 ? 'resta' : ''}" style="left:${p(Math.min(0, f.v)).toFixed(1)}%;width:${Math.abs(p(f.v) - p(0)).toFixed(1)}%"></i>${f.marca != null && H`<em style="left:${p(f.marca).toFixed(1)}%"></em>`}</u><b>${f.texto}</b></div>`)}</div>`;
  }

  // ---------------------------------------------------------------- lecturas por reglas fijas
  const ind = (id) => E.datos.indicadores.find((i) => i.id === id);
  const conUnidad = (i, v = i.valor) => `${N(v, i.decimales)} ${i.unidad}`;
  const cambio = (i) => i.variacion == null ? 'sin comparación' : `${signo(i.variacion)} ${i.variacion_en}`;
  const estado = (i) => {
    const raro = i.estado === 'fuera de lo habitual', mueve = i.estado === 'se mueve';
    // z compara el cambio de un año (o el nivel, si base es «nivel») con su propia historia
    const sube = i.variacion > 0, mas = (i.z > 0) === sube;
    const texto = !raro && !mueve ? (i.estado === 'habitual' ? 'Lo habitual' : 'Sin historia suficiente')
      : i.base === 'nivel' ? `${raro ? 'Muy por' : 'Por'} ${i.z > 0 ? 'encima' : 'debajo'} de su nivel normal`
        : `${sube ? 'Sube' : 'Baja'} ${raro ? 'mucho ' : ''}${mas ? 'más' : 'menos'} de lo normal`;
    return H`<span class="estado ${raro ? 'fuera' : mueve ? 'mueve' : ''}">${texto}</span>`;
  };
  const mios = (lista) => lista.filter((i) => i.segmentos.some((s) => E.segmentos.includes(s)));
  const destacados = () => mios(E.datos.indicadores).filter((i) => ['fuera de lo habitual', 'se mueve'].includes(i.estado)).sort((a, b) => Math.abs(b.z) - Math.abs(a.z));
  const abiertos = () => E.datos.concursos.filter((c) => c.cierre && c.cierre >= hoy()).sort((a, b) => a.cierre.localeCompare(b.cierre));
  const mioConcurso = (c) => E.segmentos.includes(c.segmento) || (c.segmento === 'adaptado' && E.segmentos.includes('escolar')) || (c.segmento === 'demanda' && E.segmentos.includes('publico')) || ['otros', 'consultoria'].includes(c.segmento);
  const plazo = (c) => { const n = faltan(c.cierre); return n <= 0 ? 'cierra hoy' : n === 1 ? 'cierra mañana' : `cierra en ${n} días`; };

  // ---------------------------------------------------------------- trozos comunes
  const opciones = (lista, elegido) => lista.map(([v, t]) => H`<option value="${v}" ${v === elegido && crudo('selected')}>${t}</option>`);
  const selRol = () => H`<label>Leer como<select data-rol>${opciones(ROLES, E.rol)}</select></label>`;
  const fuera = (url, texto, ev = '') => H`<a href="${dir(url)}" target="_blank" rel="noopener" data-ev="${ev}">${texto}</a>`;
  // Solo llega con `transport_iq.para_quien` encendido; el servidor lo quita si no.
  const paraQuien = (c) => (c.para_quien?.length || c.parecidos?.frase) && H`<details><summary>Para quién es</summary><ul class="peq">${(c.para_quien || []).map((f) => H`<li>${f}</li>`)}${c.parecidos?.frase && H`<li>${c.parecidos.frase}</li>`}</ul></details>`;
  const filaConcurso = (c) => H`<li><div><h3>${fuera(c.url, c.titulo, `concurso:${c.cierre}`)}</h3>
    <p class="peq">${[c.organo, c.comunidad, TIPO_CONCURSO[c.segmento] || c.segmento].filter(Boolean).join(' · ')}</p>${paraQuien(c)}</div>
    <p class="dato">${c.importe ? eur(c.importe) : 'Sin importe'}<small class="${faltan(c.cierre) <= 7 ? 'urge' : ''}">${plazo(c)}, ${dia(c.cierre)}</small></p></li>`;
  const filaBoe = (b) => H`<li class="apila"><div><h3>${fuera(b.url, b.titulo, `norma:${b.id}`)}</h3><p class="peq">BOE del ${dia(b.fecha)}</p></div></li>`;
  const deseo = () => H`<section class="deseo noimprime" aria-labelledby="d-t"><div><h2 id="d-t">Me gustaría encontrar aquí…</h2>
    <p class="peq">Un dato, un aviso, un informe, una comparación. Leemos cada propuesta, miramos si tiene sentido y si se puede hacer, y te lo decimos.</p></div>
    <form data-form="deseo"><label>Tu propuesta<textarea name="texto" maxlength="1000" required></textarea></label><button class="si">Enviar propuesta</button><p class="dice" role="status" hidden></p></form></section>`;

  // ---------------------------------------------------------------- pantallas
  const P = {};

  P.hoy = () => {
    const raros = destacados(), ab = abiertos().filter(mioConcurso), pronto = ab.filter((c) => faltan(c.cierre) <= 7);
    const modelos = E.datos.modelos.filter((m) => m.fase === 'suscriptor');
    return H`<h1>Lo que se mueve en el transporte de viajeros</h1>
      <p class="ent">Lectura del ${diaLargo(E.datos.dia)}, para ${E.rol === 'operador' ? 'un operador de autobús' : E.rol === 'administracion' ? 'una administración o quien contrata transporte' : 'un proveedor o fabricante'}.</p>
      <div class="filtros noimprime">${selRol()}</div>
      <div class="cifras"><a href="#concursos"><strong>${ab.length}</strong><span>concursos abiertos de lo tuyo</span></a>
        <a href="#concursos"><strong>${pronto.length}</strong><span>cierran en 7 días o menos</span></a>
        <a href="#indicadores"><strong>${raros.filter((i) => i.estado === 'fuera de lo habitual').length}</strong><span>indicadores fuera de lo normal</span></a></div>
      <div class="dos"><section><h2>Lo que se sale de lo normal</h2>
        ${raros.length ? H`<ul class="filas">${raros.slice(0, 6).map((i) => H`<li><div><h3><a href="#indicadores/${i.id}">${i.nombre}</a></h3><p>${i.lecturas[E.rol]}</p>${estado(i)}</div>
          <p class="dato">${cambio(i)}<small>${conUnidad(i)}<br>${periodo(i.fecha, i.frecuencia)}</small></p></li>`)}</ul>` : H`<p>Hoy todo está dentro de lo habitual.</p>`}
        <h2>Los modelos, en una frase</h2>
        <ul class="filas">${modelos.map((m) => H`<li class="apila"><div><h3><a href="#modelos">${m.nombre}</a></h3><p>${m.frase}</p></div></li>`)}</ul></section>
        <section><h2>Aún llegas a tiempo</h2><ul class="filas estrecha">${ab.filter((c) => faltan(c.cierre) > 2).slice(0, 5).map(filaConcurso)}</ul><p><a href="#concursos">Ver los ${ab.length} concursos</a></p>
        <h2>En el BOE</h2><ul class="filas">${E.datos.boe.slice(0, 4).map(filaBoe)}</ul><p><a href="#normas">Ver todas las normas</a></p></section></div>`;
  };

  P.indicadores = (id) => {
    if (id && ind(id)) return detalle(ind(id));
    const f = E.f.indicadores ||= { segmento: '', raros: false };
    const vale = (i) => (!f.segmento || i.segmentos.includes(f.segmento)) && (!f.raros || ['fuera de lo habitual', 'se mueve'].includes(i.estado));
    return H`<h1>${E.datos.indicadores.length} constantes vitales</h1>
      <p class="ent">Costes, viajeros, mercado, aduanas y lo que pasa en el mundo, siempre de la fuente original. El estado compara el cambio de cada dato con su propia historia.</p>
      <div class="filtros"><label>Para qué transporte<select data-f="segmento">${opciones([['', 'Todos'], ...SEGMENTOS], f.segmento)}</select></label>
        <label class="casilla"><input type="checkbox" data-f="raros" ${f.raros && crudo('checked')}>Solo lo que se mueve</label></div>
      ${E.datos.grupos.map((g) => { const l = E.datos.indicadores.filter((i) => i.grupo === g.id && vale(i)); return l.length > 0 && H`<h2>${g.nombre}</h2><ul class="indice">${l.map((i) => H`<li><a href="#indicadores/${i.id}">
        <span><b>${i.nombre}</b></span>${chispa(i)}<span class="dato">${conUnidad(i)}<small>${cambio(i)} · ${periodo(i.fecha, i.frecuencia)}</small></span>${estado(i)}</a></li>`)}</ul>`; })}`;
  };
  function detalle(i) {
    apunta('indicador', i.id);
    return H`<p class="miga"><a href="#indicadores">Todos los indicadores</a></p><h1>${i.nombre}</h1><p class="ent">${i.que_mide}</p>
      <div class="cifras"><div><strong>${N(i.valor, i.decimales)} <small>${i.unidad}</small></strong><span>${periodo(i.fecha, i.frecuencia)}${i.atrasado && ' · la fuente va con retraso'}</span></div>
        <div><strong>${i.variacion == null ? '–' : H`${signo(i.variacion)} <small>${i.variacion_en}</small>`}</strong><span>${i.hace_un_ano == null ? 'Todavía sin comparación de un año' : `frente a hace un año (${conUnidad(i, i.hace_un_ano)})`}</span></div>
        <div>${estado(i)}<span>${i.z == null ? 'Hacen falta más años de datos para saber qué es lo normal.' : `Comparado con ${i.muestra} lecturas anteriores.`}</span></div></div>
      <div class="graf" data-graf="${i.id}" tabindex="0"></div>
      <div class="dos"><section><h2>Qué quiere decir</h2><div class="filtros noimprime">${selRol()}</div><p>${i.lecturas[E.rol]}</p><p class="peq">Si sube: ${i.si_sube[0].toLowerCase()}${i.si_sube.slice(1)}</p></section>
        <section class="panel"><h3>De dónde sale</h3><p>${fuera(i.url, i.fuente)}</p><p class="peq">Dato ${i.frecuencia}. Leído el ${dia(i.leido.slice(0, 10))}.</p></section></div>
      <details class="mas"><summary>Ver los datos en una tabla</summary><div class="rueda"><table><thead><tr><th>Fecha</th><th class="n">${i.unidad}</th></tr></thead>
        <tbody>${[...i.serie].reverse().map((p) => H`<tr><td>${periodo(p[0], i.frecuencia)}</td><td class="n">${N(p[1], i.decimales)}</td></tr>`)}</tbody></table></div></details>`;
  }

  P.concursos = () => {
    const f = E.f.concursos ||= { segmento: '', comunidad: '', orden: 'cierre', texto: '', ver: 20 };
    const todos = abiertos(), lista = todos.filter((c) => (!f.segmento || c.segmento === f.segmento) && (!f.comunidad || c.comunidad === f.comunidad) && plano(c.titulo + c.organo).includes(plano(f.texto)));
    if (f.orden === 'importe') lista.sort((a, b) => (b.importe || 0) - (a.importe || 0));
    const usados = (k) => [...new Set(todos.map((c) => c[k]).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'es'));
    const suma = lista.reduce((s, c) => s + (c.importe || 0), 0), sin = lista.filter((c) => !c.importe).length;
    return H`<h1>Concursos abiertos</h1><p class="ent">Transporte de viajeros por carretera en toda España, con el enlace al expediente oficial. Antes de presentarte, comprueba siempre el plazo en el pliego.</p>
      <div class="filtros"><label>Tipo<select data-f="segmento">${opciones([['', 'Todos'], ...usados('segmento').map((s) => [s, TIPO_CONCURSO[s] || s])], f.segmento)}</select></label>
        <label>Dónde<select data-f="comunidad">${opciones([['', 'Toda España'], ...usados('comunidad').map((c) => [c, c])], f.comunidad)}</select></label>
        <label>Ordenar por<select data-f="orden">${opciones([['cierre', 'Los que cierran antes'], ['importe', 'Los de más importe']], f.orden)}</select></label>
        <label>Buscar<input type="search" data-f="texto" value="${f.texto}"></label></div>
      <p><b>${lista.length === 1 ? '1 concurso' : `${lista.length} concursos`}</b>${suma > 0 && ` · ${eur(suma)} en total`}${sin > 0 && suma > 0 && ` (${sin} sin importe publicado)`}</p>
      ${lista.length ? H`<ul class="filas">${lista.slice(0, f.ver).map(filaConcurso)}</ul>${lista.length > f.ver && H`<p><button type="button" data-hace="mas">Ver ${Math.min(20, lista.length - f.ver)} más</button></p>`}` : H`<p>No hay ninguno con esos filtros. Quita alguno para ver más.</p>`}`;
  };

  // Solo llega con `adjudicaciones.activa` encendido; la valoración, además, con `adjudicaciones.valoracion`. Sin nombres de empresas: lo comprueba el servidor.
  const TIPO_ERROR = { formal: 'De forma', funcional: 'De planteamiento', tecnico: 'Técnico' };
  const USO = { recomendar: 'Antes de decidir si te presentas', valorar: 'Al valorar tus opciones', preparar: 'Al preparar la oferta', impugnar: 'Si te planteas recurrir' };
  const valoracion = (k, a) => k.valoracion && H`<details class="ensena" data-ev="valoracion:${k.id}"><summary>Qué enseña este concurso <span class="pago">${a.aviso_pago}</span></summary>
      <ul>${k.valoracion.ensena.map((f) => H`<li>${f}</li>`)}</ul>
      ${k.valoracion.errores?.length > 0 && H`<h4>Errores que se vieron</h4><ul>${k.valoracion.errores.map((e) => H`<li><b>${TIPO_ERROR[e.tipo] || e.tipo}.</b> ${e.que}</li>`)}</ul>`}
      ${k.valoracion.mejor?.length > 0 && H`<h4>Qué habría sido mejor hacer</h4><ul>${k.valoracion.mejor.map((f) => H`<li>${f}</li>`)}</ul>`}
      <h4>Para tu próxima oferta</h4><ul>${Object.keys(USO).filter((u) => k.valoracion.lecciones?.[u]).map((u) => H`<li><b>${USO[u]}.</b> ${k.valoracion.lecciones[u]}</li>`)}</ul>
      <p class="peq">${a.aviso_legal}</p></details>`;
  const filaAdjudicacion = (a) => (k) => H`<li class="apila"><div><p class="peq">${[k.clase_nombre, dia(k.fecha), k.territorio].join(' · ')}</p><h3>${fuera(k.fuente.url, k.titulo, `adjudicacion:${k.id}`)}</h3>
      <p><b>${k.resultado}</b></p><p class="peq">${[k.organo, k.adjudicatario && `Adjudicatario: ${k.adjudicatario}`, k.importe && eur(k.importe, Number.isInteger(k.importe) ? 0 : 2), k.ofertas != null && (k.ofertas === 1 ? 'Una sola oferta' : `${k.ofertas} ofertas`)].filter(Boolean).join(' · ')}</p>
      ${k.resumen.map((t) => H`<p>${t}</p>`)}${valoracion(k, a)}</div></li>`;
  P.adjudicaciones = () => {
    const a = E.datos.adjudicaciones;
    if (!a) return H`<h1>Adjudicaciones</h1><p>Esta sección todavía no está abierta.</p>`;
    const f = E.f.adjudicaciones ||= { clase: '', texto: '' };
    const lista = a.casos.filter((k) => (!f.clase || k.clase === f.clase) && plano(k.titulo + k.organo + k.territorio).includes(plano(f.texto)));
    const clases = [...new Map(a.casos.map((k) => [k.clase, k.clase_nombre]))];
    return H`<h1>Adjudicaciones</h1><p class="ent">Concursos de transporte ya resueltos, con el enlace a su documento oficial${a.valoracion && ' y, en cada uno, qué enseña: qué funcionó, qué errores hubo y qué habría sido mejor hacer, sin señalar a ninguna empresa'}.</p>
      <div class="filtros"><label>Qué<select data-f="clase">${opciones([['', 'Todo'], ...clases], f.clase)}</select></label><label>Buscar<input type="search" data-f="texto" value="${f.texto}"></label></div>
      <p><b>${lista.length === 1 ? '1 caso' : `${lista.length} casos`}</b></p>
      ${lista.length ? H`<ul class="filas">${lista.map(filaAdjudicacion(a))}</ul>` : H`<p>No hay ninguno con esos filtros. Quita alguno para ver más.</p>`}`;
  };

  // Solo llega con `transport_iq.para_ti` encendido y a quien puede presentarse. El encaje lo calcula el servidor (src/perfilador.py), sin IA.
  const CLASE = { para_ti: ['Para ti', 'Trabajas en eso, por la zona y con vehículos suficientes.'], ute: ['Con otra empresa', 'Solo no llegas: hace falta ir con otra empresa.'], lejos: ['Lejos, pero podría compensar', 'Suele presentarse una sola empresa y el lote es grande.'] };
  P.parati = () => {
    const l = E.datos.para_ti, y = E.yo || E.ejemplo, f = E.formulario;
    const tres = (n, t) => H`<label>${t}<select name="${n}">${opciones([['', 'No lo he dicho'], ['si', 'Sí'], ['no', 'No']], y[n] == null ? '' : y[n] ? 'si' : 'no')}</select></label>`;
    const marca = (n, lista, van) => H`<div class="fichas">${lista.map((x) => H`<label><input type="checkbox" name="${n}" value="${x.id ?? x}" ${van.includes(x.id ?? x) && crudo('checked')}><span>${x.nombre ?? x}</span></label>`)}</div>`;
    const op = y.tipo_empresa === 'operador';
    return H`<h1>Para tu empresa</h1><p class="ent">Los concursos y las ayudas abiertos que encajan con lo que haces, dónde trabajas y los vehículos que tienes.</p>
      ${op && H`<details class="mas" ${!y.trabaja_en?.length && y.ute == null && crudo('open')}><summary>Tu empresa: ${[f.flota.find((x) => x.id === y.flota)?.nombre.toLowerCase(), [y.provincia, ...(y.trabaja_en || [])].join(', ')].filter(Boolean).join(' · ')}</summary>
        <form data-form="perfil"><div class="campos">${H`<label>Cuántos vehículos tenéis<select name="flota">${opciones(f.flota.map((x) => [x.id, x.nombre]), y.flota)}</select></label>`}${tres('adaptados', '¿Tenéis vehículos adaptados?')}${tres('ute', '¿Vais con otras empresas, en UTE?')}
          <fieldset class="ancho"><legend>Qué hacéis</legend>${marca('segmentos', f.segmentos, y.segmentos)}</fieldset>
          <details class="ancho"><summary>Otras provincias donde trabajáis</summary>${marca('trabaja_en', f.provincias.filter((x) => x !== y.provincia && x !== 'Fuera de España'), y.trabaja_en || [])}</details>
          <label class="casilla ancho"><input type="checkbox" name="novedades" ${y.novedades && crudo('checked')}><span>${f.permisos.novedades}</span></label></div>
          <div class="pasa"><button class="si">Guardar</button></div>${dice}</form></details>`}
      ${l.length === 0 && H`<p>Hoy no hay nada abierto que encaje. Lo miramos cada mañana. Mientras, tienes <a href="#concursos">todos los concursos</a>.</p>`}
      ${Object.entries(CLASE).map(([v, [t, q]]) => { const van = l.filter((o) => o.encaje.veredicto === v); return van.length > 0 && H`<h2>${t} (${van.length})</h2>${(op || v !== 'para_ti') && H`<p class="peq">${q}</p>`}<ul class="filas">${van.map((o) => H`<li><div><h3>${fuera(o.url, o.titulo, `concurso:${o.cierre || 'ayuda'}`)}</h3><p class="peq">${o.organo}</p>
        <ul class="peq">${o.encaje.motivos.map((m) => H`<li>${m}</li>`)}${o.encaje.dudas.map((m) => H`<li><b>Míralo:</b> ${m[0].toLowerCase()}${m.slice(1)}</li>`)}</ul>
        ${o.propuesta && H`<details><summary>Nuestra propuesta</summary>${o.propuesta.map((x) => H`<p class="peq"><b>${x.t}.</b> ${x.l.join(' ')}</p>`)}${o.borrador && H`<p class="peq"><a href="${o.borrador}" target="_blank" rel="noopener">Pedir el borrador de la oferta en MOVO</a></p>`}</details>`}</div>
        <p class="dato">${o.importe ? eur(o.importe) : 'Sin importe'}${o.cierre ? H`<small class="${faltan(o.cierre) <= 7 ? 'urge' : ''}">${plazo(o)}, ${dia(o.cierre)}</small>` : H`<small>${o.plazo || 'plazo en el anuncio'}</small>`}</p></li>`)}</ul>`; })}
      <p class="peq">Lo decide una regla fija con lo que dice el anuncio y lo que nos cuentas; ninguna inteligencia artificial. Los vehículos calculados por el importe son una estimación nuestra. Comprueba siempre el pliego.</p>`;
  };

  /* El boletín: solo lo nuevo. Primero lo suyo, con la primera valoración que escribe el servidor (src/boletin.py), y debajo todo.
     El orden llega hecho: sector, clase, comunidad, provincia y de quien más manda a quien menos. Aquí solo se ponen los títulos cuando cambian. */
  const NIVEL = { europeo: 'Unión Europea', estatal: 'Estado', autonomico: 'Comunidad autónoma', provincial: 'Provincia o isla', comarcal: 'Comarca o área metropolitana', municipal: 'Municipio', otro: 'Otros organismos' };
  const nuevo = (o) => faltan(o.visto) >= -1;
  const precio = (o) => H`<p class="dato">${o.importe ? eur(o.importe) : 'Sin importe'}<small class="${faltan(o.cierre) <= 7 ? 'urge' : ''}">${plazo(o)}, ${dia(o.cierre)}</small></p>`;
  const filaNueva = (o) => H`<li><div><h3>${fuera(o.url, o.titulo, `boletin:${o.grupo}`)}</h3><p class="peq">${nuevo(o) && H`<b class="nuevo">Nueva</b> `}${o.organo} · ${NIVEL[o.nivel]}</p></div>${precio(o)}</li>`;
  const filaValorada = (o, pie) => H`<li class="valorada"><div><h3>${fuera(o.url, o.titulo, `boletin-suya:${o.grupo}`)}</h3>${o.valoracion.map((x) => H`<p class="peq"><b>${x.t}.</b> ${x.l.join(' ')}</p>`)}${pie}</div>${precio(o)}</li>`;
  P.boletin = () => {
    const b = E.datos.boletin, f = E.f.boletin ||= { sector: '', comunidad: '', nivel: '', texto: '', como: '0' };
    const como = b.como?.[+f.como], suyas = como ? como.suyas : b.suyas, orden = [...new Set(b.concursos.map((o) => o.sector))];
    const lista = b.concursos.filter((o) => (!f.sector || o.sector === f.sector) && (!f.comunidad || o.comunidad === f.comunidad) && (!f.nivel || o.nivel === f.nivel) && plano(o.titulo + o.organo + o.provincia).includes(plano(f.texto)));
    const comunidades = [...new Set(b.concursos.map((o) => o.comunidad).filter(Boolean))].sort((x, y) => x.localeCompare(y, 'es'));
    const borrador = (o) => o.borrador ? H`<p class="peq"><a href="${o.borrador}" target="_blank" rel="noopener">Pedir el borrador de la oferta, hecho para tu empresa</a></p>` : '';
    const primeras = (l, pinta) => H`<ul class="filas">${l.slice(0, 5).map(pinta)}</ul>${l.length > 5 && H`<details class="mas"><summary>Ver ${l.length - 5} más</summary><ul class="filas">${l.slice(5).map(pinta)}</ul></details>`}`;
    return H`<h1>Boletín de licitaciones</h1><p class="ent">Solo lo nuevo: ${b.concursos.length === 1 ? '1 licitación' : `${b.concursos.length} licitaciones`} de movilidad, transporte y logística de las dos últimas semanas, todavía en plazo. De la Unión Europea, el Estado, las comunidades, las provincias y los municipios.</p>
      ${b.casa && H`<section class="panel casa"><h2>Para nosotros (${b.casa.length})</h2><p class="peq">Solo lo ves tú. Cada una se valora, y se prepara su borrador, en MOVO licitaciones.</p>${b.casa.length ? primeras(b.casa, (o) => filaValorada(o, H`<p class="peq"><a href="${o.ficha}" target="_blank" rel="noopener">Valorarla y ver el borrador en MOVO</a></p>`)) : H`<p>Esta vez no hay ninguna.</p>`}</section>`}
      ${b.como && H`<div class="filtros"><label>Ver el boletín como<select data-f="como">${opciones(b.como.map((x, k) => [String(k), x.nombre]), f.como)}</select></label></div>`}
      ${suyas && H`<h2>Para tu empresa (${suyas.length})</h2><p class="peq">Las que podrían interesarte y que, por lo que nos has contado, puedes afrontar. Es una primera valoración con reglas fijas, sin inteligencia artificial.</p>
        ${suyas.length ? primeras(suyas, (o) => filaValorada(o, borrador(o))) : H`<p>Esta vez no hay ninguna que encaje con tu empresa. Abajo las tienes todas.</p>`}`}
      <h2>Todas las novedades</h2>
      <div class="filtros"><label>Sector<select data-f="sector">${opciones([['', 'Todos'], ...orden.map((x) => [x, b.sectores[x]])], f.sector)}</select></label>
        <label>Dónde<select data-f="comunidad">${opciones([['', 'Todo'], ...comunidades.map((c) => [c, c])], f.comunidad)}</select></label>
        <label>Quién licita<select data-f="nivel">${opciones([['', 'Todos'], ...b.niveles.filter((n) => b.concursos.some((o) => o.nivel === n)).map((n) => [n, NIVEL[n]])], f.nivel)}</select></label>
        <label>Buscar<input type="search" data-f="texto" value="${f.texto}"></label></div>
      ${lista.length === 0 && H`<p>No hay ninguna con esos filtros. Quita alguno para ver más.</p>`}
      ${orden.map((x) => { const l = lista.filter((o) => o.sector === x); return l.length > 0 && H`<section class="sector"><h2>${b.sectores[x]} <small>${l.length}</small></h2>
        ${[...new Set(l.map((o) => o.grupo))].map((g) => { const de = l.filter((o) => o.grupo === g); return H`<h3 class="clase">${b.grupos[g]}</h3>
          ${[...new Set(de.map((o) => o.comunidad))].map((c) => { const aqui = de.filter((o) => o.comunidad === c); return [...new Set(aqui.map((o) => o.provincia))].map((v) => H`<p class="lugar">${[c || 'Lugar sin precisar', v !== c && v].filter(Boolean).join(' · ')}</p><ul class="filas">${aqui.filter((o) => o.provincia === v).map(filaNueva)}</ul>`); })}`; })}</section>`; })}
      <p class="peq">Fuentes: Diario Oficial de la Unión Europea y Plataforma de Contratación del Sector Público, con las plataformas autonómicas que vuelcan en ella. Comprueba siempre el plazo y las condiciones en el pliego. Es información, no asesoría legal ni fiscal.</p>`;
  };

  P.normas = () => {
    const f = E.f.normas ||= { texto: '' }, busca = (n) => plano(n.titulo + (n.rango || '')).includes(plano(f.texto));
    const orden = ['critica', 'alta', 'media', 'baja'], nombre = { critica: 'Las que mandan', alta: 'Las que conviene tener a mano' };
    const niveles = [...new Set(E.datos.normas.map((n) => n.relevancia))].sort((a, b) => orden.indexOf(a) - orden.indexOf(b));
    const boe = E.datos.boe.filter(busca);
    return H`<h1>Normas del transporte de viajeros</h1><p class="ent">Lo que ha salido estos días en el BOE y la norma que ya está en vigor, con su texto oficial.</p>
      <div class="filtros"><label>Buscar<input type="search" data-f="texto" value="${f.texto}"></label></div>
      ${boe.length > 0 && H`<h2>Últimas semanas en el BOE</h2><ul class="filas">${boe.map(filaBoe)}</ul>`}
      ${niveles.map((r) => { const l = E.datos.normas.filter((n) => n.relevancia === r && busca(n)); return l.length > 0 && H`<h2>${nombre[r] || 'Otras normas'}</h2><ul class="filas">${l.map((n) => H`<li><div><h3>${fuera(n.url, n.titulo, `norma:${n.id}`)}</h3></div><p class="peq">${dia(n.fecha)}</p></li>`)}</ul>`; })}
      <p class="peq">Es información, no asesoría legal ni fiscal. Antes de decidir, consulta con tu profesional.</p>`;
  };

  // El coste, con el desglose oficial del Observatorio y la fórmula de su partida de combustible
  const POR_KM = ['Combustible', 'Urea', 'Neumáticos', 'Reparaciones y conservación'];
  function cuenta(v) {
    const c = E.datos.coste_autocar, g = c.gasoleo, partes = {};
    for (const [k, x] of Object.entries(c.partidas)) partes[k] = POR_KM.includes(k) ? x / c.km * v.km : x;
    partes['Combustible'] = ((v.precio - g.descuento) / (1 + g.iva) - g.devolucion_profesional) * v.km * v.consumo / 100;
    partes['Personal de conducción'] = v.personal;
    const mas = 1 + v.indirectos / 100, suma = (f) => Object.entries(partes).filter(([k]) => POR_KM.includes(k) === f).reduce((s, [, x]) => s + x, 0) * mas;
    const km = suma(true), tiempo = suma(false);
    partes['Costes indirectos'] = (km + tiempo) * (1 - 1 / mas);
    return { partes, total: km + tiempo, km: km / v.km, hora: tiempo / v.horas, diez: 0.1 / (1 + g.iva) * v.km * v.consumo / 100 * mas };
  }
  const partida = () => { const c = E.datos.coste_autocar; return { precio: ind('gasoleo').valor, km: c.km, horas: c.horas, consumo: c.consumo_l_100km, personal: Math.round(c.partidas['Personal de conducción']), indirectos: c.indirectos_pct, skm: 240, shoras: 10 }; };
  const resultado = (v) => {
    const r = cuenta(v), base = E.datos.coste_autocar.total;
    return H`<div class="cifras tres-lineas"><div><strong>${eur(r.total)}</strong><span>al año por vehículo</span></div><div><strong>${N(r.km * v.skm + r.hora * v.shoras, 0)} €</strong><span>cuesta un servicio de ${N(v.skm)} km y ${N(v.shoras, v.shoras % 1 ? 1 : 0)} horas</span></div>
      <div><strong>${eur(r.diez)}</strong><span>al año por cada 10 céntimos de gasóleo</span></div></div>
      <p>Cada kilómetro cuesta ${eur(r.km, 2)} y cada hora, ${eur(r.hora, 2)}. El último cálculo oficial, del ${dia(E.datos.coste_autocar.fecha)}, daba ${eur(base)} al año.</p>
      ${barras(Object.entries(r.partes).sort((a, b) => b[1] - a[1]).map(([nombre, x]) => ({ nombre, v: x, texto: eur(x) })))}`;
  };
  P.costes = () => {
    const c = E.datos.coste_autocar, v = E.f.costes ||= partida(), cts = Math.round(c.gasoleo.devolucion_profesional * 1000) / 10;
    const campo = (k, t, paso, nota) => H`<label>${t}<input type="number" inputmode="decimal" min="0" step="${paso}" data-coste="${k}" value="${v[k]}">${nota && H`<small>${nota}</small>`}</label>`;
    return H`<h1>Cuánto cuesta mover un autocar</h1><p class="ent">Parte del desglose oficial de un autocar de más de 55 plazas y del gasóleo de esta semana. Cambia los datos por los tuyos: no se guardan ni salen de tu aparato.</p>
      <div class="dos"><section aria-live="polite" id="cuenta">${resultado(v)}</section>
      <section class="panel"><h3>Tus datos</h3><div class="campos">${[campo('precio', 'Gasóleo en surtidor, €/litro', '0.001', 'Con IVA'), campo('consumo', 'Consumo, litros a los 100 km', '0.1'), campo('km', 'Kilómetros al año', '1'), campo('horas', 'Horas de servicio al año', '1'), campo('personal', 'Conductor, € al año', '1', 'Salario y seguridad social'), campo('indirectos', 'Costes indirectos, %', '0.1')]}</div>
        <h3 style="margin-top:22px">El servicio</h3><div class="campos">${[campo('skm', 'Kilómetros, con los vacíos', '1'), campo('shoras', 'Horas, con las esperas', '0.5')]}</div>
        <p class="pasa"><button type="button" data-hace="costes-inicio">Volver a los datos oficiales</button></p></section></div>
      <h2>Cómo se calcula</h2><p>Lo que depende de los kilómetros (combustible, urea, neumáticos y taller) se reparte por kilómetro; lo demás, por hora. El gasóleo se calcula sin IVA, con el descuento medio que usa el ${fuera(c.url, c.fuente)}. Además restamos los ${N(cts, cts % 1 ? 1 : 0)} céntimos por litro que hoy recupera el transporte profesional, que esa cuenta no descuenta.</p>
      <p>Es un coste, no un precio: no lleva beneficio ni impuestos, y no decimos a nadie cuánto cobrar.</p>`;
  };

  const dibujoModelo = (m) => {
    const d = m.datos;
    if (m.id === 'termometro') return H`<p class="leyenda">Coste anual de un autocar de más de 55 plazas</p>${barras([{ nombre: 'Último cálculo oficial', v: d.base, texto: eur(d.base) }, { nombre: 'Con el gasóleo de hoy', v: d.total, texto: eur(d.total) }])}`;
    if (m.id === 'presion') return H`<p class="leyenda">Cuánto se aparta cada uno de su normalidad (se activa al llegar a 1,5)</p>${barras(d.map((x) => ({ nombre: x.nombre, v: x.z, texto: signo(x.z, 2) })))}`;
    if (m.id === 'pulso') return H`<p class="leyenda">Cambio frente a hace un año</p>${barras(d.map((x) => ({ nombre: x.nombre, v: x.variacion, texto: `${signo(x.variacion)} %` })))}`;
    if (m.id === 'mercado') return H`<p class="leyenda">Últimos doce meses. La raya marca la media desde 2024</p>${barras([{ nombre: 'Lotes con una sola oferta', v: d.una_oferta, marca: d.media_una, texto: `${N(d.una_oferta, 1)} %` }, { nombre: 'Lotes desiertos', v: d.sin_adjudicatario, marca: d.media_sin, texto: `${N(d.sin_adjudicatario, 1)} %` }])}`;
    if (m.id === 'dependencia') return H`<p class="leyenda">Parte del valor importado, por país. La raya marca el año anterior</p>${barras(d.map((x) => ({ nombre: x.pais, v: x.cuota, marca: x.anterior, texto: `${N(x.cuota, 1)} %` })))}`;
    return H`<p class="leyenda">Fuerza de la relación según los meses de retraso (1 es el máximo)</p>${barras(d.map((x) => ({ nombre: x.retraso === 0 ? 'El mismo mes' : x.retraso === 1 ? '1 mes después' : `${x.retraso} meses después`, v: x.r, texto: N(x.r, 2) })), 1)}`;
  };
  P.modelos = () => {
    const uno = (m) => H`<article class="modelo"><div><h2>${m.nombre}</h2><p class="resultado">${m.resultado}</p><p>${m.frase}</p><p class="peq">Confianza: ${{ alto: 'alta', medio: 'media', bajo: 'baja' }[m.nivel]}</p></div>
      <div>${dibujoModelo(m)}<dl><dt>La regla</dt><dd>${m.regla}</dd><dt>De quién es el método</dt><dd>${m.metodo}</dd><dt>Hasta dónde llega</dt><dd>${m.limite}</dd></dl></div></article>`;
    const lab = E.datos.modelos.filter((m) => m.fase === 'laboratorio');
    return H`<h1>Modelos para interpretar</h1><p class="ent">Cada modelo es una regla fija que se puede comprobar. No opina y no predice: ordena datos públicos y dice qué confianza merece.</p>
      ${E.datos.modelos.filter((m) => m.fase === 'suscriptor').map(uno)}
      ${lab.length > 0 && H`<h1>En el laboratorio</h1><p class="ent">Todavía no los ven los suscriptores. Pasarán cuando demuestren que sirven; si una relación sale floja, se dice.</p>${lab.map(uno)}`}`;
  };

  P.informes = () => {
    const f = E.f.informes ||= { segmentos: [...E.segmentos], comunidad: '', hecho: false };
    const comunidades = [...new Set(abiertos().map((c) => c.comunidad).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'es'));
    return H`<div class="noimprime"><h1>Tu informe del sector</h1><p class="ent">Elige qué te interesa y lo compone al momento con la lectura de hoy. Puedes imprimirlo o guardarlo en PDF.</p>
      <form data-form="informe"><div class="campos"><fieldset class="ancho"><legend>Qué transporte</legend><div class="fichas">${SEGMENTOS.map(([v, t]) => H`<label><input type="checkbox" name="segmentos" value="${v}" ${f.segmentos.includes(v) && crudo('checked')}><span>${t}</span></label>`)}</div></fieldset>
      <label>Concursos de<select name="comunidad">${opciones([['', 'Toda España'], ...comunidades.map((c) => [c, c])], f.comunidad)}</select></label>
      <label>Para<select name="rol">${opciones(ROLES, E.rol)}</select></label></div><p class="pasa"><button class="si">Componer informe</button></p><p class="dice" role="status" hidden></p></form></div>
      ${f.hecho && informe(f)}`;
  };
  function informe(f) {
    const de = (g) => E.datos.indicadores.filter((i) => i.grupo === g && i.segmentos.some((s) => f.segmentos.includes(s)));
    const antes = E.segmentos; E.segmentos = f.segmentos;
    const conc = abiertos().filter((c) => mioConcurso(c) && (!f.comunidad || c.comunidad === f.comunidad)), raros = destacados(); E.segmentos = antes;
    const suma = conc.reduce((s, c) => s + (c.importe || 0), 0), mod = (id) => E.datos.modelos.find((m) => m.id === id);
    const tabla = (l) => H`<div class="rueda" style="max-height:none"><table><thead><tr><th>Indicador</th><th class="n">Último dato</th><th class="n">En un año</th></tr></thead><tbody>${l.map((i) => H`<tr><td>${i.nombre}<br>${estado(i)}</td><td class="n">${conUnidad(i)}<small>${periodo(i.fecha, i.frecuencia)}</small></td><td class="n">${cambio(i)}</td></tr>`)}</tbody></table></div>`;
    const nombres = SEGMENTOS.filter((s) => f.segmentos.includes(s[0])).map((s) => s[1].toLowerCase());
    const seccion = (t, g, m) => { const l = de(g); return l.length > 0 && H`<h2>${t}</h2>${m && mod(m) && H`<p>${mod(m).frase}</p>`}${tabla(l)}`; };
    return H`<article class="informe"><p class="peq">Transport IQ by movo · ${diaLargo(E.datos.dia)}</p><h1>El transporte ${nombres.length === SEGMENTOS.length ? 'de viajeros en autobús' : new Intl.ListFormat('es').format(nombres)}${f.comunidad && `, en ${f.comunidad}`}</h1>
      <p class="noimprime"><button type="button" class="si" data-hace="imprimir">Imprimir o guardar en PDF</button></p>
      <h2>Lo esencial</h2><ul>${[mod('termometro')?.frase, `Hay ${conc.length} concursos abiertos${f.comunidad ? ` en ${f.comunidad}` : ''}${suma ? `, por ${eur(suma)} de importe publicado` : ''}; ${conc.filter((c) => faltan(c.cierre) <= 7).length} cierran en una semana o menos.`,
        ...raros.slice(0, 3).map((i) => `${i.nombre}: ${conUnidad(i)}, ${cambio(i)} en un año.`)].filter(Boolean).map((t) => H`<li>${t}</li>`)}</ul>
      ${seccion('Costes', 'costes')}${seccion('Viajeros', 'viajeros', 'pulso')}${seccion('Mercado', 'mercado', 'mercado')}
      ${conc.length > 0 && H`<h2>Concursos abiertos</h2><ul class="filas">${conc.slice(0, 15).map(filaConcurso)}</ul>${conc.length > 15 && H`<p class="peq">Se enseñan los 15 que cierran antes, de ${conc.length}.</p>`}`}
      ${seccion('Vehículos y aduanas', 'aduanas')}${seccion('Lo que pasa fuera', 'mundo', 'presion')}
      <h2>Qué mirar en tu caso</h2><ul class="filas">${raros.slice(0, 5).map((i) => H`<li class="apila"><div><h3>${i.nombre}</h3><p>${i.lecturas[E.rol]}</p></div></li>`)}</ul>
      <h2>En el BOE</h2><ul class="filas">${E.datos.boe.slice(0, 6).map(filaBoe)}</ul>
      <h2>Cómo está hecho</h2><p>Con reglas fijas, sin inteligencia artificial, sobre datos públicos de ${new Intl.ListFormat('es').format([...new Set(['costes', 'viajeros', 'mercado', 'aduanas', 'mundo'].flatMap(de).map((i) => i.fuente))])}, y los concursos y normas de sus portales oficiales. «Lo normal» es la historia de cada dato.</p>
      <p class="peq">Es información, no asesoría legal ni fiscal. Antes de decidir, consulta con tu profesional.</p></article>`;
  }

  P.metodo = () => H`<h1>De dónde sale y cómo se lee</h1><p class="ent">${E.datos.centros.como}</p>
    <h2>A quién hemos estudiado</h2><ul class="filas">${E.datos.centros.centros.map((c) => H`<li class="apila"><div><h3>${fuera(c.url, c.nombre)}</h3><p class="peq">${c.tipo} · ${c.que}</p><p>${c.metodo}</p>
      <dl><dt>Qué tomamos</dt><dd>${c.tomamos}</dd><dt>Con qué cuidado</dt><dd>${c.cuidado}</dd></dl></div></li>`)}</ul>
    <h2>Las fuentes de los datos</h2><ul>${[...new Map(E.datos.indicadores.map((i) => [i.fuente, i.url]))].map(([t, u]) => H`<li>${fuera(u, t)}</li>`)}</ul>`;

  P.cuenta = () => {
    const y = E.yo, f = [['Nombre', y.nombre], ['Correo', y.correo], ['Teléfono', y.telefono], ['Cargo', y.cargo], ['Empresa', y.empresa], ['NIF', y.nif], ['Provincia', y.provincia]];
    return H`<h1>Tus datos</h1><table><tbody>${f.filter((x) => x[1]).map(([k, v]) => H`<tr><th>${k}</th><td>${v}</td></tr>`)}</tbody></table>
      <p style="margin-top:16px">Si algo ha cambiado, escríbenos a <a href="mailto:redaccion@moticias.com">redaccion@moticias.com</a>.</p>
      <h2>Darme de baja</h2><p>Dejas de tener acceso en el momento y tus datos se borran en 30 días como mucho.</p>
      <p><button type="button" data-hace="baja">Darme de baja</button></p><p class="dice" role="status" hidden></p>`;
  };

  // ---------------------------------------------------------------- la puerta
  const clave = (nombre, etiqueta, nueva) => H`<label>${etiqueta}<span class="clave"><input type="password" name="${nombre}" required ${nueva && crudo('minlength="10"')} autocomplete="${nueva ? 'new-password' : 'current-password'}"><button type="button" data-hace="ojo" aria-pressed="false">Mostrar</button></span>${nueva && H`<small>10 caracteres como mínimo. Una frase corta es más fácil de recordar.</small>`}</label>`;
  const dice = crudo('<p class="dice" role="status" hidden></p>');
  const elige = (nombre, etiqueta, lista, extra = '') => H`<label ${extra}>${etiqueta}<select name="${nombre}" required><option value="">Elige…</option>${lista.map((x) => H`<option value="${x.id ?? x}">${x.nombre ?? x}</option>`)}</select></label>`;
  const fichas = (nombre, titulo, lista) => H`<fieldset class="ancho" data-grupo="${nombre}"><legend>${titulo}</legend><div class="fichas">${lista.map((x) => H`<label><input type="checkbox" name="${nombre}" value="${x.id}"><span>${x.nombre}</span></label>`)}</div></fieldset>`;
  function altaForm() {
    const f = E.formulario, c = (n, t, tipo, auto, extra) => H`<label>${t}<input name="${n}" type="${tipo}" autocomplete="${auto}" ${extra ? crudo(extra) : crudo('required')}></label>`;
    return H`<form data-form="alta" novalidate><ol class="pasos"><li aria-current="step">1. Tú</li><li>2. Empresa</li><li>3. Intereses</li></ol>
      <fieldset data-paso="0"><div class="campos">${c('nombre', 'Nombre y apellidos', 'text', 'name')}${c('correo', 'Correo del trabajo', 'email', 'email')}${c('telefono', 'Teléfono', 'tel', 'tel')}${c('cargo', 'Cargo', 'text', 'organization-title')}${elige('funcion', 'A qué te dedicas', f.funciones)}</div></fieldset>
      <fieldset data-paso="1" hidden><div class="campos">${c('empresa', 'Empresa u organismo', 'text', 'organization')}${c('nif', 'NIF de la empresa', 'text', 'off')}${elige('tipo_empresa', 'Qué es', f.tipos_empresa)}${elige('plantilla', 'Cuántas personas sois', f.plantilla)}
        ${elige('flota', 'Cuántos vehículos tenéis', f.flota, crudo('data-flota hidden'))}${elige('provincia', 'Provincia', f.provincias)}${c('web', 'Página web, si tenéis', 'text', 'url', 'inputmode="url"')}</div></fieldset>
      <fieldset data-paso="2" hidden><div class="campos">${fichas('segmentos', 'Qué transporte os interesa', f.segmentos)}${fichas('intereses', 'Qué quieres encontrar', f.intereses)}
        <label class="ancho">Me gustaría encontrar aquí…<textarea name="deseo" maxlength="1000"></textarea><small>Si quieres. Nos ayuda a decidir qué construimos después.</small></label>
        <label class="casilla ancho"><input type="checkbox" name="condiciones" required><span>${f.permisos.condiciones} <a href="${LEGAL}" target="_blank" rel="noopener">Leer la información de privacidad</a></span></label>
        <label class="casilla ancho"><input type="checkbox" name="novedades"><span>${f.permisos.novedades}</span></label></div></fieldset>
      <label hidden>No rellenes esto<input name="web2" tabindex="-1" autocomplete="off"></label>
      <div class="pasa"><button type="button" data-hace="atras" hidden>Atrás</button><button class="si">Seguir</button></div>${dice}</form>`;
  }
  const entraForm = () => H`<form data-form="entrar"><div class="campos"><label class="ancho">Correo<input name="correo" type="email" autocomplete="username" required></label><div class="ancho">${clave('clave', 'Contraseña')}</div></div>
    <div class="pasa"><button class="si">Entrar</button></div><p style="margin-top:16px"><button type="button" class="enlace" data-hace="enlace-entrar">Entrar con un enlace por correo</button></p><p><button type="button" class="enlace" data-hace="enlace-clave">¿Has olvidado tu contraseña?</button></p>${dice}</form>`;
  P.puerta = (sub) => {
    const m = E.muestra, entrar = sub === 'entrar';
    return H`<div class="puerta"><section><h1>El transporte de viajeros, leído cada mañana</h1>
      <p class="ent">Licitaciones, nuevas regulaciones, costes, demanda e informes del autobús discrecional, el especial y el público. Para decidir con datos, no con titulares.</p>
      ${m && H`<div class="cifras">${[[m.concursos, 'concursos abiertos'], [m.normas, 'normas en vigor a mano'], [m.indicadores, 'indicadores al día']].map(([n, t]) => H`<div><strong>${n}</strong><span>${t}</span></div>`)}</div><p class="peq">Lectura del ${diaLargo(m.dia)}.</p>`}</section>
      <section class="dentro"><h2>Qué encuentras dentro</h2><ul><li>Lo que se sale de lo normal hoy y qué quiere decir para un operador, una administración o un proveedor.</li><li>Cuánto cuesta un autocar con el gasóleo de esta semana, con una calculadora para tus propios datos.</li><li>Lo que pasa fuera y acaba llegando: energía, cadenas de suministro, aduanas y riesgo geopolítico.</li><li>Un informe del sector a tu medida, para imprimir.</li></ul>
      <p class="peq">Lo hace MOVO y se entra desde MOTICIAS. Cada dato lleva su fuente oficial.</p></section>
      <section class="panel"><div class="modos"><button type="button" data-ir="puerta" aria-pressed="${String(!entrar)}">Suscribirme gratis</button><button type="button" data-ir="puerta/entrar" aria-pressed="${String(entrar)}">Ya tengo cuenta</button></div>${entrar ? entraForm() : altaForm()}</section></div>`;
  };
  const conEnlace = (r) => H`<div class="puerta"><section><h1>${r?.pide_clave ? (r.nueva ? 'Elige tu contraseña' : 'Pon una contraseña nueva') : 'Tu enlace está listo'}</h1><p class="ent">${r?.pide_clave ? 'Es lo último. Después entras directamente.' : 'Pulsa el botón para entrar en Transport IQ.'}</p></section>
    <section class="panel"><form data-form="usar">${r?.pide_clave && clave('clave', 'Contraseña', true)}<div class="pasa"><button class="si">${r?.pide_clave ? 'Guardar y entrar' : 'Entrar'}</button></div>${dice}</form></section></div>`;

  // ---------------------------------------------------------------- pintar
  function cabecera(vista) {
    const dentro = E.datos && vista !== 'puerta', y = E.yo;
    $('#cabecera').innerHTML = pon(H`<div class="an cab"><a class="marca" href="#hoy"><img src="${window.IQ_LOGO || '/suscriptores/movo.png'}" alt=""><span><b>Transport IQ <i>by movo</i></b><small>${E.modo === 'laboratorio' ? 'Laboratorio' : 'Suscriptores de MOTICIAS'}</small></span></a>
      ${dentro && H`<button type="button" id="abremenu" aria-expanded="false" aria-controls="menu">Menú</button>`}
      ${dentro && y?.correo && H`<details class="cuenta"><summary aria-label="Tu cuenta"><i>${(y.nombre || '?')[0].toUpperCase()}</i><span>${y.nombre} · Suscriptor</span></summary><div><p>${y.nombre} · Suscriptor</p><a href="#cuenta">Tus datos</a><button type="button" data-hace="clave">Contraseña</button><button type="button" data-hace="salir">Salir</button></div></details>`}</div>
      ${dentro && H`<nav class="an" id="menu" aria-label="Secciones">${VISTAS.filter(([v]) => (v !== 'parati' || E.datos.para_ti) && (v !== 'boletin' || E.datos.boletin) && (v !== 'adjudicaciones' || E.datos.adjudicaciones)).map(([v, t]) => H`<a href="#${v}" ${v === vista && crudo('aria-current="page"')}>${t}</a>`)}</nav>`}
      ${E.aviso && H`<div class="aviso"><div class="an"><p>${E.modo === 'previa' && H`<b>Vista previa: solo la ves tú.</b> ${vista === 'puerta' ? H`<a href="#hoy">Ver el panel</a>` : H`<a href="#puerta">Ver la entrada</a>`} · `}${E.modo === 'laboratorio' && H`<b>Prototipo con datos reales del ${diaLargo(E.datos.dia)}.</b> `}${E.aviso}</p></div></div>`}`);
  }
  function pinta(foco = true) {
    const [vista, sub] = decodeURIComponent(location.hash.slice(1)).split('/');
    const v = E.modo === 'puerta' ? 'puerta' : P[vista] && (vista !== 'puerta' || E.modo === 'previa') && (vista !== 'cuenta' || E.yo?.correo) && (vista !== 'parati' || E.datos.para_ti) && (vista !== 'boletin' || E.datos.boletin) ? vista : 'hoy';
    cabecera(v);
    $('#contenido').innerHTML = pon(H`${P[v](v === 'puerta' && vista !== 'puerta' ? '' : sub)}${!['puerta', 'cuenta'].includes(v) && deseo()}`);
    $$('[data-graf]').forEach(dibuja);
    const nombre = VISTAS.find((x) => x[0] === v)?.[1];
    document.title = `${nombre ? `${nombre} · ` : ''}Transport IQ by movo`;
    apunta('vista', v);
    if (foco) { window.scrollTo(0, 0); $('#contenido').focus({ preventScroll: true }); }
  }
  /* Vuelve a pintar sin perder el cursor del filtro que se está usando. */
  function repinta(campo) {
    const pos = campo?.selectionStart, sel = campo && (campo.dataset.f ? `[data-f="${campo.dataset.f}"]` : '[data-rol]');
    pinta(false);
    const c = sel && $(sel);
    if (c) { c.focus({ preventScroll: true }); if (pos != null && c.type === 'search') c.setSelectionRange(pos, pos); }
  }
  function avisa(form, texto, mal) {
    const p = $('.dice', form) || $('.dice');
    p.textContent = texto; p.hidden = !texto; p.classList.toggle('mal', !!mal);
  }
  async function envia(form, hacer) {
    const b = $('button.si', form);
    if (b) b.disabled = true;
    avisa(form, '');
    try { await hacer(); } catch (e) { avisa(form, e.message, true); } finally { if (b) b.disabled = false; }
  }
  const sinAvisos = () => H`<div class="puerta"><section><h1>Dejar de recibir avisos</h1><p class="ent">No te mandaremos más correos con oportunidades ni novedades. Tu cuenta sigue igual.</p></section>
    <section class="panel"><form data-form="sinavisos"><div class="pasa"><button class="si">No quiero más avisos</button></div>${dice}</form></section></div>`;
  const enPrueba = () => { if (E.modo !== 'puerta' && E.modo !== 'dentro') throw new Error('Aquí no se envía nada: es una vista previa.'); };

  // ---------------------------------------------------------------- acciones
  const FORM = {
    deseo: async (f) => { enPrueba(); const r = await pide('deseo', { texto: f.texto.value }); f.reset(); avisa(f, r.mensaje); },
    informe: async (f) => {
      const s = new FormData(f), segmentos = s.getAll('segmentos');
      if (!segmentos.length) throw new Error('Elige al menos un tipo de transporte.');
      E.rol = s.get('rol'); E.f.informes = { segmentos, comunidad: s.get('comunidad'), hecho: true };
      apunta('informe', segmentos.join(','));
      pinta(false); $('.informe').scrollIntoView({ behavior: 'smooth' });
    },
    perfil: async (f) => {
      enPrueba();
      const s = new FormData(f);
      const r = await pide('perfil', { ...Object.fromEntries(s), segmentos: s.getAll('segmentos'), trabaja_en: s.getAll('trabaja_en'), novedades: s.has('novedades') });
      await abre(); const nuevo = $('[data-form=perfil]'); nuevo.closest('details').open = true; avisa(nuevo, r.mensaje);
    },
    sinavisos: async (f) => { const r = await pide('sinavisos', { enlace: E.enlace }); f.outerHTML = pon(H`<p role="status">${r.mensaje}</p>`); },
    entrar: async (f) => { enPrueba(); await pide('entrar', { correo: f.correo.value, clave: f.clave.value }); await abre(); },
    usar: async (f) => {
      const r = await pide('usar', { enlace: E.enlace, ...(f.clave && { clave: f.clave.value }) });
      if (r.pide_clave) { $('#contenido').innerHTML = pon(conEnlace(r)); $('input[name=clave]').focus(); return; }
      E.enlace = null; history.replaceState(null, '', '#hoy'); await abre();
    },
    alta: async (f) => {
      const paso = $$('[data-paso]', f).findIndex((x) => !x.hidden), aqui = $$('[data-paso]', f)[paso];
      for (const c of $$('input, select, textarea', aqui)) if (!c.closest('[hidden]') && !c.checkValidity()) { c.reportValidity(); return; }
      for (const g of $$('[data-grupo]', aqui)) if (!$('input:checked', g)) { $('input', g).focus(); throw new Error(`Elige al menos una opción en «${$('legend', g).textContent}».`); }
      if (paso < 2) return irPaso(f, paso + 1);
      enPrueba();
      const s = new FormData(f), d = Object.fromEntries(s);
      const r = await pide('alta', { ...d, segmentos: s.getAll('segmentos'), intereses: s.getAll('intereses'), condiciones: !!d.condiciones, novedades: !!d.novedades, origen: new URLSearchParams(location.search).get('de') || '' });
      f.outerHTML = pon(H`<h3>Mira tu correo</h3><p>${r.mensaje}</p>`);
    },
  };
  function irPaso(f, n) {
    $$('[data-paso]', f).forEach((x, k) => { x.hidden = k !== n; });
    $$('.pasos li', f).forEach((x, k) => k === n ? x.setAttribute('aria-current', 'step') : x.removeAttribute('aria-current'));
    $('[data-hace=atras]', f).hidden = n === 0;
    $('button.si', f).textContent = n === 2 ? 'Suscribirme gratis' : 'Seguir';
    avisa(f, ''); $(`[data-paso="${n}"] input, [data-paso="${n}"] select`, f).focus();
  }
  const pideEnlace = async (b, para) => {
    const f = b.closest('form');
    if (!f.correo.reportValidity()) return;
    await envia(f, async () => { enPrueba(); avisa(f, (await pide('enlace', { correo: f.correo.value, para })).mensaje); });
  };
  const HACE = {
    ojo: (b) => { const i = b.previousElementSibling, ver = i.type === 'password'; i.type = ver ? 'text' : 'password'; b.textContent = ver ? 'Ocultar' : 'Mostrar'; b.setAttribute('aria-pressed', ver); },
    atras: (b) => { const f = b.closest('form'); irPaso(f, $$('[data-paso]', f).findIndex((x) => !x.hidden) - 1); },
    'enlace-entrar': (b) => pideEnlace(b, 'entrar'),
    'enlace-clave': (b) => pideEnlace(b, 'clave'),
    imprimir: () => window.print(),
    mas: () => { const n = E.f.concursos.ver; E.f.concursos.ver += 20; pinta(false); $$('.filas h3 a')[n]?.focus({ preventScroll: true }); },
    'costes-inicio': () => { E.f.costes = partida(); pinta(false); },
    salir: async () => { await pide('salir', {}); location.hash = ''; location.reload(); },
    clave: async (b) => { const r = await pide('enlace', { correo: E.yo.correo, para: 'clave' }); b.closest('div').innerHTML = pon(H`<p class="peq" style="padding:10px 12px;margin:0">${r.mensaje}</p>`); },
    baja: async (b) => {
      if (!b.dataset.seguro) { b.dataset.seguro = 1; b.textContent = 'Sí, darme de baja ahora'; return; }
      const r = await pide('baja', {}); $('#contenido').innerHTML = pon(H`<h1>Baja hecha</h1><p>${r.mensaje}</p>`); E.modo = 'puerta';
    },
  };
  document.addEventListener('submit', (e) => { const f = e.target, h = FORM[f.dataset.form]; if (h) { e.preventDefault(); envia(f, () => h(f)); } });
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-hace], [data-ir], #abremenu, a[data-ev]');
    if (!b) { const c = $('.cuenta[open]'); if (c && !c.contains(e.target)) c.open = false; return; }
    if (b.id === 'abremenu') { b.setAttribute('aria-expanded', $('#menu').classList.toggle('abierto')); return; }
    if (b.dataset.ir) { location.hash = b.dataset.ir; return; }
    if (b.dataset.ev) { const [t, o] = b.dataset.ev.split(':'); apunta(t, o); return; }
    if (b.dataset.hace) Promise.resolve(HACE[b.dataset.hace](b)).catch((err) => avisa(b.closest('form') || document, err.message, true));
  });
  document.addEventListener('input', (e) => {
    const c = e.target, vista = location.hash.slice(1).split('/')[0] || 'hoy';
    if (c.dataset.coste) { const v = parseFloat(c.value); if (v > 0 || (v === 0 && c.dataset.coste === 'indirectos')) { E.f.costes[c.dataset.coste] = v; $('#cuenta').innerHTML = pon(resultado(E.f.costes)); } return; }
    if (c.dataset.f) { E.f[vista][c.dataset.f] = c.type === 'checkbox' ? c.checked : c.value; if (vista === 'concursos') E.f.concursos.ver = 20; repinta(c); if (c.tagName === 'SELECT' && c.value) apunta('filtro', `${vista}.${c.dataset.f}`); return; }
    if ('rol' in c.dataset) { E.rol = c.value; repinta(c); return; }
    if (c.name === 'tipo_empresa') { const l = $('[data-flota]'); l.hidden = c.value !== 'operador'; }
  });
  window.addEventListener('hashchange', () => {
    if (/^#(enlace|sinavisos)=/.test(location.hash)) return arranca();
    if (!E.enlace) pinta();
  });
  let giro;
  window.addEventListener('resize', () => { clearTimeout(giro); giro = setTimeout(() => $$('[data-graf]').forEach(dibuja), 150); });

  // ---------------------------------------------------------------- arranque
  function entra(modo, yo, datos) {
    Object.assign(E, { modo, yo, datos, rol: ROL_DE[yo?.tipo_empresa] || 'operador' });
    if (yo?.segmentos?.length) E.segmentos = yo.segmentos;
    pinta();
  }
  async function abre() {
    const { yo, formulario, aviso_prueba: aviso } = await pide('yo');
    Object.assign(E, { aviso, formulario });
    entra('dentro', yo, await pide('paquete'));
  }
  async function previa() {        // apagado o con ?previa=1, el superadministrador lo ve todo con su sesión del gestor
    const r = await fetch('/api/gestor?a=iq_previa').catch(() => null);
    if (!r?.ok) return false;
    const d = await r.json();
    Object.assign(E, { formulario: d.formulario, muestra: d.muestra, ejemplo: d.ejemplo, aviso: d.formulario.aviso_prueba });
    entra('previa', null, d.paquete);
    return true;
  }
  async function arranca() {
    if (window.IQ_DATOS) { E.aviso = window.IQ_AVISO || ''; return entra('laboratorio', null, window.IQ_DATOS); }
    if (location.hash.startsWith('#enlace=')) {
      E.enlace = location.hash.slice(8);
      history.replaceState(null, '', location.pathname);
      cabecera('puerta'); $('#contenido').innerHTML = pon(conEnlace());
      return;
    }
    if (location.hash.startsWith('#sinavisos=')) {
      E.enlace = location.hash.slice(11);
      history.replaceState(null, '', location.pathname);
      cabecera('puerta'); $('#contenido').innerHTML = pon(sinAvisos());
      return;
    }
    if (new URLSearchParams(location.search).has('previa') && await previa()) return;
    try { await abre(); } catch (e) {
      try {
        if (e.estado === 503 && await previa()) return;
        if (e.estado !== 401) throw e;
        [E.formulario, E.muestra] = await Promise.all([pide('formulario'), pide('muestra').catch(() => null)]);
        E.aviso = E.formulario.aviso_prueba;
        pinta();
      } catch (err) {
        cabecera('puerta');
        $('#contenido').innerHTML = pon(H`<h1>${err.estado === 503 ? 'Transport IQ se está preparando' : 'Ahora mismo no se puede abrir'}</h1><p class="ent">${err.message}</p><p><a href="https://www.moticias.com/">Volver a MOTICIAS</a></p>`);
      }
    }
  }
  $('#pie').innerHTML = pon(H`<div class="an"><p>Transport IQ lo hace MOVO y se entra desde MOTICIAS. © ${new Date().getFullYear()} Avionline S.L.</p><p>Es información, no asesoría legal ni fiscal. <a href="${LEGAL}">Privacidad</a></p></div>`);
  arranca();
})();

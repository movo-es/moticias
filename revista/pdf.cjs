// node revista/pdf.cjs entrada.html salida.pdf → maqueta en Chromium y guarda el PDF. Sale con 1 si algo no cabe.
const { chromium } = require("playwright"); const path = require("path");
(async () => {
  const [, , html, pdf] = process.argv, b = await chromium.launch(), p = await b.newPage({ viewport: { width: 794, height: 1123 } });
  await p.goto("file://" + path.resolve(html)); const r = await p.evaluate(() => window.maquetar());
  const buf = await p.pdf({ path: pdf, preferCSSPageSize: true, printBackground: true, tagged: true, outline: false }); await b.close();
  const hojas = (buf.toString("latin1").match(/\/Type\s*\/Page\b(?!s)/g) || []).length; // el PDF de verdad, no lo que dice la maqueta
  if (hojas !== r.paginas) r.avisos.push("El PDF tiene " + hojas + " páginas y la maqueta " + r.paginas);
  console.log(JSON.stringify(r)); process.exit(r.avisos.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });

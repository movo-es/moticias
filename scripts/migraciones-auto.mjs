#!/usr/bin/env node
// Migraciones automáticas de Supabase (centro de coordinación, 05-12-2026).
//
// Qué hace, en llano: mira qué ficheros de supabase/migrations/ no constan todavía en la tabla de
// migraciones de la base real y, si se le pide, los aplica uno a uno, cada uno en su propia transacción
// y escribiendo su fila en supabase_migrations.schema_migrations en esa misma transacción.
// Si algo falla, esa migración no deja nada a medias y el resto no se intenta.
//
// Por qué no `supabase db push`: en estos repositorios las filas de la base tienen otra «versión» que el
// nombre del fichero (las escribía el conector o el editor SQL), así que el CLI daría todo por pendiente.
// Aquí se compara por NOMBRE, que sí coincide.
//
// Uso:
//   node scripts/migraciones-auto.mjs comprobar   # solo lee: qué está pendiente y si se puede aplicar solo
//   node scripts/migraciones-auto.mjs aplicar     # aplica lo pendiente (si pasa los frenos)
//
// Necesita SUPABASE_ACCESS_TOKEN (llave personal de Supabase, solo en los secretos de GitHub).
// Opcional: AUTORIZADA=si (la propuesta lleva la etiqueta «migracion-autorizada»), que deja pasar lo que
// los frenos paran por ser delicado. Sin dependencias: Node 22 a secas.

import { readFileSync, readdirSync, existsSync, appendFileSync } from 'node:fs';
import { join } from 'node:path';
import { createHash, randomBytes } from 'node:crypto';

const modo = process.argv[2] ?? 'comprobar';
if (!['comprobar', 'aplicar'].includes(modo)) {
  console.error(`Modo desconocido: ${modo}. Usa «comprobar» o «aplicar».`);
  process.exit(2);
}

const cfg = JSON.parse(readFileSync('supabase/automatizacion.json', 'utf8'));
const carpeta = cfg.carpeta ?? 'supabase/migrations';
const ignorar = new Set(cfg.ignorar ?? []);
const marcar = new Set(cfg.marcar_sin_ejecutar ?? []);
const tope = cfg.tope_por_pasada ?? 5;
const autorizada = process.env.AUTORIZADA === 'si';
const token = process.env.SUPABASE_ACCESS_TOKEN;

const informe = [];
const di = (t = '') => { console.log(t); informe.push(t); };
const fin = (codigo) => {
  if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, informe.join('\n') + '\n');
  if (process.env.INFORME) appendFileSync(process.env.INFORME, informe.join('\n') + '\n');
  process.exit(codigo);
};

di(`### Migraciones de ${cfg.nombre ?? cfg.proyecto} (${modo})`);
di();

if (!token) {
  di('⚪ Falta la llave `SUPABASE_ACCESS_TOKEN` en los secretos del repositorio: no se ha mirado la base.');
  di('Nada se ha aplicado. En cuanto la llave esté guardada, esta comprobación funcionará sola.');
  fin(0);
}

async function sql(query) {
  const r = await fetch(`${process.env.SUPABASE_API ?? 'https://api.supabase.com'}/v1/projects/${cfg.proyecto}/database/query`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ query }),
  });
  const texto = await r.text();
  if (!r.ok) throw new Error(`Supabase contestó ${r.status}: ${texto.slice(0, 800)}`);
  return texto ? JSON.parse(texto) : [];
}

// Lo que dice la base.
let filas;
try {
  filas = await sql('select version, name from supabase_migrations.schema_migrations order by version');
} catch (e) {
  di(`🔴 No se ha podido leer la base: ${e.message}`);
  fin(1);
}
const nombres = new Set(filas.map((f) => f.name));
const versiones = new Set(filas.map((f) => f.version));

// Lo que dice el repositorio.
const ficheros = readdirSync(carpeta).filter((f) => /^[0-9]+[a-z]?_.+\.sql$/.test(f)).sort();
const ver = (f) => f.split('_')[0];
const tallo = (f) => f.replace(/\.sql$/, '');
const sufijo = (f) => tallo(f).slice(ver(f).length + 1);
const aplicada = (f) => nombres.has(tallo(f)) || nombres.has(sufijo(f));
const nombreFila = (f) => (cfg.nombre_fila === 'completo' ? tallo(f) : sufijo(f));

const problemas = [];
const repetidos = Object.create(null);
for (const f of ficheros) (repetidos[sufijo(f)] ??= []).push(f);
for (const [n, fs] of Object.entries(repetidos)) if (fs.length > 1) problemas.push(`Dos ficheros con el mismo nombre «${n}»: ${fs.join(', ')}. Renombra uno.`);

const pendientes = ficheros.filter((f) => !aplicada(f) && !ignorar.has(tallo(f)));
const aMarcar = pendientes.filter((f) => marcar.has(tallo(f)));
const aEjecutar = pendientes.filter((f) => !marcar.has(tallo(f)));

// Frenos: lo que no se aplica solo.
const DELICADO = [
  [/\bdrop\s+(table|schema|column|type|view|materialized\s+view)\b/i, 'borra una tabla, columna, tipo, vista o esquema'],
  [/\btruncate\b/i, 'vacía una tabla'],
  [/\bdelete\s+from\b/i, 'borra filas'],
  [/\balter\s+column\s+\S+\s+(set\s+data\s+)?type\b/i, 'cambia el tipo de una columna'],
  [/\brename\s+(to|column)\b/i, 'renombra algo que el código puede estar usando'],
];
const IMPOSIBLE = [
  [/\bconcurrently\b/i, 'usa CONCURRENTLY, que no admite transacción'],
  [/^\s*(begin|commit|rollback)\s*;/im, 'lleva su propio begin/commit'],
  [/\bvacuum\b/i, 'usa VACUUM, que no admite transacción'],
];
const sinComentarios = (t) => t.replace(/--[^\n]*/g, '').replace(/\/\*[\s\S]*?\*\//g, '');

const plan = [];
for (const f of aEjecutar) {
  const texto = readFileSync(join(carpeta, f), 'utf8');
  const limpio = sinComentarios(texto);
  const delicado = DELICADO.filter(([re]) => re.test(limpio)).map(([, d]) => d);
  const imposible = IMPOSIBLE.filter(([re]) => re.test(limpio)).map(([, d]) => d);
  plan.push({ f, texto, delicado, imposible });
}

if (aEjecutar.length > tope) problemas.push(`Hay ${aEjecutar.length} migraciones pendientes y el tope por pasada es ${tope}. Suele querer decir que la base y el repositorio no coinciden: revisar a mano y apuntar en «marcar_sin_ejecutar» las que ya estaban aplicadas.`);
for (const p of plan) {
  if (p.imposible.length) problemas.push(`${p.f}: ${p.imposible.join('; ')}. Hay que aplicarla a mano.`);
  if (p.delicado.length && !autorizada) problemas.push(`${p.f}: ${p.delicado.join('; ')}. Necesita el visto bueno de Rainer (etiqueta «migracion-autorizada» en la propuesta).`);
}

// Informe.
if (!pendientes.length) di('🟢 La base está al día: no hay migraciones pendientes.');
for (const f of aMarcar) di(`- ${f}: ya estaba aplicada a mano; se apunta su fila sin volver a ejecutarla.`);
for (const p of plan) di(`- ${p.f}: pendiente${p.delicado.length ? ` (delicada: ${p.delicado.join('; ')})` : ''}.`);
if (ignorar.size) di(`- Fuera de la automatización, a propósito: ${[...ignorar].join(', ')}.`);
if (problemas.length) {
  di();
  di('🔴 **No se aplica nada automáticamente:**');
  for (const p of problemas) di(`- ${p}`);
  fin(1);
}
if (modo === 'comprobar') {
  if (pendientes.length) { di(); di('🟡 Al fusionar se aplicará lo de arriba, en este orden.'); }
  fin(0);
}

// Aplicar.
const marca = (() => { let t = 0; return () => { const d = new Date(Date.now() + 1000 * t++); return d.toISOString().replace(/[-:T]/g, '').slice(0, 14); }; })();
const literal = (t) => { const e = `$m${randomBytes(6).toString('hex')}$`; return `${e}${t}${e}`; };
const nuevaVersion = () => { let v; do { v = marca(); } while (versiones.has(v)); versiones.add(v); return v; };

di();
for (const f of aMarcar) {
  const texto = readFileSync(join(carpeta, f), 'utf8');
  await sql(`insert into supabase_migrations.schema_migrations (version, name, statements) values ('${nuevaVersion()}', ${literal(nombreFila(f))}, array[${literal(texto)}])`);
  di(`✅ ${f}: fila apuntada (no se ha vuelto a ejecutar).`);
}
for (const p of plan) {
  const v = nuevaVersion();
  try {
    await sql(`begin;\n${p.texto}\n;\ninsert into supabase_migrations.schema_migrations (version, name, statements) values ('${v}', ${literal(nombreFila(p.f))}, array[${literal(p.texto)}]);\ncommit;`);
  } catch (e) {
    di(`🔴 ${p.f}: ha fallado y no se ha aplicado (la transacción se deshace entera). ${e.message}`);
    di('Las siguientes no se han intentado.');
    fin(1);
  }
  const [comprobada] = await sql(`select md5(array_to_string(statements, '')) as huella from supabase_migrations.schema_migrations where version = '${v}'`);
  const huella = createHash('md5').update(p.texto).digest('hex');
  if (!comprobada || comprobada.huella !== huella) {
    di(`🔴 ${p.f}: la base no confirma lo aplicado (falta su fila o no coincide la huella). Revisar a mano.`);
    fin(1);
  }
  di(`✅ ${p.f}: aplicada y comprobada (versión ${v}).`);
}
fin(0);

#!/usr/bin/env node
/**
 * norm_check.mjs — stile 5/25/5 (CLAUDE.md) sui file .js e .jsx.
 *
 * Stesse regole di norm_check.py: per file al massimo 5 funzioni "dirette"
 * (dichiarazioni e funzioni assegnate a livello di modulo, anche dentro
 * memo()/forwardRef(), più i metodi delle classi; le funzioni annidate e le
 * callback passate a chiamate di primo livello come app.on() o test() fanno
 * parte del corpo o della chiamata), 25 righe di codice per funzione (righe
 * vuote e commenti esclusi), 5 argomenti. Un file con il commento di
 * eccezione (vedi CLAUDE.md, "ignora-file") viene elencato e non conta.
 *
 * Il parser è quello di Rollup, già dipendenza di Vite: serve `npm ci` in
 * frontend/. Uso: node scripts/norm_check.mjs [percorsi...]
 */
import { createRequire } from "node:module";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";

const { parseAst } = createRequire(new URL("../frontend/package.json", import.meta.url))("rollup/parseAst");
const MAX = { funzioni: 5, righe: 25, argomenti: 5 };
const PREDEFINITI = ["frontend/src", "frontend/e2e", "frontend/vite.config.js",
  "frontend/vite-plugin-sw.js", "frontend/playwright.config.js", "frontend/pwa", "electron"];
const FUNZIONE = /^(FunctionDeclaration|FunctionExpression|ArrowFunctionExpression)$/;
const ECCEZIONE = /^\s*(\/\/|\/?\*|\{\s*\/\*).*norm-check: ignora-file/m;
// memo(...), forwardRef(...), React.memo(...): sì; (...).map(...): no.
const avvolge = (c) => c.type === "Identifier" || (c.type === "MemberExpression" && c.object.type === "Identifier");

// Le funzioni "dirette" di un nodo di primo livello del modulo.
function funzioniDirette(nodo) {
  if (!nodo || typeof nodo !== "object") return [];
  if (FUNZIONE.test(nodo.type)) return [nodo];
  if (nodo.type === "ClassDeclaration" || nodo.type === "ClassExpression")
    return nodo.body.body.filter((m) => m.value && FUNZIONE.test(m.value.type)).map((m) => m.value);
  const figli = {
    ExportNamedDeclaration: [nodo.declaration], ExportDefaultDeclaration: [nodo.declaration],
    VariableDeclaration: nodo.declarations, VariableDeclarator: [nodo.init],
    CallExpression: nodo.callee && avvolge(nodo.callee) ? nodo.arguments : [],
  }[nodo.type] || [];
  return figli.flatMap(funzioniDirette);
}

// Numero di riga (da 1) di ogni offset, e le righe che sono codice vero.
function analizzaRighe(sorgente) {
  const inizi = [0];
  for (let i = 0; i < sorgente.length; i++) if (sorgente[i] === "\n") inizi.push(i + 1);
  const riga = (off) => { let lo = 0, hi = inizi.length - 1;
    while (lo < hi) { const m = (lo + hi + 1) >> 1; if (inizi[m] <= off) lo = m; else hi = m - 1; }
    return lo + 1; };
  const codice = sorgente.split("\n").map((t) => {
    t = t.trim();
    return t !== "" && !/^(\/\/|\/\*|\*|\{\s*\/\*)/.test(t);
  });
  return { riga, codice };
}

function controllaFile(percorso) {
  const sorgente = readFileSync(percorso, "utf8");
  if (ECCEZIONE.test(sorgente)) return null;
  const { riga, codice } = analizzaRighe(sorgente);
  const funzioni = parseAst(sorgente, { jsx: true }).body.flatMap(funzioniDirette);
  const problemi = [];
  if (funzioni.length > MAX.funzioni) problemi.push(`${percorso}: ${funzioni.length} funzioni (max ${MAX.funzioni})`);
  for (const f of funzioni) {
    const [da, a] = [riga(f.start), riga(f.end)];
    const nome = f.id?.name || `funzione a riga ${da}`;
    const righe = codice.slice(da, a).filter(Boolean).length;
    if (righe > MAX.righe) problemi.push(`${percorso}:${da}: ${nome} ha ${righe} righe (max ${MAX.righe})`);
    if (f.params.length > MAX.argomenti)
      problemi.push(`${percorso}:${da}: ${nome} ha ${f.params.length} argomenti (max ${MAX.argomenti})`);
  }
  return problemi;
}

// I file .js/.jsx sotto i percorsi dati, escluse le cartelle generate.
function raccogli(percorso) {
  if (statSync(percorso).isFile()) return /\.jsx?$/.test(percorso) ? [percorso] : [];
  return readdirSync(percorso).sort().filter((n) => !["node_modules", "dist"].includes(n))
    .flatMap((n) => raccogli(join(percorso, n)));
}

const file = (process.argv.length > 2 ? process.argv.slice(2) : PREDEFINITI).flatMap(raccogli);
const esiti = file.map((f) => [f, controllaFile(f)]);
esiti.filter(([, p]) => p === null).forEach(([f]) => console.log(`  (eccezione dichiarata) ${f}`));
const problemi = esiti.flatMap(([, p]) => p || []);
problemi.forEach((p) => console.log(`  ${p}`));
console.log(`${problemi.length} violazioni in ${file.length} file JS/JSX.`);
process.exit(problemi.length ? 1 : 0);

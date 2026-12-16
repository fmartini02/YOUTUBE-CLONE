/**
 * vite-plugin-sw.js — genera dist/sw.js a ogni `npm run build`.
 *
 * Prende il modello pwa/sw.js e gli antepone l'elenco dei file della shell
 * (index.html, bundle, font, più manifest e icone da public/) e una versione:
 * l'hash di quei file. Così il nome della cache cambia solo quando cambia il
 * build, e i client non restano mai sulla versione vecchia dopo un
 * aggiornamento di dist/ (vedi il docstring di pwa/sw.js).
 *
 * Esclusi da public/: cast-receiver.html (la apre il Chromecast, non l'app).
 * Solo in build: in sviluppo (`npm run dev`) il service worker non esiste e
 * src/pwa/ non lo registra.
 */
import { createHash } from "node:crypto";
import { readFileSync, readdirSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";

const ESCLUSI = new Set(["cast-receiver.html"]);

// I file di public/ come percorsi serviti ("/icons/icon-192.png") col contenuto.
function filePubblici(cartella, base = cartella) {
  return readdirSync(cartella, { withFileTypes: true }).flatMap((voce) => {
    const pieno = join(cartella, voce.name);
    if (voce.isDirectory()) return filePubblici(pieno, base);
    const servito = "/" + relative(base, pieno).split(sep).join("/");
    return ESCLUSI.has(voce.name) ? [] : [[servito, readFileSync(pieno)]];
  });
}

// I file del bundle (index.html, assets/*) col contenuto, come sopra. Non i
// chunk caricati con import() e basta (hls.js, ~600 KB, solo per le dirette):
// nella cache li scaricherebbero tutti a ogni aggiornamento, anche chi non
// apre mai una diretta. Arrivano dalla rete quando servono.
function fileDelBundle(bundle) {
  return Object.values(bundle)
    .filter((voce) => !(voce.type === "chunk" && voce.isDynamicEntry && !voce.isEntry))
    .map((voce) => ["/" + voce.fileName, voce.type === "chunk" ? voce.code : voce.source]);
}

function creaServiceWorker(elenco, modello) {
  const hash = createHash("sha256").update(modello);
  for (const [percorso, contenuto] of elenco) hash.update(percorso).update(contenuto);
  const dati = { versione: hash.digest("hex").slice(0, 12), file: elenco.map(([p]) => p).sort() };
  return `const YTPROXY_SW = ${JSON.stringify(dati)};\n` + modello;
}

// enforce "post": index.html entra nel bundle col generateBundle del plugin
// HTML di Vite, che deve venire prima di questo.
export default function serviceWorker() {
  return {
    name: "ytproxy-service-worker",
    apply: "build",
    enforce: "post",
    generateBundle(_opzioni, bundle) {
      const modello = readFileSync(new URL("./pwa/sw.js", import.meta.url), "utf8");
      const pubblica = fileURLToPath(new URL("./public", import.meta.url));
      const elenco = [...fileDelBundle(bundle), ...filePubblici(pubblica)]
        .filter(([percorso]) => !percorso.endsWith(".map"));
      this.emitFile({ type: "asset", fileName: "sw.js", source: creaServiceWorker(elenco, modello) });
    },
  };
}

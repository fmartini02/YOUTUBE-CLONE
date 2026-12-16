// passi.js — il motore degli scenari: apre un video, misura la base della
// sincronia, poi esegue "passi" (un gesto + qualche secondo di visione) e per
// ognuno elenca i problemi che un utente vedrebbe. I problemi di tutti i passi
// sono raccolti con expect.soft: uno scenario arriva sempre in fondo e dice
// TUTTO quello che non va, non solo il primo.
import { expect } from "@playwright/test";
import { analizza, mediana, BLOCCO_MS } from "./misure.js";
import { stato } from "./comandi.js";

// I video finti (server/tests/youtube_finto.py): uno per codec. `VIDEO=av1`
// (o h264, vp9, separati da virgola) per provarne solo alcuni.
const TUTTI = { av1: "provaAV1xxx", h264: "provaH264xx", vp9: "provaVP9xxx" };
export const VIDEO = (process.env.VIDEO || Object.keys(TUTTI).join(",")).split(",").map(c => [c, TUTTI[c]]);
export const DURATA = 60;
export const entro = t => Math.max(0, Math.min(DURATA, t));

// Da un salto al primo fotogramma del punto giusto, server locale compreso.
const RIPARTENZA_MAX_MS = 3000;
// Scarto audio/video ammesso rispetto alla base, in più o in meno: 45 ms è
// la soglia sotto cui l'audio in anticipo non si percepisce (ITU-R BT.1359;
// in ritardo la soglia è 125 ms, qui si resta più severi). Sotto i 40 le
// misure del browser headless oscillano già di ±20 ms (uscita audio).
const SINCRONIA_MS = 45;
// Il primo lampo dopo un gesto (salto, riapertura) ha una coda più larga:
// l'uscita audio si riassesta quando il flusso riparte. Su 486 misure:
// lampi successivi fra −36 e +16 ms, primi lampi fino a −50 (1 su 169 oltre
// i 45). Una desincronia vera resta anche sui lampi dopo, e lì la soglia è 45.
const SINCRONIA_PRIMO_MS = 60;
const VELOCITA_TOLLERANZA = 0.1;

// Apre il video, aspetta che suoni, e misura la base della sincronia
// (`misuraBase: false` per misurare solo l'avvio, senza i 6 s di visione).
export async function apri(page, id, { misuraBase = true } = {}) {
  if (!page.__sondata) await page.addInitScript({ path: new URL("./sonda-pagina.js", import.meta.url).pathname });
  page.__sondata = true;
  await page.goto(`/watch?v=${id}`);
  // Se non parte, lo stato del <video> dice perché (errore di decodifica,
  // rete ferma, audio non agganciato...): un "timeout" da solo non basta.
  await page.waitForFunction(() => window.__sonda?.audioPronto && window.__sonda.frame.length > 25, null, { timeout: 20_000 })
    .catch(async () => {
      const s = await page.evaluate(() => {
        const v = document.querySelector("video");
        return { readyState: v?.readyState, networkState: v?.networkState, paused: v?.paused, t: v?.currentTime,
          errore: v?.error?.message, src: v?.src?.slice(0, 40), frame: window.__sonda?.frame.length, sonda: window.__sonda?.errori };
      });
      throw new Error(`il video non parte entro 20 s: ${JSON.stringify(s)}`);
    });
  if (!misuraBase) return null;
  await page.waitForTimeout(6000);
  const dati = await page.evaluate(() => window.__sonda);
  const base = mediana(analizza(dati, { da: 0, a: Infinity }).sincronia.map(s => s.scarto));
  expect(base, "nessun bip agganciato ai lampi all'avvio: audio assente?").not.toBeNull();
  expect(Math.abs(base), "latenza audio/video di base fuori misura").toBeLessThan(150);
  return { page, base, rapporto: [] };
}

function problemi(r, { atteso, velocita, fermo, vietati, fine }, base) {
  const out = [];
  if (fermo) return r.velocita ? [`doveva restare fermo, avanza a ${r.velocita}x`] : out;
  // Un passo che non mostra nemmeno un fotogramma è un video fermo, salvo
  // pausa voluta o fine del video: senza questo controllo passava muto.
  if (!fine && !r.tempiMostrati.length && atteso == null) out.push("nessun fotogramma mostrato: video fermo");
  if (atteso != null && (r.ripartenzaMs == null || r.ripartenzaMs > RIPARTENZA_MAX_MS)) {
    out.push(`non riparte da ${atteso.toFixed(1)}s entro ${RIPARTENZA_MAX_MS} ms (ripartenza: ${r.ripartenzaMs})`);
  }
  if (!fine && r.bloccoMs > BLOCCO_MS) out.push(`blocco di ${r.bloccoMs} ms`);
  if (velocita != null && r.velocita != null && Math.abs(r.velocita - velocita) > velocita * VELOCITA_TOLLERANZA) {
    out.push(`avanza a ${r.velocita}x invece di ${velocita}x`);
  }
  r.sincronia.forEach((s, i) => {
    if (s.scarto == null) out.push(`lampo a ${s.t}s senza bip: audio perso`);
    else if (Math.abs(s.scarto - base) > (i ? SINCRONIA_MS : SINCRONIA_PRIMO_MS)) out.push(`desincronia a ${s.t}s: ${s.scarto - base} ms`);
  });
  for (const [x, y, ammessi = 0] of vietati || []) {
    const dentro = r.tempiMostrati.filter(t => t > x && t < y);
    if (dentro.length > ammessi) out.push(`mostrato ${dentro.length} fotogrammi dentro ${x}-${y}s, da saltare`);
  }
  return out;
}

// Un passo: `azione(page)`, poi `attesaMs` di visione. `salto(t)` dà il punto
// d'arrivo atteso dalla posizione t di prima; `velocita` quella a cui deve
// avanzare (null: non controllarla, es. un salto SponsorBlock a metà passo);
// `margine` quanto lontano dal punto atteso vale come arrivo; `fermo` se deve
// restare in pausa; `fine` se il video arriva alla fine (poi niente
// fotogrammi: non è un blocco); `vietati` intervalli [da, a, fotogrammi
// ammessi] da non mostrare; `assestaMs` per raffiche di comandi dall'esito
// intermedio imprevedibile: si misura solo da quel momento in poi.
export async function passo(ctx, nome, azione, opzioni = {}) {
  const { attesaMs = 4000, salto = null, velocita = 1, margine = 0.6, assestaMs = 0 } = opzioni;
  const prima = await stato(ctx.page);
  await azione(ctx.page);
  await ctx.page.waitForTimeout(attesaMs);
  const dopo = await stato(ctx.page);
  const dati = await ctx.page.evaluate(() => window.__sonda);
  const atteso = salto ? salto(prima.t) : null;
  const r = analizza(dati, { da: prima.ora + assestaMs, a: dopo.ora, atteso, margine });
  const lista = problemi(r, { ...opzioni, atteso, velocita }, ctx.base);
  ctx.rapporto.push({ passo: nome, da: +prima.t.toFixed(1), atteso: atteso?.toFixed(1) ?? "", a: +dopo.t.toFixed(1),
    "ripartenza ms": r.ripartenzaMs ?? "", "blocco ms": r.bloccoMs, velocità: r.velocita ?? "",
    "A/V ms": r.sincronia.map(s => (s.scarto == null ? "—" : s.scarto - ctx.base)).join(" "), problemi: lista.length });
  expect.soft(lista, `passo "${nome}"`).toEqual([]);
  return { prima, dopo, r };
}

// Tabella di tutti i passi dello scenario, stampata a fine test.
export function stampa(ctx, titolo) {
  console.log(`\n${titolo} (base A/V ${ctx.base} ms)`);
  console.table(ctx.rapporto);
}

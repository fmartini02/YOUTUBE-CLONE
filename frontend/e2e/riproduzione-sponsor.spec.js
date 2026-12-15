// SponsorBlock: intro e sponsorizzazione finte (server/tests/server_finto.py,
// intro 3-6.5 s, sponsor 40-46 s). Il player deve saltarle da solo — anche
// entrandoci con la barra o a velocità alta — e dopo il salto ripartire
// senza blocchi e in sincronia.
import { test } from "@playwright/test";
import { impostazione, tocchi, toccaBarra } from "./comandi.js";
import { apri, passo, stampa, VIDEO, entro } from "./passi.js";

const INTRO = [3.6, 6.4];
const SPONSOR = [40.6, 45.9];
const spons = id => id.replace("prova", "spons");

for (const [codec, id] of VIDEO) {
  test(`salto di intro e sponsorizzazioni [${codec}]`, async ({ page }) => {
    const ctx = await apri(page, spons(id));
    // Il tocco sulla barra a 0 % parte da 0: l'intro arriva dopo 3 s.
    const v = { velocita: null, margine: 1.2 };
    await passo(ctx, "intro saltata", p => toccaBarra(p, 0), { ...v, salto: () => 0, attesaMs: 7000, vietati: [INTRO] });
    await passo(ctx, "sponsor saltato arrivandoci", p => toccaBarra(p, 0.6), { ...v, salto: () => 36, attesaMs: 7000, vietati: [SPONSOR] });
    // Saltandoci dentro, il player mostra un attimo dello sponsor prima di
    // saltarlo: il controllo parte dagli aggiornamenti di posizione, dopo che
    // il salto è atterrato (misurato: 0-8 fotogrammi). Al massimo 10, 0.4 s;
    // poi deve ripartire dalla fine (46 s).
    await passo(ctx, "barra dentro lo sponsor", p => toccaBarra(p, 0.7), { ...v, salto: () => 46, attesaMs: 4000, vietati: [[40.6, 45.9, 10]] });
    await passo(ctx, "→ dentro lo sponsor", async p => { await toccaBarra(p, 0.55); await p.waitForTimeout(1500); await p.keyboard.press("ArrowRight"); },
      { ...v, attesaMs: 4000, vietati: [[40.6, 45.9, 10]] });
    await passo(ctx, "sponsor a 2x", async p => { await impostazione(p, ["Riproduzione veloce", "2x"]); await toccaBarra(p, 0.6); },
      { ...v, salto: () => 36, attesaMs: 5000, vietati: [SPONSOR] });
    await passo(ctx, "intro a 2x", p => toccaBarra(p, 0), { ...v, salto: () => 0, attesaMs: 4000, vietati: [INTRO] });
    stampa(ctx, `SponsorBlock [${codec}]`);
  });
}

// BUG NOTO (trovato da questi test): sul telefono l'avviso "Sponsor saltato ·
// Annulla" resta 6 s (AVVISO_MS in SponsorOverlay.jsx) a metà altezza del
// video e copre il centro e il terzo destro: in quel tempo il tocco al centro
// non fa niente, e il doppio tocco per andare avanti finisce su "Annulla" —
// il video torna INDIETRO, dentro lo sponsor appena saltato.
// `test.fail`: quando verrà corretto il test passerà, Playwright lo segnalerà,
// e questo segno andrà tolto.
test("doppio tocco mentre c'è l'avviso \"Sponsor saltato\"", async ({ page }) => {
  test.fail(true, "BUG noto: l'avviso SponsorBlock copre il lato destro del video per 6 s");
  const ctx = await apri(page, "sponsAV1xxx");
  await passo(ctx, "arrivo allo sponsor", p => toccaBarra(p, 0.6), { salto: () => 36, margine: 1.2, velocita: null, attesaMs: 5000 });
  await passo(ctx, "doppio tocco → subito dopo il salto", p => tocchi(p, "destra", 2), { salto: t => entro(t + 10), margine: 1.6, attesaMs: 3500 });
  stampa(ctx, "Doppio tocco con l'avviso SponsorBlock");
});

// Riproduzione veloce: velocità dal menu, salti e doppi tocchi a velocità
// alta, "tieni premuto" per il 2x temporaneo. Il video deve avanzare alla
// velocità scelta senza blocchi e senza che l'audio si stacchi dal video.
import { test } from "@playwright/test";
import { impostazione, tocchi, toccaBarra } from "./comandi.js";
import { apri, passo, stampa, VIDEO, entro } from "./passi.js";

const velocita = v => p => impostazione(p, ["Riproduzione veloce", `${v}x`]);

for (const [codec, id] of VIDEO) {
  test(`velocità e salti veloci [${codec}]`, async ({ page }) => {
    const ctx = await apri(page, id);
    await passo(ctx, "1.5x", velocita(1.5), { velocita: 1.5 });
    await passo(ctx, "2x", velocita(2), { velocita: 2 });
    await passo(ctx, "→ a 2x", p => p.keyboard.press("ArrowRight"), { salto: t => entro(t + 10), velocita: 2 });
    await passo(ctx, "barra al 20% a 2x", p => toccaBarra(p, 0.2), { salto: () => 12, margine: 1.2, velocita: 2 });
    await passo(ctx, "3 tocchi → a 2x", p => tocchi(p, "destra", 3), { salto: t => entro(t + 20), margine: 2.2, velocita: 2 });
    await passo(ctx, "3x", velocita(3), { velocita: 3, attesaMs: 3000 });
    await passo(ctx, "← ×2 a 3x", async p => { await p.keyboard.press("ArrowLeft"); await p.keyboard.press("ArrowLeft"); },
      { salto: t => entro(t - 20), margine: 1.5, velocita: 3, attesaMs: 3000 });
    await passo(ctx, "torna a 1x", p => impostazione(p, ["Riproduzione veloce", "Torna a velocità normale"]), { velocita: 1 });
    stampa(ctx, `Velocità [${codec}]`);
  });

  test(`tieni premuto per il 2x [${codec}]`, async ({ page }) => {
    const ctx = await apri(page, id);
    // Durante la pressione (3 s) il video va a 2x, poi torna a 1x da solo:
    // in media sulla finestra ~1.9x, e niente pausa al rilascio.
    await passo(ctx, "tieni premuto 3 s", p => tocchi(p, "centro", 1, { durataMs: 3000 }), { velocita: 1.9, attesaMs: 300 });
    await passo(ctx, "dopo il rilascio: 1x", async () => {}, { velocita: 1, attesaMs: 3000 });
    await passo(ctx, "tieni premuto a 1.5x", async p => { await velocita(1.5)(p); await tocchi(p, "centro", 1, { durataMs: 2500 }); },
      { velocita: null, attesaMs: 300 });
    await passo(ctx, "dopo il rilascio: torna a 1.5x", async () => {}, { velocita: 1.5, attesaMs: 3000 });
    stampa(ctx, `Tieni premuto [${codec}]`);
  });
}

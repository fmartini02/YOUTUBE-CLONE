// Cambio di qualità durante la visione, che nel server finto cambia anche
// codec (360p → H.264, 720p → VP9, migliore → quello del video, vedi
// server/tests/youtube_finto.py): il player deve riaprire il flusso dallo
// stesso punto, in sincronia. E la pausa: ferma davvero, riparte pulita.
import { test } from "@playwright/test";
import { impostazione, tocchi } from "./comandi.js";
import { apri, passo, stampa, VIDEO, entro } from "./passi.js";

const qualita = q => p => impostazione(p, [q]);
// Il flusso si riapre dal punto in cui era: margine per il tempo di riapertura.
const qui = { salto: t => t, margine: 1.5 };

for (const [codec, id] of VIDEO) {
  test(`cambio di qualità [${codec}]`, async ({ page }) => {
    const ctx = await apri(page, id);
    await passo(ctx, "360p (H.264)", qualita("360p"), qui);
    await passo(ctx, "720p (VP9)", qualita("720p"), qui);
    await passo(ctx, "migliore", qualita("Migliore qualità"), qui);
    await passo(ctx, "→ subito dopo il cambio", async p => { await qualita("360p")(p); await p.keyboard.press("ArrowRight"); },
      { salto: t => entro(t + 10), margine: 1.5 });
    await passo(ctx, "cambio a 2x", async p => { await impostazione(p, ["Riproduzione veloce", "2x"]); await qualita("720p")(p); },
      { ...qui, velocita: 2 });
    await passo(ctx, "doppio tocco e cambio insieme", async p => { await tocchi(p, "sinistra", 2); await qualita("Migliore qualità")(p); },
      { salto: t => entro(t - 10), margine: 2.5, velocita: 2 });
    stampa(ctx, `Qualità [${codec}]`);
  });

  test(`pausa e ripresa [${codec}]`, async ({ page }) => {
    const ctx = await apri(page, id);
    const pausa = p => p.keyboard.press("k");
    await passo(ctx, "pausa", pausa, { fermo: true, attesaMs: 3000 });
    await passo(ctx, "ripresa", pausa, qui);
    await passo(ctx, "→ in pausa", async p => { await pausa(p); await p.keyboard.press("ArrowRight"); }, { fermo: true, attesaMs: 3000 });
    await passo(ctx, "ripresa dopo il salto", pausa, qui);
    await passo(ctx, "qualità in pausa", async p => { await pausa(p); await qualita("360p")(p); }, { fermo: true, attesaMs: 3000 });
    await passo(ctx, "ripresa dopo il cambio", pausa, qui);
    await passo(ctx, "pausa lunga (15 s)", pausa, { fermo: true, attesaMs: 15000 });
    await passo(ctx, "ripresa dopo la pausa lunga", pausa, qui);
    stampa(ctx, `Pausa [${codec}]`);
  });
}

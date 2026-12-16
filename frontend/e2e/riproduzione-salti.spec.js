// Avanti e indietro: tasti (anche ripetuti in fretta), barra di avanzamento
// e doppi tocchi che si sommano. Dopo ogni gesto il video deve ripartire dal
// punto giusto, senza blocchi e con audio e video insieme.
import { test } from "@playwright/test";
import { tocchi, toccaBarra } from "./comandi.js";
import { apri, passo, stampa, VIDEO, entro } from "./passi.js";

const premi = (tasto, volte = 1) => async page => {
  for (let i = 0; i < volte; i++) await page.keyboard.press(tasto, { delay: 30 });
};

for (const [codec, id] of VIDEO) {
  test(`salti con tasti e barra [${codec}]`, async ({ page }) => {
    const ctx = await apri(page, id);
    await passo(ctx, "→ 10 s", premi("ArrowRight"), { salto: t => entro(t + 10) });
    await passo(ctx, "← 10 s", premi("ArrowLeft"), { salto: t => entro(t - 10) });
    await passo(ctx, "→ ×3 di fila", premi("ArrowRight", 3), { salto: t => entro(t + 30), margine: 1 });
    await passo(ctx, "← ×2 di fila", premi("ArrowLeft", 2), { salto: t => entro(t - 20), margine: 1 });
    await passo(ctx, "barra al 25%", p => toccaBarra(p, 0.25), { salto: () => 15, margine: 1.2 });
    await passo(ctx, "barra all'80%", p => toccaBarra(p, 0.8), { salto: () => 48, margine: 1.2 });
    await passo(ctx, "← subito dopo la barra", async p => { await toccaBarra(p, 0.5); await premi("ArrowLeft")(p); },
      { salto: () => 20, margine: 1.5 });
    await passo(ctx, "barra al 95%: fino alla fine", p => toccaBarra(p, 0.95), { salto: () => 57, margine: 1.2, attesaMs: 6000, fine: true });
    stampa(ctx, `Salti [${codec}]`);
  });

  test(`doppi tocchi che si sommano [${codec}]`, async ({ page }) => {
    const ctx = await apri(page, id);
    // Il salto parte 500 ms dopo l'ultimo tocco (SEEK_BURST_MS): il video
    // intanto avanza, da qui il margine più largo.
    const m = { margine: 1.6, attesaMs: 4500 };
    await passo(ctx, "doppio tocco → +10", p => tocchi(p, "destra", 2), { ...m, salto: t => entro(t + 10) });
    await passo(ctx, "4 tocchi → +30", p => tocchi(p, "destra", 4), { ...m, salto: t => entro(t + 30) });
    await passo(ctx, "3 tocchi ← −20", p => tocchi(p, "sinistra", 3), { ...m, salto: t => entro(t - 20) });
    // Primo doppio tocco veloce, poi più lenti (~450 ms fra un dito e
    // l'altro): devono continuare a sommarsi (SEEK_BURST_MS, 500 ms).
    await passo(ctx, "4 tocchi ←, gli ultimi lenti: −30", p => tocchi(p, "sinistra", 4, { intervalloMs: [150, 380, 380] }),
      { ...m, salto: t => entro(t - 30) });
    await passo(ctx, "tocchi mentre riparte da un salto", async p => { await premi("ArrowRight")(p); await tocchi(p, "destra", 3); },
      { ...m, salto: t => entro(t + 30) });
    await passo(ctx, "tocchi avanti oltre la fine", p => tocchi(p, "destra", 9), { ...m, salto: () => 60, attesaMs: 3000, fine: true });
    stampa(ctx, `Doppi tocchi [${codec}]`);
  });
}

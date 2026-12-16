// Combinazioni a raffica: più comandi uno dietro l'altro, senza aspettare che
// il player si assesti (ogni salto, cambio di qualità o di velocità riapre o
// tocca il flusso mentre il precedente è ancora in volo). Dove il punto
// d'arrivo è prevedibile lo si controlla; altrimenti si misura da quando il
// player dovrebbe essersi assestato: niente blocchi, velocità giusta, audio e
// video insieme.
import { test } from "@playwright/test";
import { impostazione, tocchi, toccaBarra } from "./comandi.js";
import { apri, passo, stampa, VIDEO, entro } from "./passi.js";

const veloce = v => p => impostazione(p, ["Riproduzione veloce", v === 1 ? "Torna a velocità normale" : `${v}x`]);
const qualita = q => p => impostazione(p, [q]);
const tasti = sequenza => async p => { for (const k of sequenza) await p.keyboard.press(k, { delay: 30 }); };

for (const [codec, id] of VIDEO) {
  test(`raffiche di comandi [${codec}]`, async ({ page }) => {
    const ctx = await apri(page, id);
    const assesta = { assestaMs: 3000, attesaMs: 6000 };
    await passo(ctx, "2x, 3 tocchi →, 360p, ←", async p => {
      await veloce(2)(p); await tocchi(p, "destra", 3); await qualita("360p")(p); await tasti(["ArrowLeft"])(p);
    }, { ...assesta, velocita: 2 });
    // Dopo la fine il video resta fermo: la raffica di frecce parte da 6 s.
    await passo(ctx, "torna indietro con la barra", p => toccaBarra(p, 0.1), { salto: () => 6, margine: 1.5, velocita: 2 });
    // Netto +20: a 2x, con +40 il video arrivava alla fine durante il passo,
    // e un video finito resta fermo (i passi dopo non proverebbero niente).
    await passo(ctx, "→ →, ← poi → di fila", tasti(["ArrowRight", "ArrowRight", "ArrowLeft", "ArrowRight"]),
      { salto: t => entro(t + 20), margine: 2.5, velocita: 2, attesaMs: 4000 });
    await passo(ctx, "qualità ×3 di fila", async p => { await qualita("720p")(p); await qualita("360p")(p); await qualita("Migliore qualità")(p); },
      { salto: t => t, margine: 2.5, velocita: 2 });
    // ← e non →: da ~50 s, +10 a 2x porterebbe il video alla fine.
    await passo(ctx, "1x e tieni premuto durante un salto", async p => {
      await veloce(1)(p); await tasti(["ArrowLeft"])(p); await tocchi(p, "centro", 1, { durataMs: 2500 });
    }, { ...assesta, velocita: 1 });
    await passo(ctx, "barra al 30%", p => toccaBarra(p, 0.3), { salto: () => 18, margine: 1.5 });
    await passo(ctx, "pausa, 2 tocchi →, 720p, ripresa", async p => {
      await tasti(["k"])(p); await tocchi(p, "destra", 2); await p.waitForTimeout(800); await qualita("720p")(p); await tasti(["k"])(p);
    }, { ...assesta, velocita: 1 });
    // Netto zero (−10 col tasto, +10 col doppio tocco): due salti in volo
    // insieme a 3x, senza sbattere contro l'inizio o la fine del video. Il
    // punto d'arrivo coincide con quello di partenza, quindi niente `salto`
    // (combacerebbe coi fotogrammi di PRIMA dei salti): si misura da quando
    // entrambi sono atterrati.
    await passo(ctx, "3x, ← e doppio tocco →", async p => {
      await veloce(3)(p); await tasti(["ArrowLeft"])(p); await tocchi(p, "destra", 2);
    }, { assestaMs: 2500, attesaMs: 4500, velocita: 3 });
    await passo(ctx, "torna a 1x e guarda", veloce(1), { velocita: 1, attesaMs: 5000 });
    stampa(ctx, `Raffiche [${codec}]`);
  });
}

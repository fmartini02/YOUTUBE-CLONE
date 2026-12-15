// Avvio: un video aperto deve partire da solo e in fretta, ogni volta (aperto
// più volte di fila: un problema che capita una volta su otto non si vede
// con un'apertura sola). E l'autoplay spento va rispettato.
import { test, expect } from "@playwright/test";
import { apri, VIDEO } from "./passi.js";

const APERTURE = 4;
// Dalla navigazione al primo fotogramma in movimento, server locale.
const AVVIO_MAX_MS = 4000;

for (const [codec, id] of VIDEO) {
  test(`parte da solo, ${APERTURE} aperture di fila [${codec}]`, async ({ page }) => {
    const tempi = [];
    for (let i = 0; i < APERTURE; i++) {
      const t0 = Date.now();
      await apri(page, id, { misuraBase: false });
      tempi.push(Date.now() - t0);
    }
    console.log(`Avvio [${codec}]: ${tempi.join(", ")} ms`);
    expect(Math.max(...tempi), `avvii in ms: ${tempi}`).toBeLessThan(AVVIO_MAX_MS);
  });
}

// BUG NOTO (trovato da questi test): con l'autoplay spento nelle Impostazioni
// il video parte lo stesso quasi sempre (7 aperture su 8, misurato). Il
// player decide all'apertura con `prefs.autoplay`, ma le preferenze arrivano
// da /api/prefs DOPO: fino ad allora vale il predefinito (acceso, in
// hooks/usePrefs.jsx). `test.fail`: quando verrà corretto, questo segno va tolto.
test("con l'autoplay spento il video resta fermo", async ({ page, request }) => {
  test.fail(true, "BUG noto: l'autoplay spento è ignorato se le preferenze arrivano dopo l'apertura");
  await request.patch("/api/prefs", { data: { autoplay: false } });
  try {
    for (let i = 0; i < APERTURE; i++) {
      await page.goto("/watch?v=provaAV1xxx");
      await page.waitForFunction(() => document.querySelector("video")?.readyState >= 3, null, { timeout: 15_000 });
      await page.waitForTimeout(1500);
      const fermo = await page.evaluate(() => document.querySelector("video").paused);
      expect.soft(fermo, `apertura ${i + 1}: il video è partito da solo`).toBe(true);
    }
  } finally {
    await request.patch("/api/prefs", { data: { autoplay: true } });
  }
});

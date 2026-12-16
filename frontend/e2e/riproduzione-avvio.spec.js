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

// Regressione: con l'autoplay spento il video partiva lo stesso 7 aperture su
// 8, perché il player decideva all'apertura prima che /api/prefs rispondesse
// (fino ad allora vale il predefinito acceso, hooks/usePrefs.jsx). Ora
// l'apertura aspetta le preferenze, come aspetta il punto di ripresa.
test("con l'autoplay spento il video resta fermo", async ({ page, request }) => {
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

// Issue #40: un video che yt-dlp non sa estrarre (inesistente, privato,
// rimosso) faceva rispondere /api/mux 500 con l'eccezione Python, e il
// player restava fermo sul tasto play. Ora il motivo si vede sopra il video.
test("video non disponibile: il player mostra il motivo", async ({ page }) => {
  await page.goto("/watch?v=nonEsisteXX");
  const errore = page.locator(".player-errore");
  await expect(errore).toBeVisible({ timeout: 15_000 });
  await expect(errore).toContainText("non disponibile");
  await expect(page.locator(".player-big-play")).toHaveCount(0);
});

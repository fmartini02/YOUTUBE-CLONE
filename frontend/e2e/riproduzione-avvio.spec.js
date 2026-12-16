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

// Issue #28: nell'APK, con l'autoplay spento, toccare ▶ faceva partire il video
// e lo rimetteva in pausa dopo ~110 ms, fermo a 0:00. Tocco vero (protocollo
// di Chromium, come un dito) sul pulsante grande: il video deve restare in
// riproduzione e la posizione avanzare. /api/mux ritardato di 3 s come
// l'estrazione yt-dlp del server vero (secondi sul Raspberry): il ▶ compariva
// subito, e il tocco arrivava prima che il flusso fosse aperto.
// test.fail: bug noto, il play() sul <video> ancora senza sorgente viene
// annullato dal load() dell'apertura, che è senza autoplay.
test.fail("con l'autoplay spento, un tocco su ▶ fa partire il video", async ({ page, request }) => {
  await request.patch("/api/prefs", { data: { autoplay: false } });
  await page.route("**/api/mux/**", async route => {
    await new Promise(r => setTimeout(r, 3000));
    await route.continue();
  });
  try {
    await page.goto("/watch?v=provaH264xx");
    const play = page.locator(".player-big-play");
    await play.waitFor({ timeout: 15_000 });
    await page.waitForTimeout(800);
    await play.tap();
    await page.waitForTimeout(6000);
    const { paused, t } = await page.evaluate(() => ({ paused: document.querySelector("video").paused, t: document.querySelector("video").currentTime }));
    expect.soft(paused, "dopo il tocco su ▶ il video è tornato in pausa").toBe(false);
    expect(t, "dopo il tocco su ▶ la posizione non avanza").toBeGreaterThan(1);
  } finally {
    await request.patch("/api/prefs", { data: { autoplay: true } });
  }
});

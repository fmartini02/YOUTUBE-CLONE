// Commenti pigri (issue #26): senza account Google /api/comments è
// un'estrazione yt-dlp completa più le pagine dei commenti. Non deve partire
// all'apertura del video, in concorrenza col flusso che ne decide l'avvio, ma
// quando la sezione sta per comparire e il video è partito.
import { test, expect } from "@playwright/test";

test("i commenti aspettano l'avvio del video", async ({ page }) => {
  const richieste = [];
  page.on("request", r => { if (r.url().includes("/api/comments")) richieste.push(Date.now()); });
  // /api/mux lento come l'estrazione sul Raspberry: il video parte dopo ~3 s.
  await page.route("**/api/mux/**", async route => {
    await new Promise(r => setTimeout(r, 3000));
    await route.continue();
  });
  await page.goto("/watch?v=provaH264xx");
  await page.locator(".video-comments").waitFor({ state: "attached", timeout: 15_000 });
  await page.waitForTimeout(1500);
  expect(richieste, "commenti chiesti prima che il video partisse").toHaveLength(0);
  await page.waitForFunction(() => document.querySelector("video")?.currentTime > 0.2, null, { timeout: 15_000 });
  await page.locator(".video-comments").scrollIntoViewIfNeeded();
  await expect.poll(() => richieste.length, { message: "commenti mai chiesti a video partito", timeout: 5000 }).toBeGreaterThan(0);
});

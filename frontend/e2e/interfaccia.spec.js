// Interfaccia del player sul telefono (issue #29 e #30): poster, widget in
// orizzontale. Non misurano la riproduzione, solo quello che si vede.
import { test, expect } from "@playwright/test";

// Apre la home e poi il video come farebbe un tocco su una scheda (History
// API, vedi App/useAppNavigation.js): così "indietro" resta nell'app e il
// video passa nel widget invece di chiudersi.
async function apriDallaHome(page, id) {
  await page.goto("/");
  await page.evaluate(v => {
    history.pushState({}, "", `/watch?v=${v}`);
    dispatchEvent(new PopStateEvent("popstate"));
  }, id);
  await page.locator("video").waitFor({ timeout: 15_000 });
}

// #30: senza `poster` la WebView di Android mostra il suo poster grigio
// predefinito. Prima della partenza la miniatura del video, dopo trasparente.
test("il <video> ha sempre un poster", async ({ page }) => {
  await page.goto("/watch?v=provaH264xx");
  const poster = () => page.evaluate(() => document.querySelector("video").getAttribute("poster") || "");
  await page.locator("video").waitFor({ timeout: 15_000 });
  expect(await poster(), "poster prima della partenza").toContain("/api/img");
  await page.waitForFunction(() => document.querySelector("video").currentTime > 0.5, null, { timeout: 20_000 });
  expect(await poster(), "poster a video partito").toMatch(/^data:image/);
});

// #30: in orizzontale il widget occupava metà schermo (400px su ~914).
test.describe("telefono in orizzontale", () => {
  test.use({ viewport: { width: 914, height: 411 } });
  test("il widget non supera un terzo della larghezza", async ({ page }) => {
    await apriDallaHome(page, "provaH264xx");
    await page.goBack();
    await page.locator('.video-page[data-mode="mini"] .player-wrap').waitFor({ timeout: 10_000 });
    const box = await page.locator(".video-page .player-wrap").boundingBox();
    expect(box.width, "larghezza del widget").toBeLessThanOrEqual(914 * 0.33);
  });
});

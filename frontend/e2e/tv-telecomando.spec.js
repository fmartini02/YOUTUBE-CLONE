// Modalità TV (src/tv/): solo tastiera, come un telecomando — frecce, OK
// (Invio) e Indietro (Esc). Schermo da TV, niente tocco. Controlla anche che
// fuori dalla modalità TV le scorciatoie del player restino quelle di sempre.
import { test, expect } from "@playwright/test";

test.use({ viewport: { width: 1280, height: 720 }, isMobile: false, hasTouch: false });

const VIDEO = "/watch?v=provaH264xx";
const fuoco = (page) => page.evaluate(() => {
  const el = document.activeElement;
  return el === document.body ? "body" : el.className || el.tagName;
});
const video = (page) => page.evaluate(() => { const v = document.querySelector("video"); return { t: v.currentTime, fermo: v.paused, volume: v.volume }; });

async function apriInModalitaTv(page, url) {
  await page.addInitScript(() => localStorage.setItem("ytproxy-modalita-tv", "si"));
  await page.goto(url);
  await expect(page.locator("html")).toHaveClass(/\btv\b/);
}

test("player col telecomando: fuoco, OK, salti, barra, menu, Indietro", async ({ page }) => {
  await apriInModalitaTv(page, VIDEO);
  await page.waitForFunction(() => { const v = document.querySelector("video"); return v && !v.paused && v.currentTime > 1; }, null, { timeout: 20_000 });
  await page.keyboard.press("ArrowDown");          // niente col fuoco: va al player
  expect(await fuoco(page)).toContain("player-wrap");
  await page.keyboard.press("Enter");              // OK = pausa
  await expect.poll(async () => (await video(page)).fermo).toBe(true);
  const prima = (await video(page)).t;
  await page.keyboard.press("ArrowRight");         // → = salto avanti, il fuoco resta sul player
  await expect.poll(async () => (await video(page)).t).toBeGreaterThan(prima + 5);
  expect(await fuoco(page)).toContain("player-wrap");
  await page.keyboard.press("ArrowDown");          // ↓ = nella barra, sul play/pausa
  expect(await page.evaluate(() => document.activeElement.matches(".player-buttons .player-btn:first-child"))).toBe(true);
  for (let i = 0; i < 12 && !(await fuoco(page)).includes("player-settings-btn"); i++) await page.keyboard.press("ArrowRight");
  expect(await fuoco(page)).toContain("player-settings-btn");
  await page.keyboard.press("Enter");              // apre il menu impostazioni
  await expect(page.locator(".player-settings-menu")).toBeVisible();
  await page.keyboard.press("ArrowDown");          // il fuoco entra nel menu
  expect(await page.evaluate(() => !!document.activeElement.closest(".player-settings-menu"))).toBe(true);
  await page.keyboard.press("Escape");             // Indietro chiude il menu, non la pagina
  await expect(page.locator(".player-settings-menu")).toHaveCount(0);
  await expect(page).toHaveURL(/\/watch/);
  await page.keyboard.press("ArrowUp");            // dalla barra ↑ torna al player
  expect(await fuoco(page)).toContain("player-wrap");
  await page.keyboard.press("Enter");              // OK = riparte
  await expect.poll(async () => (await video(page)).fermo).toBe(false);
});

test("Impostazioni col telecomando: si scende fino alla modalità TV e la si spegne", async ({ page }) => {
  await apriInModalitaTv(page, "/settings");
  const interruttore = page.getByRole("switch", { name: "Modalità TV" });
  await expect(interruttore).toHaveAttribute("aria-checked", "true");
  for (let i = 0; i < 40 && !(await interruttore.evaluate((el) => el === document.activeElement)); i++) {
    await page.keyboard.press("ArrowDown");
  }
  await expect(interruttore).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("html")).not.toHaveClass(/\btv\b/);
  // Spenta su un browser che non è una TV = come il rilevamento automatico: la scelta si toglie.
  expect(await page.evaluate(() => localStorage.getItem("ytproxy-modalita-tv"))).toBeNull();
});

test("fuori dalla modalità TV le frecce restano le scorciatoie del player", async ({ page }) => {
  await page.goto(VIDEO);
  await page.waitForFunction(() => { const v = document.querySelector("video"); return v && !v.paused && v.currentTime > 1; }, null, { timeout: 20_000 });
  await expect(page.locator("html")).not.toHaveClass(/\btv\b/);
  const prima = await video(page);
  await page.keyboard.press("ArrowDown");          // ↓ = volume giù, il fuoco non si sposta
  await expect.poll(async () => (await video(page)).volume).toBeLessThan(prima.volume);
  expect(await fuoco(page)).toBe("body");
  await page.keyboard.press("ArrowRight");         // → = salto avanti
  await expect.poll(async () => (await video(page)).t).toBeGreaterThan(prima.t + 5);
});

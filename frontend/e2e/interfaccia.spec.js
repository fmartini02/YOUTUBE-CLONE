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

// Un dito vero (protocollo di Chromium, come in comandi.js): da (x, y) si
// sposta di `dy` in `passi` movimenti e si alza. dy = 0 è un tocco.
async function dito(page, x, y, { dy = 0, passi = 8 } = {}) {
  const cdp = await page.context().newCDPSession(page);
  const punto = yy => [{ x, y: yy, id: 1, radiusX: 4, radiusY: 4, force: 1 }];
  await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: punto(y) });
  for (let i = 1; dy && i <= passi; i++) {
    await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: punto(y + (dy * i) / passi) });
    await new Promise(r => setTimeout(r, 16));
  }
  await new Promise(r => setTimeout(r, 40));
  await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
  await cdp.detach();
}

const tempo = page => page.evaluate(() => document.querySelector("video").currentTime);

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

// #29: il tocco che espande il widget arrivava anche al comando che, a pagina
// espansa, sta in quel punto (nell'APK, in basso a destra: il menu
// impostazioni). Contare i click non dipende da dove cadono i comandi.
test.describe("telefono in orizzontale, widget", () => {
  test.use({ viewport: { width: 914, height: 411 } });
  test("il tocco che espande il widget non apre altro", async ({ page }) => {
    await apriDallaHome(page, "provaH264xx");
    await page.goBack();
    const mini = page.locator('.video-page[data-mode="mini"] .player-wrap');
    await mini.waitFor({ timeout: 10_000 });
    const m = await mini.boundingBox();
    // Conta i click arrivati in fondo alla propagazione: quello generato dal
    // tocco finiva sul comando sotto il dito a pagina già espansa.
    await page.evaluate(() => { window.__click = 0; addEventListener("click", () => window.__click++); });
    await dito(page, m.x + m.width / 2, m.y + m.height * 0.7);
    await page.locator('.video-page[data-mode="full"]').waitFor({ state: "attached", timeout: 5000 });
    await page.waitForTimeout(600);
    expect(await page.evaluate(() => window.__click), "click arrivati alla pagina espansa").toBe(0);
  });
});

// #29: col telefono in orizzontale il player riempiva l'altezza visibile; sotto
// deve restare una fascia di pagina da cui scorrere. E uno swipe verticale
// partito sulla barra di avanzamento scorre la pagina, non sposta il video.
test.describe("telefono in orizzontale, pagina", () => {
  test.use({ viewport: { width: 914, height: 411 } });
  test("sotto il player resta una fascia da scorrere", async ({ page }) => {
    await page.goto("/watch?v=provaH264xx");
    const box = await page.locator(".video-page .player-wrap video").boundingBox();
    expect(411 - (box.y + box.height), "spazio libero sotto il player").toBeGreaterThanOrEqual(60);
  });
  test("uno swipe verticale sulla barra non sposta il video", async ({ page }) => {
    await page.goto("/watch?v=provaH264xx");
    await page.waitForFunction(() => document.querySelector("video").currentTime > 1, null, { timeout: 20_000 });
    await page.evaluate(() => document.querySelector("video").pause());
    const prima = await tempo(page);
    const bar = await page.locator(".player-progress").boundingBox();
    await dito(page, bar.x + bar.width * 0.6, bar.y + bar.height / 2, { dy: -150 });
    await page.waitForTimeout(800);
    expect(Math.abs((await tempo(page)) - prima), "il video si è spostato").toBeLessThan(1);
  });
});

// #29: i tasti multimediali (cuffie, Bluetooth) comandano il player.
test("il tasto play/pausa multimediale mette in pausa e fa ripartire", async ({ page }) => {
  await page.goto("/watch?v=provaH264xx");
  await page.waitForFunction(() => document.querySelector("video").currentTime > 1, null, { timeout: 20_000 });
  const fermo = () => page.evaluate(() => document.querySelector("video").paused);
  await page.keyboard.press("MediaPlayPause");
  expect(await fermo(), "dopo il primo tasto").toBe(true);
  await page.keyboard.press("MediaPlayPause");
  await page.waitForTimeout(300);
  expect(await fermo(), "dopo il secondo tasto").toBe(false);
});

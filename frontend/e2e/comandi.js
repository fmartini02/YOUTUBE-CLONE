// comandi.js — i gesti dell'utente sul player, fatti come li farebbe una
// persona: tocchi veri sul touchscreen emulato (protocollo di Chromium, non
// eventi JavaScript finti: passano da pointerdown/up come un dito), tasti,
// menu delle impostazioni.

const LATI = { sinistra: 0.15, centro: 0.5, destra: 0.85 };

// Un tocco (o una pressione lunga, con `durataMs`) nel punto (x, y) della
// pagina. Una sessione del protocollo per pagina, riusata: aprirne una a ogni
// tocco aggiungeva decine di ms fra un tocco e l'altro, abbastanza da far
// uscire una serie di tocchi dalla finestra del doppio tocco (300 ms).
async function toccaIn(page, x, y, durataMs = 40) {
  page.__cdp ||= await page.context().newCDPSession(page);
  const punto = [{ x, y, id: 1, radiusX: 4, radiusY: 4, force: 1 }];
  await page.__cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: punto });
  await new Promise(r => setTimeout(r, durataMs));
  await page.__cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
}

// `n` tocchi sul lato del video, a `intervalloMs` uno dall'altro (fra la fine
// di uno e l'inizio del successivo; un array per pause diverse fra un tocco e
// l'altro): 2 = doppio tocco, 4 = +30 s a destra. Misurato: con 150 ms il dito
// si alza ogni ~220 ms, il ritmo di un doppio tocco vero.
export async function tocchi(page, lato, n = 1, { intervalloMs = 150, durataMs = 40 } = {}) {
  const box = await page.locator(".player-touch-layer").boundingBox();
  for (let i = 0; i < n; i++) {
    const pausa = Array.isArray(intervalloMs) ? intervalloMs[i - 1] : intervalloMs;
    if (i) await new Promise(r => setTimeout(r, pausa));
    await toccaIn(page, box.x + box.width * LATI[lato], box.y + box.height / 2, durataMs);
  }
}

// Tocco sulla barra di avanzamento a una frazione della sua lunghezza. A
// comandi nascosti la barra non riceve tocchi: prima un tocco singolo li
// mostra (solo mostrarli, la pausa scatta se erano già visibili). A sinistra
// e non al centro: al centro c'è, dopo un salto SponsorBlock, l'avviso
// "Sponsor saltato" che si prende il tocco (bug provato a parte, in
// riproduzione-sponsor.spec.js).
export async function toccaBarra(page, frazione) {
  if (await page.locator(".player-wrap.hide-controls").count()) {
    await tocchi(page, "sinistra");
    await page.waitForTimeout(450);
  }
  const box = await page.locator(".player-progress").boundingBox();
  await toccaIn(page, box.x + box.width * frazione, box.y + box.height / 2, 60);
}

// Percorso nel menu impostazioni, per testi: ["Riproduzione veloce", "2x"],
// ["360p"]. `dispatchEvent` invece di un tocco: il bottone sta nella barra
// dei comandi, che si nasconde da sola, e un tocco su un comando nascosto
// finirebbe sul video (pausa o salto, non quello che si vuole provare qui).
// Solo le voci cliccabili, per inizio del testo: "1.5x" è anche un'etichetta
// del cursore della velocità, e "2x" non deve prendere "2.25x".
export async function impostazione(page, percorso) {
  await page.locator(".player-settings-btn").dispatchEvent("click");
  for (const voce of percorso) {
    const inizio = new RegExp("^\\s*" + voce.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
    await page.locator(".player-settings-menu").locator(".player-settings-item, .player-speed-preset")
      .filter({ hasText: inizio }).first().dispatchEvent("click", {}, { timeout: 5000 });
  }
  if (await page.locator(".player-settings-backdrop").count()) {
    await page.locator(".player-settings-backdrop").dispatchEvent("click");
  }
}

// Posizione del player e stato del <video>, letti dalla pagina.
export async function stato(page) {
  return page.evaluate(() => {
    const v = document.querySelector("video");
    return { t: v.currentTime, ora: performance.now(), paused: v.paused, ended: v.ended, rate: v.playbackRate };
  });
}

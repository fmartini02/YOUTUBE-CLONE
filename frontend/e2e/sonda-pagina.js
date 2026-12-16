// sonda-pagina.js — iniettato da Playwright (addInitScript) PRIMA dell'app:
// osserva il <video> del player come lo vedrebbe e sentirebbe una persona,
// senza toccare il codice del player. Riempie `window.__sonda`:
//
//   frame: [istante di visualizzazione (ms, performance.now), tempo del
//           video mostrato (mediaTime), 1 se è un lampo bianco, velocità]
//   bip:   [istante in cui il bip esce dall'uscita audio (ms, performance.now)]
//   tocchi: [istante di ogni pointerup da dito (ms)] — per controllare che i
//           gesti del test abbiano davvero il ritmo voluto
//
// Entrambi gli istanti sono quelli dell'USCITA (expectedDisplayTime per il
// video, getOutputTimestamp per l'audio): la differenza fra un lampo e il suo
// bip è la desincronia che si percepirebbe davanti allo schermo.
(() => {
  const S = (window.__sonda = { frame: [], bip: [], tocchi: [], audioPronto: false, errori: [] });
  addEventListener("pointerup", e => { if (e.pointerType === "touch") S.tocchi.push(e.timeStamp); }, true);

  // Ogni fotogramma presentato: luminanza media di una miniatura 8×8.
  function attaccaFotogrammi(video) {
    const tela = document.createElement("canvas");
    tela.width = tela.height = 8;
    const g = tela.getContext("2d", { willReadFrequently: true });
    const suFrame = (ora, meta) => {
      try {
        g.drawImage(video, 0, 0, 8, 8);
        const d = g.getImageData(0, 0, 8, 8).data;
        let somma = 0;
        for (let i = 0; i < d.length; i += 4) somma += d[i];
        S.frame.push([meta.expectedDisplayTime || ora, meta.mediaTime, somma / 64 > 128 ? 1 : 0, video.playbackRate]);
      } catch (e) { S.errori.push(String(e)); }
      video.requestVideoFrameCallback(suFrame);
    };
    video.requestVideoFrameCallback(suFrame);
  }

  // L'audio del <video> passa da un AudioWorklet che segnala l'inizio di
  // ogni bip (RMS sopra soglia su un blocco da 128 campioni, ~2.7 ms) e poi
  // prosegue verso l'uscita: il player continua a suonare normalmente.
  const RIVELATORE = `class Bip extends AudioWorkletProcessor {
    constructor() { super(); this.su = false; }
    process(ingressi) {
      const c = ingressi[0][0];
      if (c) {
        let s = 0; for (const x of c) s += x * x;
        const su = Math.sqrt(s / c.length) > 0.05;
        if (su && !this.su) this.port.postMessage(currentFrame / sampleRate);
        this.su = su;
      }
      return true;
    }
  }
  registerProcessor("bip", Bip);`;

  async function attaccaAudio(video) {
    const ctx = new AudioContext();
    await ctx.audioWorklet.addModule(URL.createObjectURL(new Blob([RIVELATORE], { type: "text/javascript" })));
    const sorgente = ctx.createMediaElementSource(video);
    const nodo = new AudioWorkletNode(ctx, "bip");
    sorgente.connect(nodo);
    sorgente.connect(ctx.destination);
    nodo.port.onmessage = e => {
      const ts = ctx.getOutputTimestamp();
      S.bip.push(ts.performanceTime + (e.data - ts.contextTime) * 1000);
    };
    await ctx.resume();
    S.audioPronto = true;
  }

  // Il <video> del player nasce con la pagina video: lo si aggancia appena
  // compare (una volta sola: lo stesso elemento resta per tutti i flussi).
  function osserva() {
    const video = document.querySelector("video");
    if (!video || video.__sondato) return;
    video.__sondato = true;
    attaccaFotogrammi(video);
    attaccaAudio(video).catch(e => S.errori.push("audio: " + e));
  }
  new MutationObserver(osserva).observe(document, { childList: true, subtree: true });
})();

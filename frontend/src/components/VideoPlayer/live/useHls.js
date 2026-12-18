// useHls.js — collega una diretta (playlist HLS di /api/live, vedi
// server/dirette/) al <video> con hls.js.
//
// hls.js arriva con un import dinamico: è un pacchetto a parte che scarica
// solo chi apre una diretta, il percorso dei video normali (MSE su /api/mux)
// non lo carica nemmeno. Serve anche nell'APK: la WebView di Android non
// legge l'HLS da sola. Dove invece hls.js non c'è ma l'HLS sì (Safari su
// iPhone, senza MediaSource) si usa il lettore nativo.
import { useEffect, useRef } from "react";

// Errori gravi di fila prima di arrendersi; il contatore si azzera a ogni
// segmento arrivato, quindi conta solo un problema che non passa.
const MAX_RECUPERI = 5;

// Indice della qualità più alta non oltre `quality` (es. "720"); -1 = nessun
// tetto ("best"). Le qualità di hls.js sono in ordine di bitrate crescente.
function tettoQualita(levels, quality) {
  const max = Number(quality);
  if (!max || !levels?.length) return -1;
  let scelto = 0;
  levels.forEach((l, i) => { if (l.height && l.height <= max) scelto = i; });
  return scelto;
}

// Errore grave di hls.js: rete → riprova (la playlist si ricarica da capo se
// era lei a mancare), media → recupero del decoder, il resto → fine. Un 404
// sulla playlist master vuol dire che la diretta non c'è più (il server
// risponde così quando yt-dlp non la dà più come `is_live`).
function gestisciErrore(Hls, hls, d, stato) {
  if (!d.fatal) return;
  const master = d.details === Hls.ErrorDetails.MANIFEST_LOAD_ERROR;
  if (master && d.response?.code === 404) { stato.onFine("terminata"); return; }
  if (++stato.recuperi > MAX_RECUPERI) { stato.onFine("errore"); return; }
  if (d.type === Hls.ErrorTypes.MEDIA_ERROR) { hls.recoverMediaError(); return; }
  if (d.type !== Hls.ErrorTypes.NETWORK_ERROR) { stato.onFine("errore"); return; }
  setTimeout(() => {
    if (stato.chiuso) return;
    if (master) hls.loadSource(stato.url); else hls.startLoad();
  }, 1000 * stato.recuperi);
}

// Crea hls.js sul <video>; torna la funzione che lo distrugge.
function avvia(Hls, video, stato, hlsRef) {
  const hls = new Hls({
    // 3 segmenti (15 s) dietro al bordo della diretta, come il player di
    // YouTube: abbastanza margine da non fermarsi a ogni segmento lento.
    liveSyncDurationCount: 3,
    backBufferLength: 90,
  });
  hlsRef.current = hls;
  hls.on(Hls.Events.MANIFEST_PARSED, (_, d) => {
    hls.autoLevelCapping = tettoQualita(d.levels, stato.quality);
    if (stato.autoplay) video.play().catch(() => stato.onAutoplayFallito?.());
  });
  hls.on(Hls.Events.FRAG_LOADED, () => { stato.recuperi = 0; });
  hls.on(Hls.Events.ERROR, (_, d) => gestisciErrore(Hls, hls, d, stato));
  hls.loadSource(stato.url);
  hls.attachMedia(video);
}

/**
 * Riproduce `url` (master HLS) in `videoRef`. `opt`: `quality` (tetto, si
 * può cambiare a diretta in corso), `autoplay`, `onFine(motivo)` quando non
 * c'è più niente da fare ("terminata", "errore", "non-supportato"),
 * `onAutoplayFallito`. Torna il ref all'istanza hls.js (null col lettore
 * nativo), che serve per tornare al bordo della diretta.
 */
export function useHls(videoRef, url, opt) {
  const hlsRef = useRef(null);
  const optRef = useRef(opt);
  optRef.current = opt;

  useEffect(() => {
    const video = videoRef.current;
    if (!video || !url) return undefined;
    const stato = { url, recuperi: 0, chiuso: false, ...optRef.current };
    if (!window.MediaSource && video.canPlayType("application/vnd.apple.mpegurl")) {
      video.src = url;
      if (stato.autoplay) video.play().catch(() => stato.onAutoplayFallito?.());
      return () => { video.removeAttribute("src"); video.load(); };
    }
    import("hls.js").then(({ default: Hls }) => {
      if (stato.chiuso) return;
      if (Hls.isSupported()) avvia(Hls, video, stato, hlsRef);
      else stato.onFine?.("non-supportato");
    }).catch(() => { if (!stato.chiuso) stato.onFine?.("errore"); });
    return () => { stato.chiuso = true; hlsRef.current?.destroy(); hlsRef.current = null; };
  }, [videoRef, url]);

  useEffect(() => {
    const hls = hlsRef.current;
    if (hls?.levels?.length) hls.autoLevelCapping = tettoQualita(hls.levels, opt.quality);
  }, [opt.quality]);

  return hlsRef;
}

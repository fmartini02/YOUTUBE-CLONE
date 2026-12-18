import { useState, useEffect } from "react";
import { api } from "../../api";

function saveToHistory(videoId, data) {
  // channel_id e durata servono alla pagina Cronologia: il nome del canale lì
  // è un link, e la durata sta sulla copertina come nelle altre card.
  api.addHistory({
    id: videoId, title: data.title, channel: data.channel,
    channel_id: data.channel_id, duration: data.duration, thumbnail: data.thumbnail,
  }).catch(() => {});
}

// Un video aperto e lasciato fermo (a 0:00) non è un video guardato: finiva
// in Cronologia come «Guardato 1 minuto fa» (issue #37). Si registra solo
// dopo SOGLIA_CRONOLOGIA_S secondi in cui il <video> è avanzato davvero —
// controllato una volta al secondo, così pause e caricamenti non contano.
const SOGLIA_CRONOLOGIA_S = 5;

function registraDopoVisione(videoId, data) {
  let visti = 0, ultimo = null;
  const timer = setInterval(() => {
    const v = document.querySelector("video");
    const t = v && !v.paused ? v.currentTime : null;
    if (t != null && ultimo != null && t > ultimo) visti += 1;
    ultimo = t;
    if (visti < SOGLIA_CRONOLOGIA_S) return;
    clearInterval(timer);
    saveToHistory(videoId, data);
  }, 1000);
  return () => clearInterval(timer);
}

/**
 * Metadati del video (/api/watch). Non blocca il player: l'URL del flusso
 * (/api/mux) si costruisce subito da videoId+quality, senza bisogno di
 * sapere nient'altro. Prima erano in serie e il video restava fermo per il
 * tempo di entrambe le richieste sommate.
 *
 * Non dipende da `quality`: nessuno di questi campi cambia con la qualità, e
 * rifare l'estrazione ad ogni cambio azzererebbe `info` — cioè la durata,
 * cioè la barra di avanzamento — per il tempo della richiesta.
 */
export function useVideoInfo(videoId, addToast) {
  const [info, setInfo] = useState(null);

  useEffect(() => {
    if (!videoId) return;
    setInfo(null);
    let smetti = () => {}, annullato = false;
    api.watch(videoId).then(data => {
      if (annullato) return;
      setInfo(data);
      smetti = registraDopoVisione(videoId, data);
    }).catch(() => addToast("Errore nel caricamento dei dettagli del video"));
    return () => { annullato = true; smetti(); };
  }, [videoId]); // eslint-disable-line react-hooks/exhaustive-deps

  return info;
}

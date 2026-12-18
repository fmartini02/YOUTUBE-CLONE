import { formatCompact, formatDuration, formatViews, formatDate } from "../api";

/**
 * L'etichetta sulla miniatura di una scheda video: la durata, oppure LIVE
 * (rossa) per una diretta in corso e IN PROGRAMMA per una diretta o prima
 * visione programmata. `live_status` arriva dal server con le voci della
 * ricerca e dei canali (vedi server/auth/mapping.py). `className` è quella
 * della durata nella scheda che la usa (`duration`, `search-duration`...).
 */
export function DurataOLive({ video, className = "duration" }) {
  if (video.live_status === "is_live") return <span className={`${className} live`}>LIVE</span>;
  if (video.live_status === "is_upcoming") return <span className={className}>IN PROGRAMMA</span>;
  return video.duration ? <span className={className}>{formatDuration(video.duration)}</span> : null;
}

/**
 * La riga delle statistiche: "1,2 Mila spettatori" per una diretta,
 * altrimenti visualizzazioni • data. Il separatore solo se c'è davvero
 * qualcosa da separare: YouTube non dà le visualizzazioni per i video
 * appena usciti, e senza questo la riga cominciava con un "• " orfano.
 * `data_approssimata` (liste di yt-dlp): la data torna in forma relativa.
 */
export function rigaStatistiche(video) {
  if (video.live_status === "is_live") {
    return video.concurrent_view_count ? `${formatCompact(video.concurrent_view_count)} spettatori` : "In diretta";
  }
  return [formatViews(video.views), formatDate(video.published, video.data_approssimata)].filter(Boolean).join(" • ");
}

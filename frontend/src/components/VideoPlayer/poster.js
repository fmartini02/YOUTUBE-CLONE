import { proxyImg } from "../../api/img";

// GIF 1×1 trasparente: un `poster` vuoto non basta, senza attributo la
// WebView di Android disegna il suo poster predefinito (sfondo grigio con un
// grande ovale nero e un triangolo) a ogni caricamento.
const TRASPARENTE = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7";

/**
 * Il `poster` del <video> (issue #30): la miniatura del video, via /api/img,
 * finché il video non ha mostrato il primo fotogramma; dopo, l'immagine
 * trasparente. Ogni salto fuori dal buffer riapre il flusso e il <video>
 * torna per un attimo senza dati: con la miniatura come poster fisso
 * lampeggerebbe a ogni salto, così resta il fondo nero del player.
 */
export function posterVideo(videoId, giaPartito) {
  if (giaPartito || !videoId) return TRASPARENTE;
  return proxyImg(`https://i.ytimg.com/vi/${videoId}/hqdefault.jpg`);
}

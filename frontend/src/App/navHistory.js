import { pageToUrl } from "./routing";
import { WATCH_LATER_ID } from "../api";

/**
 * Regole della cronologia con il mini-player (widget).
 *
 * Il video non è una pagina come le altre ma uno "strato" sopra di esse, come
 * nell'app di YouTube: tornando Indietro da un video si torna alla schermata da
 * cui lo si era aperto, e il video continua nel widget. Per ottenerlo senza
 * saltare voci a posteriori (fragile: profondità 0, widget chiuso, render
 * intermedi con il video sbagliato) vale un invariante:
 *
 *   nella cronologia c'è AL MASSIMO UNA voce video, e sempre in cima.
 *
 * Lo mantengono le regole qui sotto: da un video si sostituisce sempre la voce
 * (verso un altro video o verso una pagina qualsiasi, che manda il video nel
 * widget), mentre da una pagina normale si aggiunge. Così sotto la cima non
 * esistono mai voci video "vecchie" da saltare. Le voci create dalle versioni
 * precedenti dell'app (senza `sotto`) si comportano come allora.
 *
 * `sotto` è l'URL della schermata che sta sotto la voce video: se dal video si
 * va proprio lì (tipico: "Home" nella barra laterale) si torna indietro invece
 * di sostituire, altrimenti la cronologia diventerebbe [home, home] e il primo
 * Indietro dalla home ricaricherebbe la home stessa. Confronto sugli URL e non
 * sui parametri: quelli del canale contengono `channelName`, che nell'URL non
 * c'è, quindi la stessa pagina risulterebbe diversa.
 *
 * Voci principali del menu laterale (issue #31): passare dall'una all'altra
 * non deve accumulare voci, altrimenti Indietro ripercorre tutto il giro del
 * menu (Home → Guarda più tardi → Cronologia...) invece di chiudere l'app.
 * Come per il video: da una voce principale diversa dalla home verso un'altra
 * voce principale si sostituisce, e verso quella che sta sotto (di solito la
 * home) si torna indietro. La cronologia resta [home, voce]: Indietro porta
 * alla home, e dalla home (profondità 0) l'app si chiude.
 *
 * `sotto` vale per tutte le voci: una voce aggiunta ha sotto quella da cui si
 * è partiti, una sostituita eredita il `sotto` della voce che rimpiazza.
 */

const PRINCIPALI = new Set(["/", "/subscriptions", "/history", "/settings", pageToUrl("playlist", { listId: WATCH_LATER_ID })]);

/** Vero se l'URL è una voce principale del menu diversa dalla home. */
function principaleNonHome(url) {
  return url !== "/" && PRINCIPALI.has(url);
}

/** Parametri della pagina video: `listId` solo se c'è, così l'URL resta /watch?v=… fuori da una playlist. */
export function paramsVideo(videoId, listId) {
  return listId ? { videoId, listId } : { videoId };
}

/** "push" | "replace" | "back": cosa fare della cronologia andando da `corrente` (history.state) a `to`. */
export function operazioneCronologia(corrente, to, params) {
  const url = pageToUrl(to, params);
  const daVideo = corrente?.page === "video";
  const traPrincipali = !!corrente?.page && PRINCIPALI.has(url) && principaleNonHome(pageToUrl(corrente.page, corrente.params));
  if (!daVideo && !traPrincipali) return "push";
  if (to !== "video" && corrente.sotto && corrente.sotto === url) return "back";
  return "replace";
}

/** La schermata sotto la nuova voce: quella lasciata se si aggiunge, la stessa di prima se si sostituisce. */
export function sottoPer(corrente, op) {
  if (op !== "push") return corrente?.sotto;
  return corrente?.page ? pageToUrl(corrente.page, corrente.params) : undefined;
}

/**
 * Stato di navigazione dopo essere arrivati su `page` (con navigate o col
 * tasto Indietro/Avanti). Pagina, parametri e video del widget cambiano in un
 * solo colpo: se il widget si aggiornasse in un secondo momento, VideoPage
 * riceverebbe per un render il video sbagliato — il player si azzererebbe e
 * partirebbero /api/watch e /api/mux proprio mentre si vuole il contrario.
 *
 * Il widget tiene l'ultimo video aperto. Fa eccezione il cast: se quel video
 * sta girando sulla TV, uscendo dalla pagina non resta nessun widget (il
 * player locale non c'è, al suo posto c'è il telecomando) — come prima di
 * questa funzione, quando uscire dalla pagina video la smontava sempre.
 *
 * `lista` è la playlist in cui si sta guardando il video del widget (il
 * `&list=` dell'URL): segue il widget, non la pagina, perché tornando
 * Indietro il video continua nel widget e deve poter passare al successivo
 * anche lì.
 */
export function prossimoStato(prec, page, params, castingVideoId) {
  let widget = prec.widget;
  let lista = prec.lista || null;
  if (page === "video") { widget = params.videoId || null; lista = params.listId || null; }
  else if (prec.page === "video" && castingVideoId && castingVideoId === widget) widget = null;
  return { page, params, widget, lista };
}

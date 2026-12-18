// spaziale.js — navigazione spaziale: dato l'elemento col fuoco e una
// freccia, l'elemento più vicino in quella direzione.
//
// Implementazione propria e piccola invece di una libreria: le pagine sono
// già fatte di griglie e liste semplici, e una libreria vorrebbe ogni
// componente registrato a mano. Qui si guarda il DOM com'è.

const FOCUSABILI = [
  "a[href]", "button:not([disabled])", "input:not([type=hidden]):not([disabled])", "select", "textarea",
  "[tabindex]:not([tabindex='-1'])", "[role=button]", "[role=switch]", "[role=slider]",
  // div con onClick: le schede, la sidebar, le voci del menu del player...
  ".logo", ".sidebar-item", ".video-card", ".search-card", ".related-item", ".history-row",
  ".playlist-panel-item", ".player-settings-item", ".desc-card", ".player-wrap",
].join(",");
// Una scheda si raggiunge intera (OK la apre): nome del canale e menu ⋮ che
// ha dentro resterebbero in mezzo a ogni spostamento nella griglia.
const SCHEDE = ".video-card,.search-card,.related-item,.history-row,.playlist-panel-item";

const DIREZIONI = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };
export const eFreccia = (tasto) => tasto in DIREZIONI;

/**
 * Dove si può andare: dentro il menu impostazioni del player se è aperto,
 * dentro la barra del player se il fuoco è lì, altrimenti la pagina intera
 * tranne i comandi interni del player (si raggiunge il player intero, e con
 * ↓ si entra nella sua barra) e delle schede.
 */
export function candidati(da) {
  const ambito = document.querySelector(".player-settings-menu") || da?.closest?.(".player-bar");
  return [...(ambito || document).querySelectorAll(FOCUSABILI)].filter((el) => {
    if (el === da || el.matches(".player-progress")) return false;   // sul player i salti sono ←/→
    if (!ambito && el.parentElement?.closest(`.player-wrap,${SCHEDE}`)) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== "hidden";
  });
}

// Distanza fra due intervalli su un asse (0 se si sovrappongono).
const scarto = (a1, a2, b1, b2) => Math.max(0, b1 - a2, a1 - b2);

/**
 * L'elemento più vicino a `da` nella direzione della freccia, o null.
 * ←/→: solo sulla stessa riga (elementi che si sovrappongono in verticale),
 * anche se lontana: nella barra del player → va al pulsante dopo, in una
 * griglia alla scheda accanto, e al bordo ci si ferma invece di finire
 * nell'intestazione. ↑/↓: conta soprattutto quanto si scende, con
 * un peso leggero per lo scarto di lato: nelle Impostazioni (etichette a
 * sinistra, comandi a destra) ↓ passa per i comandi uno a uno invece di
 * saltare in fondo alla colonna di sinistra.
 */
export function prossimo(da, tasto) {
  const [dx, dy] = DIREZIONI[tasto];
  const a = da.getBoundingClientRect();
  let migliore = null, minimo = Infinity;
  for (const el of candidati(da)) {
    const b = el.getBoundingClientRect();
    const avanti = dx ? ((b.left + b.right) - (a.left + a.right)) * dx / 2 : ((b.top + b.bottom) - (a.top + a.bottom)) * dy / 2;
    if (avanti <= 1) continue;
    const lato = dx ? scarto(a.top, a.bottom, b.top, b.bottom) : scarto(a.left, a.right, b.left, b.right);
    if (dx && lato > 0) continue;
    const punteggio = avanti + (lato > 0 ? 100 + lato / 2 : 0);
    if (punteggio < minimo) { minimo = punteggio; migliore = el; }
  }
  return migliore;
}

// Il primo elemento quando niente ha il fuoco: il player se c'è, se no la
// prima scheda, se no l'elemento più in alto della pagina (non dell'intestazione).
export function primo() {
  const tutti = candidati(null);
  const pagina = tutti.filter((el) => el.closest(".main-content"))
    .sort((x, y) => x.getBoundingClientRect().top - y.getBoundingClientRect().top);
  return tutti.find((el) => el.matches(".main-content .player-wrap")) || pagina.find((el) => el.matches(SCHEDE))
    || pagina[0] || tutti[0] || null;
}

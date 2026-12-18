// tasti.js — i tasti del telecomando in modalità TV: frecce, OK, Indietro.
//
// Ascolta in fase di CATTURA sul document, quindi prima delle scorciatoie
// del player (VideoPlayer/index.jsx, in fase di bolla sul document): quando
// gestisce un tasto lo ferma, e il player non lo vede. Fuori dalla modalità
// TV non è installato, e le scorciatoie da tastiera restano quelle di sempre.
import { eFreccia, prossimo, primo, candidati } from "./spaziale";
import { comandaPlayer, eIndietro, indietro, metti, mostraComandi } from "./azioni";

/** Il gestore keydown della modalità TV (vedi useModalitaTv). */
export function gestisciTasto(e) {
  if (!e.isTrusted || e.ctrlKey || e.metaKey || e.altKey) return;
  const el = document.activeElement === document.body ? null : document.activeElement;
  const scrive = !!el && (el.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName));
  const ferma = () => { e.preventDefault(); e.stopPropagation(); };
  if (eIndietro(e)) { if (!(scrive && e.key === "Backspace")) { ferma(); indietro(el, scrive); } return; }
  // Nel testo ←/→ muovono il cursore e OK cerca; sullo slider della velocità ←/→ la cambiano.
  const orizzontale = e.key === "ArrowLeft" || e.key === "ArrowRight";
  if ((scrive && (orizzontale || e.key === "Enter")) || (orizzontale && el?.matches("[role=slider]"))) return;
  if (el?.matches(".player-wrap")) { if (comandaPlayer(e.key, el)) ferma(); return; }
  if (eFreccia(e.key)) { ferma(); vai(el, e.key); return; }
  if (e.key === "Enter" && el) { ferma(); el.click(); }
}

function vai(el, tasto) {
  const menu = document.querySelector(".player-settings-menu");
  const barra = el?.closest(".player-bar");
  if (menu && !menu.contains(el)) { const voce = candidati(null)[0]; if (voce) metti(voce); return; }
  if (barra && tasto === "ArrowUp") { metti(barra.closest(".player-wrap")); return; }
  if (barra) mostraComandi(barra.closest(".player-wrap"));
  const dest = el && document.contains(el) ? prossimo(el, tasto) : primo();
  if (dest) metti(dest);
}

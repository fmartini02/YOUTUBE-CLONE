// azioni.js — cosa fanno i tasti del telecomando (vedi tasti.js): spostare
// il fuoco, comandare il player, tornare indietro.

// Indietro: Esc e Backspace (tastiera, molti telecomandi), XF86Back/GoBack,
// 461 su LG webOS, 10009 su Samsung Tizen.
const INDIETRO = new Set(["Escape", "Backspace", "GoBack", "BrowserBack", "XF86Back"]);
export const eIndietro = (e) => INDIETRO.has(e.key) || e.keyCode === 461 || e.keyCode === 10009;

export function metti(el) {
  if (!el.hasAttribute("tabindex") && !el.matches("a[href],button,input,select,textarea")) el.setAttribute("tabindex", "-1");
  el.focus({ preventScroll: true });
  el.scrollIntoView({ block: "center", inline: "nearest" });
}

// I comandi del player si mostrano come a un movimento del mouse.
export const mostraComandi = (wrap) => wrap?.dispatchEvent(new PointerEvent("pointermove", { pointerType: "mouse", bubbles: true }));

/**
 * Player col fuoco: OK = play/pausa, ←/→ = salto (le scorciatoie del player,
 * dopo le quali il fuoco torna al player), ↓ = nella barra dei comandi,
 * ↑ = mostra i comandi. Torna false per i tasti che non riguardano il player.
 */
export function comandaPlayer(tasto, wrap) {
  const playPausa = wrap.querySelector(".player-buttons .player-btn");
  if (tasto === "Enter") playPausa?.click();
  else if (tasto === "ArrowDown") playPausa?.focus();
  else if (tasto === "ArrowLeft" || tasto === "ArrowRight") {
    document.dispatchEvent(new KeyboardEvent("keydown", { key: tasto, bubbles: true }));
    wrap.focus({ preventScroll: true });
  } else if (tasto !== "ArrowUp") return false;
  mostraComandi(wrap);
  return true;
}

// Indietro: chiude il menu del player → esce dallo schermo intero → torna
// alla pagina precedente (gli ultimi due, e i pannelli, li sa già fare il
// tasto Indietro di Android: vedi App/useBackButton.js). Dalla casella di
// ricerca esce soltanto.
export function indietro(el, scrive) {
  const menu = document.querySelector(".player-settings-backdrop");
  if (scrive) el.blur();
  else if (menu) { menu.click(); document.querySelector(".player-settings-btn")?.focus(); }
  else if (el?.closest(".player-bar")) metti(el.closest(".player-wrap"));
  else window.ytproxyHandleBack?.();
}

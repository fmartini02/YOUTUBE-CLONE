import { getServerBase } from "./base";

// Evento che il banner dei limiti di YouTube (App/useLimiteYouTube.js)
// ascolta: parte da qui perché ogni chiamata al server passa da apiFetch.
export const EVENTO_LIMITE_YOUTUBE = "ytproxy:limite-youtube";
const MOTIVI_LIMITE = ["limite-youtube", "verifica-bot"];

/**
 * Il server risponde 429/503 con {reason, retry_after} quando è YouTube a
 * limitarlo (vedi server/core/errori_youtube.py): lo si annuncia a tutta
 * l'app, così il banner spiega cosa succede qualunque pagina abbia chiesto.
 */
function segnalaLimite(status, testo) {
  if (status !== 429 && status !== 503) return;
  let corpo = null;
  try { corpo = JSON.parse(testo); } catch { return; }
  if (!MOTIVI_LIMITE.includes(corpo?.reason)) return;
  window.dispatchEvent(new CustomEvent(EVENTO_LIMITE_YOUTUBE, { detail: corpo }));
}

export async function apiFetch(path, opts = {}) {
  const res = await fetch(getServerBase() + path, opts);
  if (!res.ok) {
    const err = await res.text().catch(() => "Unknown error");
    segnalaLimite(res.status, err);
    throw new Error(err);
  }
  return res.json();
}

/**
 * apiFetch rilancia il corpo della risposta così com'è, che per FastAPI è
 * {"detail": "..."}: qui serve la sola frase, è quella che finisce nel toast.
 */
export function errorMessage(e, fallback = "") {
  const raw = String(e?.message || e || "");
  try {
    const parsed = JSON.parse(raw);
    if (parsed?.detail) return String(parsed.detail);
  } catch { /* non era JSON: si usa il testo così com'è */ }
  return raw.slice(0, 160) || fallback;
}

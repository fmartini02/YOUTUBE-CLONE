import { useState, useEffect, useRef, useCallback } from "react";
import { apiFetch, EVENTO_LIMITE_YOUTUBE } from "../api";

export const LIMITE_TEXT = {
  "limite-youtube": "YouTube sta limitando questo server, riprova tra qualche minuto.",
  // Coi cookie di un account loggato YouTube di solito smette di chiedere.
  "verifica-bot": "YouTube chiede di confermare che non sei un bot: importa i cookie di un account loggato.",
};

function daRisposta({ reason, retry_after }) {
  return { reason, fino: Date.now() + (retry_after || 600) * 1000 };
}

/**
 * Porta in Impostazioni → Cookie. La navigazione riporta la pagina in cima e
 * le Impostazioni si montano al render successivo: si scorre poco dopo.
 */
export function vaiAiCookie(navigate) {
  navigate("settings");
  setTimeout(() => {
    document.getElementById("impostazioni-cookie")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, 300);
}

/**
 * Avviso "YouTube sta limitando il server" (vedi server/ytdlp/limiti.py).
 * Si accende quando una qualsiasi chiamata riceve 429/503 con un `reason`
 * di limite (api/core.js), o all'avvio se /api/health dice che la pausa è
 * in corso; si spegne da sé a fine pausa. Chiuso a mano, resta chiuso fino
 * alla fine della pausa che si stava mostrando, anche se altre richieste
 * vengono respinte nel frattempo.
 */
export function useLimiteYouTube(serverReady) {
  const [limite, setLimite] = useState(null);
  const chiusoFino = useRef(0);

  useEffect(() => {
    const suLimite = (e) => { if (Date.now() >= chiusoFino.current) setLimite(daRisposta(e.detail)); };
    window.addEventListener(EVENTO_LIMITE_YOUTUBE, suLimite);
    return () => window.removeEventListener(EVENTO_LIMITE_YOUTUBE, suLimite);
  }, []);

  useEffect(() => {
    if (!serverReady) return;
    apiFetch("/api/health")
      .then((h) => { if (h?.youtube?.limitato) setLimite(daRisposta(h.youtube)); })
      .catch(() => {});
  }, [serverReady]);

  useEffect(() => {
    if (!limite) return;
    const t = setTimeout(() => setLimite(null), Math.max(0, limite.fino - Date.now()));
    return () => clearTimeout(t);
  }, [limite]);

  const chiudi = useCallback(() => {
    setLimite((l) => { chiusoFino.current = l?.fino || 0; return null; });
  }, []);

  return { limite, chiudi };
}

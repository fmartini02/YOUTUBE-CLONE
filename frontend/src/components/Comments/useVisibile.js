import { useState, useEffect, useRef } from "react";

/**
 * Vero quando l'elemento di `ref` arriva vicino allo schermo (`margine`), e
 * da lì resta vero finché `chiave` non cambia (un altro video).
 *
 * Per i commenti (issue #26): senza account Google /api/comments è
 * un'estrazione yt-dlp completa più le pagine dei commenti, e partiva al
 * montaggio della pagina insieme a quella del flusso, che decide l'avvio del
 * video. Ora parte quando la sezione sta per comparire. Nel widget la pagina
 * resta montata ma nascosta (display: none): lì non interseca mai.
 */
export function useVisibile(chiave, margine = "400px") {
  const ref = useRef(null);
  const [vistoPer, setVistoPer] = useState(null);
  useEffect(() => {
    const el = ref.current;
    if (!el || vistoPer === chiave) return undefined;
    if (typeof IntersectionObserver === "undefined") { setVistoPer(chiave); return undefined; }
    const osservatore = new IntersectionObserver(voci => {
      if (voci.some(v => v.isIntersecting)) setVistoPer(chiave);
    }, { rootMargin: margine });
    osservatore.observe(el);
    return () => osservatore.disconnect();
  }, [chiave, vistoPer, margine]);
  return [ref, vistoPer === chiave];
}

// Tetto all'attesa del primo fotogramma: con l'autoplay spento, o un video che
// non parte, i commenti arrivano lo stesso.
const ATTESA_AVVIO_MS = 5000;

/**
 * Vero quando un <video> della pagina ha mostrato il primo fotogramma
 * (`playing`), o dopo ATTESA_AVVIO_MS; di nuovo falso a ogni cambio di
 * `chiave`. Sul telefono in verticale la sezione commenti sta subito sotto la
 * descrizione, già visibile all'apertura: la sola visibilità non teneva i
 * commenti lontani dall'avvio del video (issue #26).
 */
export function useDopoAvvio(chiave) {
  const [prontoPer, setProntoPer] = useState(null);
  useEffect(() => {
    if (prontoPer === chiave) return undefined;
    const via = () => setProntoPer(chiave);
    const v = document.querySelector("video");
    if (v && !v.paused && v.readyState >= 3) { via(); return undefined; }
    // `playing` non risale il DOM: si ascolta in cattura sul documento.
    document.addEventListener("playing", via, { capture: true, once: true });
    const timer = setTimeout(via, ATTESA_AVVIO_MS);
    return () => { document.removeEventListener("playing", via, { capture: true }); clearTimeout(timer); };
  }, [chiave, prontoPer]);
  return prontoPer === chiave;
}

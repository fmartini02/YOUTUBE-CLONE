import { useEffect } from "react";

const AZIONI = ["play", "pause"];

/**
 * Tasti multimediali (cuffie, Bluetooth, tastiere) e comandi di sistema via
 * Media Session API (#29). Play e pausa espliciti, come nel PiP: durante uno
 * stallo il video è in pausa tecnica, e un "inverti" lo farebbe ripartire
 * dentro un buffer vuoto. I tasti che arrivano come keydown (MediaPlayPause,
 * nella WebView) li gestiscono le scorciatoie da tastiera in index.jsx.
 */
export function useMediaSession(riproduci, pausa) {
  useEffect(() => {
    const ms = typeof navigator !== "undefined" ? navigator.mediaSession : null;
    if (!ms?.setActionHandler) return undefined;
    const comandi = { play: riproduci, pause: pausa };
    for (const a of AZIONI) {
      try { ms.setActionHandler(a, () => comandi[a]()); } catch { /* azione non supportata */ }
    }
    return () => {
      for (const a of AZIONI) {
        try { ms.setActionHandler(a, null); } catch { /* idem */ }
      }
    };
  }, [riproduci, pausa]);
}

import { isCapacitor } from "../api/device";

/**
 * Registra il service worker della PWA (dist/sw.js, vedi frontend/pwa/sw.js)
 * solo quando l'app è una pagina web in un browser vero.
 *
 * - Contesto sicuro obbligatorio: il browser lo concede solo su https:// o
 *   su localhost. Su http://<ip-della-LAN>:8090 non si registra, ed è
 *   normale: icona sulla Home e schermo intero (manifest + meta iOS in
 *   index.html) funzionano lo stesso, manca solo la cache dell'interfaccia.
 *   Per averla serve HTTPS, vedi il README ("Installare come app").
 * - Mai nell'APK (Capacitor) né in Electron: l'interfaccia è già nel
 *   pacchetto o arriva da localhost, e un service worker lì terrebbe in vita
 *   versioni vecchie della shell senza dare niente in cambio. Entrambi
 *   girano su localhost (contesto sicuro), quindi vanno esclusi a mano.
 * - Mai in sviluppo: Vite serve i moduli sorgente, non c'è nessun build da
 *   mettere in cache.
 */
function contestoWeb() {
  if (!import.meta.env.PROD) return false;
  if (!("serviceWorker" in navigator) || !window.isSecureContext) return false;
  if (isCapacitor()) return false;
  return !(/Electron/i.test(navigator.userAgent) || window.__YTPROXY_ELECTRON__);
}

export function registraServiceWorker() {
  if (!contestoWeb()) return;
  // Dopo il load: lo scaricamento della shell non deve rubare banda al
  // primo caricamento della pagina.
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js")
      .catch((err) => console.warn("[pwa] service worker non registrato:", err));
  });
}

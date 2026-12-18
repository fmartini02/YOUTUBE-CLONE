const YTPROXY_SW = {"versione":"a572cda1ec69","file":["/assets/index-14FHwaao.css","/assets/index-DiS0ibu3.js","/assets/material-symbols-outlined-BoItRTd7.woff2","/assets/roboto-latin-ccAYIvAh.woff2","/icons/apple-touch-icon.png","/icons/icon-192.png","/icons/icon-512.png","/icons/icon-maskable-512.png","/index.html","/manifest.webmanifest"]};
/**
 * sw.js — service worker della PWA: tiene in cache SOLO la shell dell'app.
 *
 * Questo è il modello: `npm run build` lo copia in dist/sw.js anteponendo
 * `const YTPROXY_SW = { versione, file }` (vedi ../vite-plugin-sw.js), con
 * `file` = index.html, bundle JS/CSS, font, manifest e icone di quel build.
 *
 * Regole:
 * - /api/* non passa MAI di qui, nemmeno come pagina (/api/download si apre
 *   come navigazione): /api/mux è un flusso video, i JSON cambiano di
 *   continuo, le immagini hanno già la cache del server. Niente respondWith,
 *   quindi il browser fa la richiesta come se il service worker non ci fosse.
 * - Pagine: prima la rete, così dopo un build si vede subito la versione
 *   nuova; la copia in cache di index.html serve solo se il server non
 *   risponde (l'interfaccia si apre, poi dice che il server non c'è).
 * - JS/CSS/font/icone del build: prima la cache (hanno l'hash nel nome).
 * - La cache si chiama `ytproxy-shell-<versione>`, e la versione è un hash
 *   del build: un dist/ nuovo cambia sw.js, il browser installa il nuovo
 *   service worker (sw.js è servito no-cache, vedi server/routers/spa.py),
 *   che prende subito il posto del vecchio e cancella le cache precedenti.
 */
/* global YTPROXY_SW */
const PREFISSO = "ytproxy-shell-";
const CACHE = PREFISSO + YTPROXY_SW.versione;

self.addEventListener("install", (evento) => {
  evento.waitUntil(
    caches.open(CACHE)
      .then((cache) => cache.addAll(YTPROXY_SW.file))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (evento) => {
  evento.waitUntil(
    caches.keys()
      .then((nomi) => Promise.all(nomi
        .filter((nome) => nome.startsWith(PREFISSO) && nome !== CACHE)
        .map((nome) => caches.delete(nome))))
      .then(() => self.clients.claim())
  );
});

// "pagina", "file" o null (= non toccare la richiesta).
function tipoRichiesta(richiesta) {
  if (richiesta.method !== "GET") return null;
  const url = new URL(richiesta.url);
  if (url.origin !== self.location.origin) return null;
  if (url.pathname.startsWith("/api/")) return null;
  if (richiesta.mode === "navigate") return "pagina";
  return YTPROXY_SW.file.includes(url.pathname) ? "file" : null;
}

function paginaDallaRete(richiesta) {
  return fetch(richiesta).catch(() =>
    caches.match("/index.html", { cacheName: CACHE })
      .then((copia) => copia || Response.error()));
}

self.addEventListener("fetch", (evento) => {
  const tipo = tipoRichiesta(evento.request);
  if (tipo === "pagina") evento.respondWith(paginaDallaRete(evento.request));
  else if (tipo === "file") {
    evento.respondWith(caches.match(evento.request, { cacheName: CACHE })
      .then((copia) => copia || fetch(evento.request)));
  }
});

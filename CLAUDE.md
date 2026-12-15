# CLAUDE.md

**YTProxy**: un server locale (FastAPI + yt-dlp + ffmpeg) serve un'interfaccia
in stile YouTube senza pubblicità ai dispositivi della stessa rete: browser, app
Android (Capacitor), app desktop (Electron), Smart TV e Chromecast.
Codice, commenti, messaggi di commit e UI sono in **italiano**: usa l'italiano anche tu.

## Comandi principali

```bash
./scripts/start_server.sh                 # installa le dipendenze e avvia su 0.0.0.0:8090
cd server && python3 -m uvicorn main:app --host 0.0.0.0 --port 8090 --reload
cd frontend && npm run dev                # Vite su :3000, inoltra /api a :8090
cd frontend && npm run build              # genera frontend/dist, servito da FastAPI

make up | make down | make logs           # Docker (docker/, dati in ./data)
./scripts/build_apk.sh [--install]        # APK Android

python3 -m venv .venv && .venv/bin/pip install -r server/requirements-dev.txt   # una volta
.venv/bin/python -m pytest                # test del server su /api/mux (~2 min)
cd frontend && npm run test:e2e           # test della riproduzione nel browser (~15 min, usa dist/)
cd frontend && VIDEO=av1 npm run test:e2e -- -g "doppi tocchi"   # un codec, uno scenario
```

## Struttura

- `server/main.py` monta i router; `server/routers/` ha un router per dominio,
  `server/auth/` la logica (feed, iscrizioni, OAuth, cookie, cronologia...),
  `server/core/` configurazione e sicurezza, `server/ytdlp/` gli helper di yt-dlp,
  `server/sync/` lo scheduler delle iscrizioni.
- Nessun database: lo stato è in file JSON dentro `data/` (ignorata da git).
- `frontend/src/`: React 18 + Vite. `App/` routing (History API, niente librerie),
  `pages/` le pagine, `components/` i componenti, `api/` le chiamate al server,
  `hooks/` stato condiviso (preferenze, cast, PiP...).
- `frontend/android/` progetto Capacitor;
  `electron/` app desktop; `docker/` immagine e compose; `scripts/` avvio e controlli.

## Regole del progetto

- **Stile 5/25/5** per i file `.py`, `.js`, `.jsx` (test compresi): al massimo
  5 funzioni per file, 25 righe per funzione (commenti esclusi), 5 argomenti.
  Se un file cresce, dividilo in un pacchetto (`Foo/index.jsx` + moduli).
  Le eccezioni hanno il commento `norm-check: ignora-file`.
- **`frontend/dist/` è versionato**: dopo una modifica in `frontend/src` lancia
  `npm run build` e committa `dist/` insieme ai sorgenti.
- **yt-dlp** si crea sempre con `crea_ydl()` (`server/auth/cookie_session.py`),
  mai con `yt_dlp.YoutubeDL()` direttamente.
- **File con credenziali** (`cookies.txt`, token OAuth) si scrivono con
  `scrivi_privato()` (`server/auth/storage.py`). Non leggerli né stamparli.
- **Nuova pagina SPA**: va registrata in `frontend/src/App/routing.js`,
  `frontend/src/App/AppRoutes.jsx` e in `spa_routes()` di `server/routers/spa.py`.
- **Porta 8090**: compare in `server/core/config.py`, `frontend/vite.config.js`,
  `electron/main.js`, `scripts/start_server.*`, `docker/`. Se cambia, cambia ovunque.
- **Sicurezza**: `core/security.py` rifiuta le scritture con `Origin` non locale;
  non indebolirlo. Immagini di YouTube sempre tramite `/api/img` (`proxyImg()`).
- **Player**: prima di toccare `server/routers/streaming.py`, `ffmpeg_pipe.py`
  o `frontend/src/components/VideoPlayer/`, leggi i loro docstring: spiegano
  sincronia audio/video, seek e MSE.
- `frontend/capacitor.config.json` deve mantenere `androidScheme: "http"`.

## Test della riproduzione

Tutti offline: al posto di YouTube video finti generati con ffmpeg (lampo
bianco + bip agli stessi istanti, H.264/AV1/VP9), vedi `server/tests/media_sintetici.py`.

- `server/tests/` (pytest): l'uscita di `/api/mux` ha lampi e bip negli istanti
  giusti, senza buchi, fino alla fine, dall'inizio e dopo i salti.
- `frontend/e2e/` (Playwright, Chromium da telefono): il player vero contro
  `server/tests/server_finto.py`. `sonda-pagina.js` registra ogni fotogramma
  mostrato e ogni bip uscito; ogni scenario esegue gesti (frecce, barra, doppi
  tocchi, velocità, tieni premuto, SponsorBlock, qualità, pausa, raffiche) e
  per ogni passo controlla ripartenza, blocchi, velocità e sincronia A/V.
  Stampa una tabella per scenario.
- Un bug trovato e non ancora corretto si segna (`xfail` strict in pytest,
  `test.fail` in Playwright) con il motivo: quando viene corretto il test
  diventa rosso e il segno va tolto.
- Una regressione nuova del player si chiude prima con un passo che la
  riproduce, poi con la correzione.

## Git

- Non lavorare su `main`: crea un branch (`feat/`, `fix/`, `refactor/`, `docs/`,
  `test/`) prima di modificare, chiedendo conferma all'utente. Il merge lo fa l'utente.
- Conventional Commits in italiano, es. `fix(player): ...`. Il corpo spiega il perché.
- `git add` file per file, mai `git add -A` o `git add .`.
- Mai committare `data/`, `.env`, `.claude/settings.local.json`.
- Prima di dire che un lavoro è finito: `npm run build` va a buon fine, la
  funzione è provata nell'app, e se si è toccato il player i test di
  riproduzione (sezione sopra) sono verdi.
- Push, rebase, amend, cancellazione di branch e scarto di modifiche solo su
  richiesta esplicita (vedi `.claude/settings.json`).

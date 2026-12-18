# YTProxy — YouTube senza pubblicità

Un'app che fa da intermediario tra te e YouTube: stessa UI, zero pubblicità.  
Funziona su **PC, telefono, Smart TV** — tutto dal browser.

---

## Come funziona

```
Il tuo PC (server)
├── FastAPI + yt-dlp  →  cerca, streamma e scarica i video
├── ffmpeg            →  unisce audio+video al volo (qualità piena)
└── Frontend React    →  UI identica a YouTube

Accesso da:
├── 💻 PC desktop    →  http://localhost:8090  (o app Electron)
├── 📱 Telefono      →  http://IP-PC:8090  (stessa WiFi, o app Android)
├── 📺 Smart TV      →  http://IP-PC:8090  (browser TV)
└── 📡 Chromecast    →  bottone "Trasmetti" da Chrome/Brave/Edge
```

Niente API key: i dati di YouTube arrivano tutti da yt-dlp. L'account Google e i
cookie sono **facoltativi** e servono solo per i feed personalizzati.

---

## Cosa c'è dentro

- Ricerca, autocomplete, video correlati
- Player integrato con **scelta della qualità** (fino a 1080p), commenti e sottotitoli
- **Home personalizzata** e **feed iscrizioni** reali (con i cookie del tuo account)
- Cronologia locale, preferenze (qualità predefinita, autoplay)
- **Chromecast** con receiver dedicato
- Download MP4
- App **desktop** (Electron) e **Android** (Capacitor)

---

## Installazione rapida

### Requisiti
- **Python 3.10+** → https://python.org
- **Node.js 18+** → https://nodejs.org
- **ffmpeg** → https://ffmpeg.org (per unire audio+video)

Lo script di avvio installa da solo quello che manca (Ubuntu/Debian, Fedora/RHEL,
Arch, openSUSE, macOS) e tiene aggiornato yt-dlp, che cambia spesso per stare
dietro a YouTube.

### macOS / Linux
```bash
# 1. Clona il progetto
git clone <repo> ytproxy && cd ytproxy

# 2. Avvia
chmod +x scripts/start_server.sh
./scripts/start_server.sh
```

### Windows
```
Doppio click su scripts\start_server.bat
```

### Installazione manuale
```bash
# Dipendenze Python
pip install -r server/requirements.txt

# Build frontend
cd frontend
npm install
npm run build
cd ..

# Avvia server
cd server
python -m uvicorn main:app --host 0.0.0.0 --port 8090
```

### Docker
Alternativa a `scripts/start_server.sh`: non serve installare Python/Node/ffmpeg
sull'host, solo Docker. yt-dlp si aggiorna da solo ad ogni riavvio del
container. I file Docker stanno in `docker/`; si lanciano dalla radice del
repo con `make` (vedi `Makefile`) o passando `-f docker/docker-compose.yml`.
```bash
git clone <repo> ytproxy && cd ytproxy
make up                     # equivalente: docker compose -f docker/docker-compose.yml up -d --build
```
I dati (cookie, login, iscrizioni, cronologia) restano in `./data` sul disco
dell'host, non dentro il container: sopravvivono a `docker compose down` e ai
rebuild dell'immagine. Per aggiornare dopo un `git pull`: `make up`.

Per saltare l'aggiornamento di yt-dlp ad ogni riavvio del container (es. rete
lenta o assente all'avvio): `YTPROXY_SKIP_YTDLP_UPDATE=1` come `environment:`
nel `docker/docker-compose.yml`.

---

## Accesso da telefono / Smart TV

1. Avvia il server sul PC con `scripts/start_server.sh`
2. Connetti telefono/TV alla **stessa WiFi** del PC
3. Apri il browser sul telefono/TV
4. Vai su `http://IP-DEL-PC:8090`

Per trovare l'IP del PC:
- **Windows**: `ipconfig` → "Indirizzo IPv4"
- **Mac/Linux**: `hostname -I` oppure `ip a`

> L'indirizzo sarà tipo `192.168.1.XX` — lo script di avvio te lo stampa già pronto.

### Modalità TV (telecomando)

Sul browser di una Smart TV (Samsung Tizen, LG webOS, Android/Google TV,
Fire TV, Sony, Philips, Hisense…) l'app passa da sola in **modalità TV**:
schede e testi più grandi, il fuoco ben visibile, e si usa col telecomando.
Su altri dispositivi si accende da **Impostazioni → Preferenze → Modalità TV**
(vale solo per quel dispositivo).

| Tasto | Nelle pagine | Sul player |
|---|---|---|
| Frecce | spostano il fuoco su schede, menu e pulsanti | ←/→ salto di 10 s, ↓ entra nella barra dei comandi, ↑ li mostra |
| OK | apre la scheda o preme il pulsante | play / pausa |
| Indietro | torna alla pagina precedente | chiude il menu → esce dallo schermo intero → torna indietro |

Scendendo nella griglia la home carica da sola i video successivi. Il menu ⋮
delle schede col telecomando non si raggiunge: la scheda si apre intera.

### Installare come app (PWA)

Dal browser YTProxy si installa come un'app, senza APK né store: icona sulla
schermata Home e apertura a schermo intero, senza barra degli indirizzi.

- **Android (Chrome)**: menu ⋮ → *Installa app* (o *Aggiungi a schermata Home*).
- **iPhone/iPad (Safari)**: Condividi → *Aggiungi alla schermata Home*. È
  l'unico modo di avere YTProxy come app su iOS.
- **PC (Chrome/Edge)**: icona di installazione nella barra degli indirizzi.

**Limite: HTTPS.** Il service worker, che tiene in cache l'interfaccia (HTML,
JS, CSS, font: mai `/api`, mai i video), i browser lo attivano solo su
`https://` o su `localhost`. Su `http://IP-DEL-PC:8090` quindi non parte:
icona e schermo intero funzionano lo stesso, ma l'interfaccia si scarica ogni
volta dal server (sulla LAN è comunque immediato). Per avere anche la cache
serve un reverse proxy HTTPS davanti al server, per esempio
[Caddy](https://caddyserver.com):

```bash
caddy reverse-proxy --from https://IP-DEL-PC:8443 --to localhost:8090 --internal-certs
```

poi si apre `https://IP-DEL-PC:8443`. Il certificato lo firma la CA locale di
Caddy, che va installata come attendibile su ogni dispositivo
(`~/.local/share/caddy/pki/authorities/local/root.crt`). Con un dominio vero
(DuckDNS, Tailscale con HTTPS) basta il suo certificato, aggiungendo l'origine a
`YTPROXY_ALLOWED_ORIGINS` (vedi `server/core/security.py`).

Nell'APK e nell'app desktop il service worker non si registra mai: lì
l'interfaccia è già nel pacchetto o arriva da `localhost`.

Dopo un aggiornamento (`npm run build`) la cache si rinnova da sola: la sua
versione è un hash del build (vedi `frontend/vite-plugin-sw.js` e `frontend/pwa/sw.js`).

### Accesso fuori casa (VPN Tailscale)

1. Installa [Tailscale](https://tailscale.com) su PC e telefono (gratis)
2. Avvia il server sul PC
3. Sul telefono usa l'IP Tailscale del PC invece di quello locale

---

## App desktop (Electron)

```bash
# Dalla root del progetto
npm install
npm run build:frontend
npm start                # avvia da sé anche il server Python

npm run build            # pacchetto installabile → dist-electron/
```

> Nell'app desktop il **Chromecast non è disponibile** (il componente Cast è
> proprietario di Google e non è incluso in Electron): per trasmettere apri
> `http://localhost:8090` in Chrome, Brave o Edge.

---

## App Android (Capacitor)

```bash
cd frontend
npm run build
npx cap sync android
cd android && ./gradlew assembleDebug   # → app/build/outputs/apk/debug/
```

Al primo avvio l'app chiede l'**indirizzo del server** (es. `192.168.1.11:8090`):
il frontend è dentro l'APK, ma i video continuano ad arrivare dal PC. Se l'IP
del PC cambia, l'app se ne accorge e richiede l'indirizzo nuovo.

---

## Feed personalizzati (facoltativi)

Tutto funziona anche senza: senza cookie né account hai comunque ricerca,
video correlati e riproduzione. Si configurano da **⚙️ Impostazioni**.

### 🍪 Cookie YouTube → home e iscrizioni reali

Danno accesso alla vera homepage di YouTube (i tuoi suggerimenti) e al feed
iscrizioni reale. Due modi:

- **Import automatico**: se sul PC del server hai un browser già loggato su
  YouTube, l'app lo rileva e importa i cookie con un click (gestisce anche i
  browser installati via snap su Linux).
- **File**: esporta `cookies.txt` con l'estensione *Get cookies.txt* e caricalo.

I cookie scadono: dopo 2 settimane l'app mostra un avviso per rigenerarli.

#### Si configurano una volta sola, dal PC

I cookie vivono **sul server**, in un unico `data/cookies.txt`, e valgono per
tutti i client insieme: caricali una volta e home e iscrizioni personalizzate
compaiono anche sull'APK e sulla Smart TV, senza toccare nulla su quei
dispositivi. Su telefono e TV non c'è niente da configurare, e non è previsto
farci il login: il login di Google dentro una WebView è bloccato dalla policy
"secure browsers", e l'alternativa approvata (Chrome Custom Tabs) tiene i cookie
nel browser, dove l'app non può leggerli.

Quindi, con il **server su un'altra macchina** (secondo PC, Raspberry, NAS):

1. dal tuo PC apri `http://<ip-del-server>:8090` in un browser normale;
2. vai su ⚙️ **Impostazioni** → sezione *Cookie YouTube*;
3. apri una scheda su **youtube.com**, verifica di essere loggato ed esporta i
   cookie **di quel solo sito** con l'estensione;
4. trascina il `cookies.txt` nel riquadro. Il file viene caricato via HTTP,
   quindi funziona da qualsiasi macchina della rete.

In questo caso il pulsante di **import automatico non compare**, e non è un
guasto: quel controllo legge i profili dei browser installati sulla macchina
che *esegue* il server, non su quella da cui stai guardando la pagina. Stesso
sintomo se il server gira con un utente diverso dal tuo (servizio systemd,
`sudo`, container): home diversa, profili non trovati.

> ⚠️ Il `cookies.txt` **è una sessione già aperta**: chi ce l'ha entra come te
> senza password e senza 2FA, che non viene mai chiesto. Esportalo dal solo
> dominio `youtube.com`, cancellalo da `~/Downloads` dopo averlo caricato e non
> passarlo mai su chat o mail. Se ti scappa, revocalo da *account Google →
> Sicurezza → esci da tutti i dispositivi*. È già in `.gitignore`; su una
> macchina condivisa vale un `chmod 600 data/cookies.txt`.

Evita infine di tenere **due server accesi sugli stessi cookie**: YouTube ruota
i cookie di sessione ad ogni estrazione, e due copie che ruotano in parallelo
finiscono per invalidarsi a vicenda. Spegni il vecchio, o riesporta un file
nuovo per la macchina nuova.

### 🔑 Account Google → iscrizioni, loghi dei canali e commenti

Serve per la YouTube Data API v3: elenco canali iscritti, avatar, e i commenti
(paginazione completa, risposte ai thread e **pubblicazione** dei propri
commenti — senza account i commenti restano leggibili ma in sola lettura). Devi
creare un **Client ID OAuth gratuito** su
[console.cloud.google.com](https://console.cloud.google.com): progetto → API e
servizi → abilita *YouTube Data API v3* → Credenziali → ID client OAuth, di tipo
**"TV e dispositivi con input limitato"**.

Quel tipo di client **non chiede nessun URI di reindirizzamento**, ed è il
motivo per cui si usa: il login passa dal *device flow*, cioè un codice da
digitare invece di un rimando al browser. Il server chiede il codice, tu lo
digiti su `google.com/device` da un dispositivo qualsiasi, e il server intanto
aspetta e si collega da solo appena confermi.

1. incolla **Client ID** e **Client Secret** in ⚙️ Impostazioni e premi
   *Accedi con Google*;
2. compare un codice di poche cifre: aprilo su `google.com/device` **da questo
   o da qualsiasi altro dispositivo** — telefono compreso — e digitalo;
3. autorizza. La pagina delle Impostazioni si aggiorna da sola.

Da lì in poi le iscrizioni si risincronizzano da sole ogni ora.

> **Perché non il solito login con redirect.** Per gli URI `http://` Google
> accetta soltanto `localhost`/`127.0.0.1` e rifiuta gli indirizzi IP privati.
> Con il server su un'altra macchina della rete, quel redirect rimanderebbe il
> browser al `localhost` di *chi sta guardando*, dove non c'è nessun server: la
> schermata di consenso passa e subito dopo la pagina non carica, un sintomo che
> sembra una caduta di rete. Il device flow non ha redirect, quindi funziona
> identico su localhost, su IP di LAN e in headless — ed è l'unico che l'app
> usa: crea il Client ID come *TV e dispositivi con input limitato*, non come
> *Applicazione web*.

> Se avevi già collegato l'account prima di poter commentare, **rifai il login**
> dalle Impostazioni: il permesso di scrittura (`youtube`) va concesso
> di nuovo, altrimenti YouTube rifiuta la pubblicazione dei commenti.

---

## Chromecast

Il bottone **"Trasmetti sulla TV"** compare solo su **Chrome, Brave o Edge
desktop** (non in Electron, non su Firefox/Safari, non in Chromium
open-source). Serve inoltre che il server sia raggiungibile con l'IP di rete e
non da `localhost`: è la TV a scaricare il video, quindi `localhost` per lei
significherebbe sé stessa. In Impostazioni c'è una **diagnostica** che dice
quale requisito manca.

Al Chromecast lo stream viene servito in H.264+AAC (invece del meglio assoluto,
che oggi è AV1+Opus e la maggior parte dei dispositivi Cast non lo decodifica).

Facoltativo: registrando una *Custom Receiver App* la TV mostra la schermata
YTProxy invece di quella generica di Google. Senza registrazione il Chromecast
funziona lo stesso.

1. Su [cast.google.com/publish](https://cast.google.com/publish) registra un
   account sviluppatore (5 € una tantum).
2. *Add new application* → *Custom Receiver*, con URL
   `http://IP-DEL-PC:8090/cast-receiver.html`.
3. Copia l'**App ID** generato in `frontend/.env`: `VITE_CAST_APP_ID=XXXXXXXX`.
4. Ricompila: `npm run build` (web e desktop) oppure `./scripts/build_apk.sh`
   (app Android, che legge lo stesso `.env` e lo passa al Cast SDK nativo).

---

## Comportamento per dispositivo

| Dispositivo | Riproduzione | Download | Cast |
|---|---|---|---|
| Desktop (Chrome/Brave/Edge) | Player integrato | Scarica MP4 | ✅ |
| Desktop (altri browser) | Player integrato | Scarica MP4 | — |
| Desktop (Electron) | Player interno | Scarica MP4 | — |
| App Android / telefono | Player integrato | Apri con app scelta | — |
| iPhone/iPad | Player integrato | Apri con app scelta | — |
| Smart TV | Player integrato | — | — |

---

## Struttura progetto

```
ytproxy/
├── server/              # FastAPI + yt-dlp: API e hosting del frontend
│   ├── main.py          # crea l'app, monta i router e il frontend buildato
│   ├── routers/         # un endpoint HTTP per dominio
│   ├── auth/            # OAuth Google, cookie, feed, cronologia, preferenze
│   ├── core/            # guardia sulle scritture, porta del server, avvio
│   ├── ytdlp/           # opzioni, selettori di formato e patch di yt-dlp
│   ├── sync/            # sync orario delle iscrizioni + cache feed
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App/         # routing a mano (History API)
│   │   ├── api/         # chiamate al server + rilevamento del dispositivo
│   │   ├── components/  # Header, Sidebar, VideoCard, player, commenti…
│   │   ├── hooks/       # useCast, useInfiniteScroll, usePrefs…
│   │   └── pages/       # Home, Ricerca, Video, Canale, Iscrizioni, Impostazioni…
│   ├── public/          # cast-receiver.html, manifest.webmanifest, icone della PWA
│   ├── pwa/sw.js        # modello del service worker (dist/sw.js lo genera il build)
│   ├── dist/            # build servita dal server (versionata)
│   └── android/         # progetto Capacitor
├── electron/            # app desktop (avvia il server Python)
├── data/                # cookie, token, cache, cronologia (non versionati)
├── scripts/             # avvio, build APK, controllo dello stile del codice
├── docker/              # immagine, compose ed entrypoint per l'alternativa Docker
├── Makefile             # scorciatoie `make up/down/logs/...` per Docker
└── README.md
```

### Cosa c'è in ogni cartella

**`server/`** — un unico processo FastAPI, niente database: tutto lo stato vive nei JSON di `data/`.
- `main.py` — cablaggio: crea l'app, registra la guardia sulle scritture e il CORS, include i router, monta `frontend/dist/`.
- `routers/` — un modulo per ogni gruppo di endpoint: ricerca, streaming (`/api/mux`, `/api/download`), commenti, autenticazione OAuth, iscrizioni, feed, cookie, cronologia, preferenze, route dell'app (SPA).
- `auth/` — tutto ciò che riguarda l'account e i suoi dati: sessione cookie di YouTube, device flow OAuth, le quattro sorgenti di feed (home, correlati, canale, iscrizioni), commenti, iscrizioni, cronologia, preferenze, e la lettura/scrittura sicura dei JSON in `data/`.
- `core/` — infrastruttura dell'app, non un dominio a sé: la guardia che blocca le scritture da un'origine esterna, la porta del server, la pulizia una tantum all'avvio.
- `ytdlp/` — tutto ciò che riguarda yt-dlp in sé: le opzioni base ed esecuzione fuori dall'event loop, i selettori di formato per la riproduzione, la patch che recupera l'id canale mancante nei video in collaborazione.
- `sync/` — lo scheduler che ogni ora rinnova le iscrizioni via API e ricostruisce la cache del feed iscrizioni.

**`frontend/src/`** — React 18 + Vite, senza router né librerie di stato.
- `App/` — il routing a mano sulla History API: URL, layout generale, banner d'avviso sui cookie, gestione del tasto Indietro.
- `api/` — tutte le chiamate al server e il rilevamento del dispositivo (server locale vs indirizzo salvato su Android, indirizzo LAN per il Cast).
- `components/` — pezzi di UI riusabili: intestazione, barra laterale, card video, pulsante iscriviti, pulsante Cast, e due sottocartelle più grosse per il player video e i commenti.
- `hooks/` — logica condivisa tra pagine: Chromecast, scroll infinito, preferenze utente, notifiche, media query.
- `pages/` — le pagine vere e proprie: Home, Ricerca, Video, Canale, Iscrizioni, Cronologia, Impostazioni.

**Il resto del repo**
- `frontend/dist/` — la build del frontend, **versionata**: il server la serve così com'è, senza buildarla da sé.
- `frontend/android/` — il progetto Capacitor da cui si genera l'APK.
- `electron/` — l'app desktop: una finestra Electron che avvia da sé il server Python.
- `data/` — tutto lo stato persistente (cookie, token OAuth, iscrizioni, cronologia, preferenze): **non versionato**, vive solo sulla macchina che fa da server.
- `scripts/` — script di avvio (`start_server.sh`/`.bat`), catena di build dell'APK Android.
- `docker/` — immagine, `docker-compose.yml` ed entrypoint per l'alternativa Docker a `scripts/start_server.sh`.

---

## API disponibili

| Endpoint | Descrizione |
|---|---|
| `GET /api/search?q=query&page=1` | Ricerca video |
| `GET /api/feed/home` | Home personalizzata (serve il cookie) |
| `GET /api/feed/subscriptions` | Feed iscrizioni |
| `GET /api/watch/{id}` | Metadati del video |
| `GET /api/mux/{id}?quality=1080` | **Stream del player**: audio+video uniti al volo |
| `GET /api/download/{id}?quality=720` | Scarica MP4 |
| `GET /api/comments/{id}?sort=top&page_token=` | Commenti principali, una pagina alla volta |
| `GET /api/comments/{id}/replies?parent_id=` | Risposte a un commento (serve l'account) |
| `POST /api/comments/{id}` | Pubblica un commento o una risposta (serve l'account) |
| `GET /api/subtitles/{id}` | Lingue sottotitoli disponibili |
| `GET /api/subtitles/{id}/{lang}.vtt` | Traccia sottotitoli (WebVTT) |
| `GET /api/channel/{id}/videos` | Ultimi video di un canale |
| `GET /api/suggestions?q=query` | Autocomplete |
| `GET /api/auth/status` | Stato cookie, account e sync |
| `GET /api/auth/me` | Canale dell'account collegato (per "commenta come") |
| `POST /api/history` · `DELETE` | Cronologia locale |
| `PATCH /api/prefs` | Preferenze |
| `GET /api/health` | Controllo che il server sia vivo |

> `/api/mux` genera il flusso in tempo reale con ffmpeg (nessuna
> transcodifica): è quello che permette la qualità piena, ma non espone la
> lunghezza del file — quindi nella barra si può tornare indietro, non saltare
> in avanti oltre quello che il player ha già scaricato.

---

## Sviluppo

```bash
# Server con reload
cd server && python3 -m uvicorn main:app --host 0.0.0.0 --port 8090 --reload

# Frontend con hot reload su :3000 (le chiamate /api vanno in proxy a :8090)
cd frontend && npm run dev
```

Il server serve i file già buildati in `frontend/dist/`, che **è versionato**:
dopo aver modificato il frontend esegui `npm run build` e committa anche la
build. La porta 8090 è ripetuta in più file (`server/main.py`,
`frontend/vite.config.js`, `electron/main.js` e gli script di avvio): se la
cambi, allineali tutti — oppure imposta la variabile d'ambiente `YTPROXY_PORT`
lato server. Il login Google non entra più in questo elenco: il device flow non
ha redirect URI, quindi su Google Cloud Console non c'è nessuna porta da tenere
allineata.

---

## Note legali

Questo progetto è solo per uso personale.  
Non ridistribuire contenuti scaricati. Rispetta i termini di servizio di YouTube.

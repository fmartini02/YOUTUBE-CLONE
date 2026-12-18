"""
main.py — crea l'app FastAPI e la compone dai moduli di routers/.

Prima conteneva anche gli endpoint (55 funzioni): ora è solo cablaggio,
sotto le 5 funzioni per file quasi per definizione (vedi CLAUDE.md e
routers/__init__.py per la mappa dei moduli).
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from routers import (auth_oauth, channel_bubbles, comment_replies, comments,
                      cookies, feeds, history, images, live, playlists, prefs, search,
                      spa, sponsorblock, status, streaming, subscriptions, videos,
                      watch, watch_later, watch_progress)
from routers.spa import HashedStaticFiles, frontend_dist
from core.security import ORIGINI_EXTRA, ORIGINI_LOCALI_RE, blocca_scritture_esterne
from core.config import SERVER_PORT
from core.errori_youtube import gestisci_http, gestisci_limite
from auth.errors import LimiteYouTube
from core.startup import on_shutdown, on_startup
from ytdlp.patch import applica_patch_collaborazioni
from ytdlp.patch_dirette import applica_patch_dirette

# Va applicata prima di qualsiasi estrazione: recupera l'id del canale nelle
# card dei video in collaborazione, che altrimenti restano senza logo e non
# cliccabili.
applica_patch_collaborazioni()
applica_patch_dirette()

app = FastAPI(title="YTProxy")

# I limiti di YouTube (429 / verifica anti-bot) diventano 429/503 con un
# `reason` che il frontend sa spiegare: vedi core/errori_youtube.py.
app.add_exception_handler(StarletteHTTPException, gestisci_http)
app.add_exception_handler(LimiteYouTube, gestisci_limite)

# Guardia sulle scritture esterne (vedi core/security.py). Dichiarata PRIMA di
# CORSMiddleware: così il preflight OPTIONS lo gestisce CORSMiddleware e la
# guardia vede solo le richieste vere.
app.middleware("http")(blocca_scritture_esterne)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGINI_EXTRA,
    allow_origin_regex=ORIGINI_LOCALI_RE,
    allow_methods=["*"],
    allow_headers=["*"],
    # Senza, un fetch() cross-origin (APK: WebView su un'origine, server su
    # un'altra della LAN) legge questi header come vuoti — il player MSE
    # cadrebbe nel ripiego <video src> in silenzio, senza un errore visibile
    # (X-Mux-Timeline: userebbe la timeline relativa, quella che può perdere
    # la sincronia audio/video sui salti — vedi mux_stream in streaming.py).
    expose_headers=["X-Mux-Codecs", "X-Mux-Start", "X-Mux-Timeline"],
)

for _router_module in (search, status, watch, streaming, live, comments, comment_replies,
                       auth_oauth, subscriptions, videos, feeds, channel_bubbles, images,
                       playlists, watch_later, cookies, history, watch_progress, prefs,
                       sponsorblock, spa):
    app.include_router(_router_module.router)

app.on_event("startup")(on_startup)
app.on_event("shutdown")(on_shutdown)

# Serve React frontend — mount ultimo: è un catch-all su "/" e deve restare
# sotto le route API dichiarate sopra.
if frontend_dist.exists():
    app.mount("/", HashedStaticFiles(directory=str(frontend_dist), html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=SERVER_PORT, reload=True)

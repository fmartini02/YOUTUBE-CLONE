"""
channel_avatars_extra.py — loghi dei canali senza un account collegato.

La via principale (`channel_avatars.py`) è la YouTube Data API, che senza
account non risponde: le card della home, della ricerca e la pagina video
mostravano così solo l'iniziale del canale su un cerchio grigio, anche
quando il logo era noto (issue #37). Qui due ripieghi, che riempiono la
stessa cache persistente:

- `ricorda_avatar`: la ricerca restituisce già il logo dei canali che
  compaiono come card a sé; finisce in cache e sulle card video dello stesso
  canale, senza richieste in più;
- `risolvi_senza_account`: per gli altri, l'intestazione della scheda
  "Video" del canale con yt-dlp (una richiesta per canale, come aprire la
  pagina del canale). Pochi per volta e pochi in parallelo, per non farsi
  limitare da YouTube: quelli rimasti li richiede il frontend alla pagina
  successiva, e la cache li rende gratuiti da lì in poi.
"""
import asyncio
import time

from auth.cookie_session import crea_ydl
from auth.mapping import channel_meta
from auth.storage import AVATAR_CACHE_FILE, _scrivi_json
from ytdlp.helpers import in_executor, ydl_opts_base

MAX_PER_RICHIESTA = 8
IN_PARALLELO = 3


def ricorda_avatar(state, risultati: list) -> None:
    """Loghi delle card canale di una ricerca → cache, e sulle card video dello stesso canale."""
    nuovi = {r["id"]: r["avatar"] for r in risultati
             if r.get("kind") == "channel" and r.get("id") and r.get("avatar")}
    if nuovi:
        state.avatar_cache.update(nuovi)
        _scrivi_json(AVATAR_CACHE_FILE, state.avatar_cache)
    for r in risultati:
        cached = state.avatar_cache.get(r.get("channel_id"))
        if r.get("kind") == "video" and not r.get("avatar") and isinstance(cached, str):
            r["avatar"] = cached


def _avatar_da_canale(channel_id: str):
    """Logo dall'intestazione del canale, None se il canale non esiste. **Bloccante.**"""
    opts = {**ydl_opts_base(), "playlistend": 1}
    with crea_ydl(opts) as ydl:
        info = ydl.extract_info(f"https://www.youtube.com/channel/{channel_id}/videos", download=False)
    return channel_meta(info, channel_id)["avatar"] if info else None


async def _uno(state, sem, channel_id: str, result: dict) -> None:
    async with sem:
        try:
            url = await in_executor(_avatar_da_canale, channel_id)
        except Exception as e:
            # Limite di YouTube o errore di rete: non dice niente sul canale,
            # quindi niente segnaposto "nessun logo" — si ritenterà.
            print(f"[auth] Logo di {channel_id} non disponibile: {e}")
            return
    state.avatar_cache[channel_id] = url or {"miss_at": time.time()}
    if url:
        result[channel_id] = url


async def risolvi_senza_account(state, mancanti: list, result: dict) -> dict:
    """Completa `result` con i loghi di (al massimo) MAX_PER_RICHIESTA canali `mancanti`."""
    sem = asyncio.Semaphore(IN_PARALLELO)
    await asyncio.gather(*(_uno(state, sem, cid, result) for cid in mancanti[:MAX_PER_RICHIESTA]))
    _scrivi_json(AVATAR_CACHE_FILE, state.avatar_cache)
    return result

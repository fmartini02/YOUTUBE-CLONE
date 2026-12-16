"""
pagina.py — le chiamate che la pagina video fa al server oltre al flusso,
nello stesso momento in cui parte il player (che non aspetta i metadati):

- /api/watch (useVideoInfo.js): con YouTube vero un'estrazione yt-dlp;
- /api/sponsorblock (useSponsorBlock.js);
- /api/comments?limit=40 (useCommentsList.js) e /api/related?limit=20
  (useRelatedVideos.js), se non `--solo-player`: senza account Google
  collegato i commenti sono un'altra estrazione yt-dlp, i correlati il Mix;
- le miniature del video e dei primi correlati via /api/img (proxyImg), come
  le carica lo schermo di un telefono. Non con i video finti: le loro
  miniature non esistono su YouTube.

Gli errori di queste chiamate si contano a parte (colonna "errori API"):
solo /api/watch, senza cui la pagina non c'è, è un errore dell'utente.
Nessuna scrittura (cronologia, posizione): la prova non tocca i dati veri.
"""
import asyncio
import re
import time
from urllib.parse import quote

import httpx

MINIATURE = 8
_HOST_IMG = re.compile(r"^https?://[^/]*(ytimg\.com|ggpht\.com)/")


async def _chiama(client, stat: dict, nome: str, url: str, json: bool = True):
    """GET cronometrato in `stat["api"][nome]`; → JSON (o byte) se 200, altrimenti None ed errore contato."""
    t0 = time.monotonic()
    try:
        risposta = await client.get(url)
        ok = risposta.status_code == 200
        dati = (risposta.json() if json else risposta.content) if ok else None
    except (httpx.HTTPError, ValueError):
        ok, dati = False, None
    stat["api"].setdefault(nome, []).append(time.monotonic() - t0)
    if not ok:
        stat["err_api"][nome] = stat["err_api"].get(nome, 0) + 1
    return dati


async def _miniature(client, stat: dict, urls: list) -> None:
    validi = [u for u in urls if u and _HOST_IMG.match(u)][:MINIATURE]
    await asyncio.gather(*(_chiama(client, stat, "img", f"/api/img?u={quote(u, safe='')}", False) for u in validi))


async def carica_pagina(client, cfg, stat: dict, visione) -> None:
    """Le chiamate della pagina di `visione.video`; mette in `visione.durata` quella di /api/watch."""
    v = visione.video
    chiamate = [("watch", f"/api/watch/{v}"), ("sponsor", f"/api/sponsorblock/{v}")]
    if not cfg.solo_player:
        chiamate += [("commenti", f"/api/comments/{v}?limit=40"), ("correlati", f"/api/related/{v}?limit=20")]
    esiti = await asyncio.gather(*(_chiama(client, stat, nome, url) for nome, url in chiamate))
    risposte = dict(zip((nome for nome, _ in chiamate), esiti))
    info = risposte["watch"]
    if not info:
        raise RuntimeError(f"/api/watch/{v} senza risposta valida")
    visione.durata = float(info.get("duration") or 0) or visione.durata
    if cfg.immagini:
        correlati = (risposte.get("correlati") or {}).get("results") or []
        await _miniature(client, stat, [info.get("thumbnail")] + [c.get("thumbnail") for c in correlati])

"""
utente.py — un utente virtuale che guarda video come il player vero.

Per ogni video: `GET /api/watch/{id}` (metadati: con YouTube vero è
l'estrazione yt-dlp, la parte più cara in CPU), poi `/api/mux/{id}` col
`tempi=sorgente` del player MSE (senza, con `--senza-mse`: il ramo dei
dispositivi senza MSE, che a ogni salto ricodifica l'audio in AAC).

Dentro un'apertura il buffer si riempie fino a `--buffer` secondi davanti
alla posizione, poi si smette di leggere finché non si consuma: il TCP fa
da freno e ffmpeg sul server rallenta, come con un browser vero. Dopo un
tratto casuale (media `--salto-ogni` s di visione) l'utente SALTA: chiude il
flusso e ne apre uno nuovo da un punto a caso, come trascinare la barra.
Dopo `--per-video` s di visione passa al video successivo della lista.
"""
import asyncio
import random
import time

import httpx

from fmp4 import LettoreFmp4
from orologio import Orologio


def _chiudi(stat: dict, orologio: Orologio, ragione: str):
    """Registra un'apertura finita in `stat`; → (ragione, secondi guardati)."""
    if orologio.avvio is not None:
        stat["avvii"].append(orologio.avvio)
    stat["aperture"] += 1
    stat["stallo"] += orologio.stallo
    stat["stalli"] += orologio.stalli
    stat["gioco"] += orologio.gioco
    return ragione, orologio.gioco


async def _frena(orologio: Orologio, lettore: LettoreFmp4, soglia: float, tratto: float, limite: float) -> bool:
    """Smette di leggere finché il buffer supera `soglia` s; True se intanto è ora di saltare o finire."""
    while True:
        orologio.avanza(lettore.secondi, finito=soglia == 0)
        if orologio.gioco >= tratto or time.monotonic() >= limite:
            return True
        eccesso = orologio.anticipo(lettore.secondi) - soglia
        if eccesso <= 0 or orologio.avvio is None:
            return False
        # A tratti: un blocco può portare decine di secondi di video (i finti
        # sono leggerissimi) e il salto può cadere a metà dell'attesa.
        await asyncio.sleep(max(0.01, min(eccesso, tratto - orologio.gioco, limite - time.monotonic())))


async def _sessione(client, cfg, stat: dict, url: str, limite: float):
    """Un'apertura di /api/mux → ('salto' | 'fine' | 'tempo', secondi guardati)."""
    lettore, orologio = LettoreFmp4(), Orologio()
    tratto = random.expovariate(1 / cfg.salto_ogni) if cfg.salto_ogni > 0 else float("inf")
    async with client.stream("GET", url) as risposta:
        if risposta.status_code != 200:
            raise RuntimeError(f"/api/mux HTTP {risposta.status_code}")
        async for pezzo in risposta.aiter_bytes():
            stat["byte"] += len(pezzo)
            lettore.nutri(pezzo)
            if await _frena(orologio, lettore, cfg.buffer, tratto, limite):
                return _chiudi(stat, orologio, "salto" if orologio.gioco >= tratto else "tempo")
    # Flusso finito: il player consuma il buffer rimasto prima del video dopo.
    await _frena(orologio, lettore, 0, tratto, limite)
    return _chiudi(stat, orologio, "salto" if orologio.gioco >= tratto else "fine")


async def _guarda(client, cfg, stat: dict, video: str, limite: float) -> None:
    """Apre `video` e lo guarda, con salti, per `cfg.per_video` secondi o fino alla fine."""
    t0 = time.monotonic()
    risposta = await client.get(f"/api/watch/{video}")
    if risposta.status_code != 200:
        raise RuntimeError(f"/api/watch HTTP {risposta.status_code}")
    stat["watch"].append(time.monotonic() - t0)
    durata = float(risposta.json().get("duration") or 60)
    posizione, visto = 0.0, 0.0
    parametri = f"quality={cfg.qualita}" + (f"&codec={cfg.codec}" if cfg.codec else "")
    parametri += "" if cfg.senza_mse else "&tempi=sorgente"
    while time.monotonic() < limite and visto < cfg.per_video:
        url = f"/api/mux/{video}?{parametri}&start={posizione:.3f}"
        ragione, secondi = await _sessione(client, cfg, stat, url, limite)
        visto += secondi
        if ragione != "salto":
            return
        stat["salti"] += 1
        posizione = random.uniform(0, max(0.0, durata - 15))


async def utente(client, cfg, stat: dict, limite: float, indice: int) -> None:
    """Guarda i video di `cfg.video` a turno (partendo da `indice`) fino a `limite`."""
    await asyncio.sleep(random.uniform(0, 2))
    while time.monotonic() < limite:
        video = cfg.video[indice % len(cfg.video)]
        indice += 1
        try:
            await _guarda(client, cfg, stat, video, limite)
        except (httpx.HTTPError, RuntimeError, ValueError) as errore:
            stat["errori"] += 1
            stat["ultimo_errore"] = f"{type(errore).__name__}: {errore}"[:160]
            await asyncio.sleep(1)

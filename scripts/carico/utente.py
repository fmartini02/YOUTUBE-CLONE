"""
utente.py — un utente virtuale che usa l'app come una persona.

Ciclo: sceglie un video (pausa di `--scelta` s in media, il tempo di
scorrere la home), apre la pagina — flusso e chiamate della pagina insieme
(`pagina.py`) — e lo guarda seguendo il piano di `visione.py`: doppi tocchi,
salti con la barra, pause, finché passa ad altro o il video finisce. Con
YouTube vero i video nuovi aspettano il loro turno (`cadenza.py`): così la
prova non fa scattare il blocco anti-bot dell'IP.

Il flusso è /api/mux con il `tempi=sorgente` del player MSE (senza, con
`--senza-mse`: il ramo dei dispositivi senza MSE, che a ogni salto ricodifica
l'audio in AAC). Lettura come Chromium: il player riempie il SourceBuffer
fino a `--mse-s` secondi, ma il `fetch()` continua a scaricare finché ha
`--browser-mb` MB non ancora riprodotti (misurato, vedi
server/ytdlp/proxy_blocchi.py): oltre, il TCP fa da freno e ffmpeg sul
server rallenta. Il ritmo vero lo dà quindi il server (raffica + 2x).
"""
import asyncio
import random
import time

import httpx

from fmp4 import LettoreFmp4
from orologio import Orologio
from pagina import carica_pagina
from visione import Visione


def _chiudi(stat: dict, orologio: Orologio, visione: Visione, esito: str) -> str:
    """
    Registra in `stat` un flusso chiuso; se è un salto, prepara la riapertura.
    L'attesa va fra le APERTURE se era il primo flusso del video (estrazione
    compresa, con YouTube vero), fra i SALTI se era una riapertura.
    """
    if orologio.avvio is not None:
        (stat["salti_t"] if visione.riaperture else stat["aperture_t"]).append(orologio.avvio)
    stat["stallo"] += orologio.stallo
    stat["stalli"] += orologio.stalli
    stat["visto"] += orologio.visto
    if esito == "riapri":
        stat["salti"] += 1
        visione.riparti(orologio)
    return esito


async def _frena(orologio: Orologio, lettore: LettoreFmp4, visione: Visione, soglia: float, limite: float):
    """
    Lascia scorrere il player (eventi del piano compresi) finché il buffer
    supera `soglia` s; `soglia` 0 = flusso finito, si consuma fino in fondo.
    → None (leggere ancora) oppure 'riapri' / 'fine' / 'tempo'.
    """
    while True:
        orologio.avanza(lettore.secondi, finito=soglia == 0)
        if time.monotonic() >= limite:
            return "tempo"
        partito = orologio.avvio is not None
        esito = visione.applica(orologio, lettore.secondi) if partito else None
        anticipo = orologio.anticipo(lettore.secondi)
        if esito or (soglia == 0 and partito and anticipo <= 0.05):
            return esito or "fine"
        if soglia > 0 and (anticipo <= soglia or not partito):
            return None
        await asyncio.sleep(max(0.01, min(0.5, limite - time.monotonic())))


async def _sessione(client, cfg, stat: dict, visione: Visione, limite: float) -> str:
    """Un'apertura di /api/mux da `visione.base` → 'riapri' / 'fine' / 'tempo'."""
    lettore, orologio, ricevuti = LettoreFmp4(), Orologio(), 0
    url = f"/api/mux/{visione.video}?{cfg.parametri_mux}&start={visione.base:.3f}"
    stat["aperture"] += 1
    async with client.stream("GET", url) as risposta:
        cfg.cadenza.segnala(risposta, stat)
        if risposta.status_code != 200:
            raise RuntimeError(f"/api/mux HTTP {risposta.status_code}")
        async for pezzo in risposta.aiter_bytes():
            ricevuti += len(pezzo)
            stat["byte"] += len(pezzo)
            lettore.nutri(pezzo)
            byte_al_s = ricevuti / max(lettore.secondi, 0.5)
            soglia = max(cfg.mse_s, cfg.browser_mb * 2**20 / byte_al_s)
            esito = await _frena(orologio, lettore, visione, soglia, limite)
            if esito:
                return _chiudi(stat, orologio, visione, esito)
    return _chiudi(stat, orologio, visione, await _frena(orologio, lettore, visione, 0, limite))


async def _guarda(client, cfg, stat: dict, video: str, limite: float) -> None:
    """Apre la pagina di `video` e lo guarda secondo il piano, riaprendo il flusso a ogni salto lontano."""
    visione = Visione(cfg, video)
    stat["video"] += 1
    pagina = asyncio.create_task(carica_pagina(client, cfg, stat, visione))
    try:
        esito = "riapri"
        while esito == "riapri":
            esito = await _sessione(client, cfg, stat, visione, limite)
    except BaseException:
        pagina.cancel()
        raise
    finally:
        stat["salti_buffer"] += visione.locali
        stat["pause"] += visione.pause
    await pagina


async def utente(client, cfg, stat: dict, limite: float, indice: int) -> None:
    """
    Guarda i video di `cfg.video` a turno (partendo da `indice`) fino a
    `limite`. Ogni video nuovo aspetta il suo turno (`cadenza.py`): se cade
    dopo la fine del passo, l'utente si ferma lì.
    """
    await asyncio.sleep(random.uniform(0, 3))
    while time.monotonic() < limite:
        if not await cfg.cadenza.turno(limite):
            break
        video = cfg.video[indice % len(cfg.video)]
        indice += 1
        try:
            await _guarda(client, cfg, stat, video, limite)
        except (httpx.HTTPError, RuntimeError, ValueError) as errore:
            # RuntimeError porta già il motivo (es. "/api/mux HTTP 500"); per gli
            # errori di rete basta il tipo (ReadTimeout, ConnectError...).
            motivo = str(errore)[:80] if isinstance(errore, RuntimeError) else type(errore).__name__
            stat["errori"] += 1
            stat["motivi_err"][motivo] = stat["motivi_err"].get(motivo, 0) + 1
        await asyncio.sleep(max(0.0, min(random.uniform(0.3, 1.7) * cfg.scelta, limite - time.monotonic())))

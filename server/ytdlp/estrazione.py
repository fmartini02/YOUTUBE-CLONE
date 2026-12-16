"""
estrazione.py — UNA estrazione yt-dlp completa per video, condivisa da chi
ne ha bisogno: metadati (/api/watch), sottotitoli (/api/subtitles e i .vtt) e
URL dei flussi (/api/mux, /api/download, anche dopo un cambio di qualità).

All'apertura di un video il frontend chiede insieme /api/watch, /api/subtitles
e /api/mux, e ognuno faceva la sua `extract_info` dello stesso video: Python
che macina CPU nei thread dell'executor, in parallelo si contendono il GIL e
finiscono tutte tardi (misurato su PC: ~3 s una da sola, 7-10 s quattro
insieme; sul Raspberry ancora peggio, issue #26).

Qui: per ogni video una sola estrazione alla volta (chi arriva mentre è in
corso aspetta quella, `_in_corso`, come `_in_volo` in routers/images.py) e il
risultato in cache per `TTL_S`. I formati di /api/mux si scelgono poi sul
risultato (`formati_mux`), con lo stesso motore di selezione di yt-dlp:
niente rete, millisecondi.

Il dizionario restituito è CONDIVISO fra richieste: chi lo riceve lo legge,
non lo modifica.
"""
import threading
import time
from concurrent.futures import Future
from typing import Optional

from auth.cookie_session import crea_ydl
from ytdlp.codec_strings import codec_mse
from ytdlp.helpers import _estrai_video

# Gli URL googlevideo dentro l'estrazione restano validi diverse ore: 30
# minuti (come la cache degli URL di /api/mux) tengono il margine largo.
TTL_S = 1800
# Anche snellita (`_snellisci`) un'estrazione pesa: ~2 MB un video lungo con
# sottotitoli automatici. Ne servono poche: le richieste dell'apertura, un
# sottotitolo scelto dopo, un cambio di qualità, un video riaperto. I salti
# usano la cache degli URL di /api/mux, separata e piccola.
_MAX_VOCI = 8

_cache: dict = {}
_in_corso: dict = {}
_lock = threading.Lock()


def info_video(video_id: str) -> Optional[dict]:
    """
    Estrazione completa di `video_id`, al massimo una alla volta per video e
    poi dalla cache. **Bloccante**: va passata a un executor. `None` se
    yt-dlp non lo estrae (rimosso, privato: `ignoreerrors`); `None` ed
    eccezioni non restano in cache, la richiesta dopo riprova.
    """
    with _lock:
        voce = _cache.get(video_id)
        if voce and time.time() - voce[0] < TTL_S:
            return voce[1]
        futuro = _in_corso.get(video_id)
        mio = futuro is None
        if mio:
            futuro = _in_corso[video_id] = Future()
    if not mio:
        return futuro.result()
    return _estrai_e_condividi(video_id, futuro)


def _estrai_e_condividi(video_id: str, futuro: Future) -> Optional[dict]:
    """L'estrazione vera, fatta da chi è arrivato per primo: il risultato (o
    l'errore) va anche a chi aspetta su `futuro`."""
    try:
        info = _snellisci(_estrai_video(video_id))
    except BaseException as ex:
        with _lock:
            _in_corso.pop(video_id, None)
        futuro.set_exception(ex)
        raise
    with _lock:
        if info:
            _memorizza(video_id, info)
        _in_corso.pop(video_id, None)
    futuro.set_result(info)
    return info


def _snellisci(info: Optional[dict]) -> Optional[dict]:
    """
    L'estrazione senza il superfluo, prima di tenerla in memoria. Quasi tutto
    il peso sta nei sottotitoli automatici: 182 lingue, ognuna in 7 formati
    (misurato: 10.9 MB di JSON su 11.4 per un video di 25 minuti). Il server
    usa solo il WebVTT (`_subtitle_tracks` in routers/watch.py), quindi per
    lingua resta solo quello.
    """
    if not info or not info.get("automatic_captions"):
        return info
    automatici = {lingua: vtt for lingua, tracce in info["automatic_captions"].items()
                  if (vtt := [t for t in tracce if t.get("ext") == "vtt"])}
    return {**info, "automatic_captions": automatici}


def _memorizza(video_id: str, info: dict):
    """In cache, togliendo le voci scadute e, oltre `_MAX_VOCI`, le più vecchie.
    Chiamata col lock preso."""
    ora = time.time()
    _cache[video_id] = (ora, info)
    for vid in [v for v, (t, _) in _cache.items() if ora - t >= TTL_S]:
        _cache.pop(vid, None)
    for vid, _ in sorted(_cache.items(), key=lambda kv: kv[1][0])[:max(0, len(_cache) - _MAX_VOCI)]:
        _cache.pop(vid, None)


def formati_mux(info: dict, selettore: str, webm_ammesso: bool = False) -> Optional[tuple]:
    """
    I flussi che yt-dlp sceglierebbe con `format=selettore`, come li vuole
    /api/mux: (url video, url audio o None, contenitore, codec video per MSE,
    codec audio). `None` se nessun formato soddisfa il selettore.

    Stessa selezione di `extract_info(..., format=selettore)`: dopo
    l'estrazione `info["formats"]` è già la lista ordinata e ripulita che
    `process_video_result` passa a `_select_formats`, e del risultato conta
    l'ultimo (il `best_format` di yt-dlp). Verificato in 6bc5056: stessi itag
    su 3 video × 6 selettori, ~39 ms.

    `webm_ammesso` (solo Cast 4K, compat+hq): un video VP9 in .webm si serve
    in WebM. Tutto il resto resta MP4 frammentato, su cui è tarato il seek.
    """
    with crea_ydl({"quiet": True}) as ydl:
        scelti = ydl._select_formats(info.get("formats") or [], ydl.build_format_selector(selettore))
    if not scelti:
        return None
    scelto = scelti[-1]
    richiesti = scelto.get("requested_formats")
    if richiesti and len(richiesti) >= 2:
        video = next((f for f in richiesti if f.get("vcodec") != "none"), richiesti[0])
        audio = next((f for f in richiesti if f.get("acodec") != "none" and f.get("vcodec") == "none"), richiesti[-1])
        contenitore = "webm" if webm_ammesso and video.get("ext") == "webm" else "mp4"
        return (video["url"], audio["url"], contenitore, codec_mse(video), audio.get("acodec") or "")
    if not scelto.get("url"):
        return None
    return (scelto["url"], None, "mp4", codec_mse(scelto), scelto.get("acodec") or "")

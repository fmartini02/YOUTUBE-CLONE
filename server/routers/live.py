"""
live.py — le dirette in HLS: playlist master, varianti e segmenti, tutti
attraverso il server (vedi dirette/__init__.py per il perché e i limiti).

    /api/live/<id>/master.m3u8         -> <itag>.m3u8 (una per qualità)
    /api/live/<id>/<itag>.m3u8         -> seg/<itag>/<sq>.ts (ultimi 30 min)
    /api/live/<id>/seg/<itag>/<sq>.ts  -> il segmento MPEG-TS di googlevideo

Solo GET, quindi fuori dalla guardia di core/security.py (che resta com'è).
Non è un proxy aperto: si chiede un id video, un itag e un numero, e il
server scarica solo URL googlevideo letti da yt-dlp o da una playlist di
YouTube. `Access-Control-Allow-Origin: *` come per i sottotitoli: il
receiver del Chromecast legge l'HLS con richieste che applicano il CORS, e
sono contenuti pubblici in sola lettura.
"""
import inspect
import re

import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response, StreamingResponse
from starlette.background import BackgroundTask

from dirette.formati import formati_hls, playlist_master
from dirette.playlist import riscrivi_variante, url_segmento
from ytdlp.helpers import in_executor

router = APIRouter()

_ID_VIDEO = re.compile(r"^[A-Za-z0-9_-]{11}$")
_M3U8 = "application/vnd.apple.mpegurl"
# no-cache sulle playlist: cambiano ogni 5 s e devono arrivare sempre fresche.
_PLAYLIST = {"Access-Control-Allow-Origin": "*", "Cache-Control": "no-cache"}
_SEGMENTO = {"Access-Control-Allow-Origin": "*", "Cache-Control": "max-age=3600"}
# Connessioni riusate verso googlevideo (un segmento ogni 5 s per spettatore).
_client = None


async def _scarica(video_id: str, url_di, stream: bool = False):
    """
    GET verso googlevideo dell'URL che `url_di(formati, rinnovati)` ricava dai
    formati della diretta (può essere async); al 403 (URL scaduto, vedi
    dirette/__init__.py) rinnova i formati una volta e riprova. Torna la
    risposta, o None se non c'è niente da chiedere.
    """
    global _client
    if _client is None:
        _client = httpx.AsyncClient(follow_redirects=True, timeout=15)
    if not _ID_VIDEO.match(video_id):
        return None
    for rinnova in (False, True):
        url = url_di(await in_executor(formati_hls, video_id, rinnova), rinnova)
        url = await url if inspect.isawaitable(url) else url
        if not url:
            return None
        r = await _client.send(_client.build_request("GET", url), stream=stream)
        if r.status_code != 403:
            return r
        await r.aclose()
    return r


async def _url_segmento(chiave: tuple, formati: dict, rinnovati: bool):
    """
    URL del segmento `chiave` = (video, itag, sq). Dopo un rinnovo la
    playlist si rilegge: è lei a portare gli URL nuovi dei segmenti.
    """
    video_id, itag, _ = chiave
    if rinnovati and formati.get(itag):
        r = await _client.get(formati[itag]["url"])
        if r.status_code == 200:
            riscrivi_variante(r.text, video_id, itag)
    return url_segmento(*chiave)


@router.get("/api/live/{video_id}/master.m3u8")
async def master(video_id: str):
    """Playlist master della diretta. 404 se il video non è (più) in diretta."""
    formati = await in_executor(formati_hls, video_id) if _ID_VIDEO.match(video_id) else {}
    if not formati:
        raise HTTPException(404, "Diretta non disponibile")
    return Response(playlist_master(formati), media_type=_M3U8, headers=_PLAYLIST)


@router.get("/api/live/{video_id}/{itag}.m3u8")
async def variante(video_id: str, itag: str):
    """Una qualità della diretta: finestra accorciata, URL dei segmenti riscritti."""
    r = await _scarica(video_id, lambda formati, _: (formati.get(itag) or {}).get("url"))
    if r is None or r.status_code != 200:
        raise HTTPException(404 if r is None else 502, "Diretta non disponibile")
    return Response(riscrivi_variante(r.text, video_id, itag), media_type=_M3U8, headers=_PLAYLIST)


@router.get("/api/live/{video_id}/seg/{itag}/{sq}.ts")
async def segmento(video_id: str, itag: str, sq: int):
    """
    Un segmento, in streaming verso il client. Al 403 i formati si rinnovano
    e la playlist si rilegge, così il registro ha l'URL nuovo dello stesso
    numero di sequenza; il client non se ne accorge (solo un ritardo).
    """
    r = await _scarica(video_id, lambda formati, rinnovati: _url_segmento((video_id, itag, sq), formati, rinnovati), stream=True)
    if r is None or r.status_code != 200:
        if r is not None:
            await r.aclose()
        raise HTTPException(404 if r is None else 502, "Segmento non disponibile")
    # Le tracce solo audio (itag 233/234) sono AAC "impacchettato", non MPEG-TS.
    audio = ((await in_executor(formati_hls, video_id)).get(itag) or {}).get("vcodec") == "none"
    return StreamingResponse(r.aiter_bytes(), media_type="audio/aac" if audio else "video/mp2t", headers=_SEGMENTO,
                             background=BackgroundTask(r.aclose))

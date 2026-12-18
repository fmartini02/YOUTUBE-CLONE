"""formati.py — formati HLS di una diretta (con cache e rinnovo) e playlist master."""
import threading
import time

from ytdlp.helpers import _estrai_video

# Validità della cache se nessun segmento fallisce. Gli URL della playlist
# restano buoni ore; quelli dei segmenti no, ma lì decide il 403 (vedi
# RINNOVO_MIN_S), non il tempo.
_CACHE_TTL = 1800
# Intervallo minimo fra due estrazioni della stessa diretta: i segmenti
# scadono ~30 s dopo l'estrazione (vedi dirette/__init__.py).
RINNOVO_MIN_S = 25

# Le tracce solo audio delle dirette arrivano da yt-dlp senza codec né
# bitrate (yt-dlp 2026.03.17): senza, la master non direbbe il codec audio in
# CODECS (il receiver del Cast filtra le varianti su quello) e la traccia
# "migliore" verrebbe scelta solo per l'ordine. Valori noti di YouTube.
_AUDIO_NOTO = {"233": {"acodec": "mp4a.40.5", "tbr": 48}, "234": {"acodec": "mp4a.40.2", "tbr": 128}}

_formati: dict = {}   # video_id -> (istante dell'estrazione, {itag: formato})
_lock_video: dict = {}
_lock = threading.Lock()


def ricorda_formati(video_id: str, info: dict) -> dict:
    """
    Tiene i formati HLS di una diretta da un'estrazione già fatta (anche
    quella di /api/watch: così il player parte senza una seconda estrazione).
    Dizionario vuoto se `info` non è una diretta in corso. Tiene anche le
    tracce solo audio: vedi playlist_master.
    """
    if (info or {}).get("live_status") != "is_live":
        return {}
    voci = {}
    for f in info.get("formats") or []:
        if str(f.get("protocol", "")).startswith("m3u8") and f.get("url"):
            itag = str(f["format_id"])
            voce = {k: f.get(k) for k in ("url", "width", "height", "tbr", "fps", "vcodec", "acodec")}
            voci[itag] = {**voce, **{k: v for k, v in _AUDIO_NOTO.get(itag, {}).items() if not voce.get(k)}}
    if voci:
        _formati[video_id] = (time.time(), voci)
    return voci


def campi_diretta(video_id: str, info: dict) -> dict:
    """
    Campi della diretta per /api/watch: `is_live` si riproduce da /api/live,
    `is_upcoming` mostra `release_timestamp` (unix) al posto del player. I
    formati di una diretta restano in cache, così /api/live parte senza una
    seconda estrazione. `live_audio_separato` serve al Chromecast, che deve
    sapere in anticipo se l'audio arriva in segmenti propri (vedi
    playlist_master e hooks/castMedia.js).
    """
    voci = ricorda_formati(video_id, info).values()
    uniti = any(f.get("vcodec") not in (None, "none") and f.get("acodec") not in (None, "none") for f in voci)
    campi = {k: info.get(k) for k in ("live_status", "concurrent_view_count", "release_timestamp")}
    return {**campi, "live_audio_separato": bool(voci) and not uniti}


def formati_hls(video_id: str, rinnova: bool = False) -> dict:
    """
    Formati HLS della diretta, `{itag: {url, width, height, ...}}`; vuoto se
    il video non è (più) una diretta. **Bloccante** (yt-dlp): va passata a
    `in_executor`. `rinnova=True` dopo un 403 su un segmento: estrae di
    nuovo, ma non prima di RINNOVO_MIN_S dall'ultima estrazione, e una sola
    volta anche se molti segmenti falliscono insieme (lock per video).
    """
    with _lock:
        lock = _lock_video.setdefault(video_id, threading.Lock())
    with lock:
        hit = _formati.get(video_id)
        eta = time.time() - hit[0] if hit else None
        if hit and (eta < RINNOVO_MIN_S or (not rinnova and eta < _CACHE_TTL)):
            return hit[1]
        return ricorda_formati(video_id, _estrai_video(video_id) or {})


def _variante(itag: str, f: dict, audio: dict) -> list:
    """Le due righe di una qualità nella master; `audio` è la traccia separata, se c'è."""
    attr = [f"BANDWIDTH={int(((f.get('tbr') or 1000) + (audio.get('tbr') or 128 if audio else 0)) * 1000)}"]
    if f.get("width") and f.get("height"):
        attr.append(f"RESOLUTION={f['width']}x{f['height']}")
    codec = ",".join(c for c in (f.get("vcodec"), f.get("acodec"), audio.get("acodec")) if c and c != "none")
    if codec:
        attr.append(f'CODECS="{codec}"')
    if f.get("fps"):
        attr.append(f"FRAME-RATE={f['fps']:g}")
    if audio:
        attr.append('AUDIO="audio"')
    return ["#EXT-X-STREAM-INF:" + ",".join(attr), f"{itag}.m3u8"]


def playlist_master(formati: dict) -> str:
    """
    Master playlist dai formati di yt-dlp, dalla qualità più bassa alla più
    alta. YouTube dà a seconda del client le qualità con l'audio già dentro
    (itag 91-96) oppure video e audio separati (itag 229-232/269/270 + audio
    233/234): nel secondo caso la traccia audio migliore entra come gruppo
    `#EXT-X-MEDIA`, che hls.js e il Cast leggono da sé. Le varianti sono
    relative (`<itag>.m3u8`): si risolvono contro l'URL della master,
    qualunque sia l'indirizzo con cui il client ci arriva.
    """
    per_tbr = sorted(formati.items(), key=lambda kv: kv[1].get("tbr") or 0)
    video = [(k, f) for k, f in per_tbr if f.get("vcodec") not in (None, "none")]
    uniti = [(k, f) for k, f in video if f.get("acodec") not in (None, "none")]
    solo_audio = [(k, f) for k, f in per_tbr if f.get("vcodec") == "none"]
    righe = ["#EXTM3U", "#EXT-X-INDEPENDENT-SEGMENTS"]
    audio = {}
    if not uniti and solo_audio:
        itag_audio, audio = solo_audio[-1]
        righe.append(f'#EXT-X-MEDIA:TYPE=AUDIO,GROUP-ID="audio",NAME="Audio",DEFAULT=YES,AUTOSELECT=YES,URI="{itag_audio}.m3u8"')
    for itag, f in uniti or video:
        righe += _variante(itag, f, audio)
    return "\n".join(righe) + "\n"

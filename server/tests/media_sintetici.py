"""
media_sintetici.py — i "video di YouTube" finti su cui girano i test di
riproduzione: file DASH separati video/audio, come quelli che yt-dlp dà a
/api/mux, generati con ffmpeg e tenuti in cache in `server/tests/.media/`.

Contenuto: schermo nero con un LAMPO bianco di un fotogramma e, nello stesso
istante, un BIP di 40 ms. Gli istanti (`EVENTI`) sono a intervalli
irregolari: uno sfasamento pari a un intervallo intero non può far coincidere
un lampo con il bip sbagliato e passare per sincronia. I keyframe
(`KEYFRAME`) sono anch'essi irregolari e mai su un evento, come su YouTube
(GOP variabili): un salto atterra quasi sempre fra due keyframe.

Ogni variante ricalca un'accoppiata reale di YouTube: H.264+AAC (MP4, con
B-frame), AV1+Opus (MP4 + WebM), VP9+Opus (WebM + WebM).

ANTICIPO. Nei file frammentati senza edit list (come questi) due codifiche
spostano i tempi del contenitore rispetto al contenuto: i 2 B-frame
dell'H.264 ritardano ogni fotogramma di 2/FPS, il priming dell'AAC ogni
campione di 1024/48000 s. Lampi e bip di quelle varianti sono disegnati in
anticipo della stessa quantità: così in OGNI variante i tempi scritti nel
contenitore sono esattamente `EVENTI`, e i test confrontano con quelli.
`test_sorgenti.py` controlla che resti vero (un ffmpeg diverso potrebbe
cambiare i ritardi).
"""
import subprocess
from pathlib import Path

FPS = 25
DURATA = 60.0
LAMPO_S = 1 / FPS
_SALTI = (1.32, 1.72, 2.12, 1.08, 1.56, 2.44)
EVENTI = []
_t = 0.52
while _t < DURATA - 1:
    EVENTI.append(round(_t, 2))
    _t += _SALTI[len(EVENTI) % len(_SALTI)]
KEYFRAME = [0.0, 1.8, 4.6, 6.0, 9.4, 11.2, 14.8, 17.0, 18.6, 22.4, 25.0, 27.2,
            30.8, 32.6, 36.0, 38.4, 40.2, 43.8, 46.0, 48.2, 51.6, 53.4, 56.2, 58.0]
_CARTELLA = Path(__file__).parent / ".media"
_VERSIONE = "v2"


def _idr_forzati() -> list:
    """
    Fino a ffmpeg 6.x (quello di Ubuntu 24.04, usato in CI) libsvtav1 rende i
    fotogrammi di -force_key_frames solo intra-only, non keyframe: senza
    `-forced-idr 1` restano i soli keyframe del GOP (0 e 40 s) e i salti dei
    test non atterrano dove devono. Da ffmpeg 7 l'opzione non esiste più (i
    forzati sono sempre keyframe) e passarla sarebbe un errore.
    """
    try:
        aiuto = subprocess.run(["ffmpeg", "-hide_banner", "-h", "encoder=libsvtav1"],
                               capture_output=True, text=True, check=False).stdout
    except FileNotFoundError:
        return []
    return ["-forced-idr", "1"] if "-forced-idr" in aiuto else []

# variante: (codec video ffmpeg, estensione video, vcodec per yt-dlp,
#            codec audio ffmpeg, estensione audio, acodec per yt-dlp)
# e, a parte, l'anticipo (video, audio) in secondi — vedi ANTICIPO sopra.
VARIANTI = {
    "h264": (["libx264", "-preset", "veryfast", "-bf", "2", "-profile:v", "high"], "mp4", "avc1.64001e",
             ["aac", "-b:a", "128k"], "m4a", "mp4a.40.2"),
    "av1": (["libsvtav1", "-preset", "10", *_idr_forzati()], "mp4", "av01.0.04M.08",
            ["libopus", "-b:a", "128k"], "webm", "opus"),
    "vp9": (["libvpx-vp9", "-deadline", "realtime", "-cpu-used", "8", "-b:v", "500k"], "webm", "vp9",
            ["libopus", "-b:a", "128k"], "webm", "opus"),
}
_ANTICIPO = {"h264": (2 / FPS, 1024 / 48000)}


def _durante_evento(anticipo: float) -> str:
    """Espressione ffmpeg vera (1) durante un evento qualsiasi, 0 altrove."""
    return "+".join(f"between(t,{t - anticipo:.4f},{t - anticipo + LAMPO_S - 0.001:.4f})" for t in EVENTI)


def _contenitore(estensione: str) -> list:
    """Opzioni del muxer come i file DASH di YouTube: MP4 frammentato con sidx, WebM con Cues."""
    if estensione == "webm":
        return ["-f", "webm", "-dash", "1"]
    return ["-f", "mp4", "-movflags", "+dash+global_sidx"]


def _genera(destinazione: Path, sorgente: list, codifica: list, estensione: str):
    tmp = destinazione.with_suffix(".tmp")
    cmd = ["ffmpeg", "-v", "error", "-y", *sorgente, *codifica, *_contenitore(estensione), str(tmp)]
    subprocess.run(cmd, check=True)
    tmp.rename(destinazione)


def sorgente(variante: str) -> dict:
    """
    Percorsi e codec della variante, generandola se non è in cache:
    `{"video": Path, "audio": Path, "vcodec": str, "acodec": str}`.
    """
    vcod, vext, vcodec, acod, aext, acodec = VARIANTI[variante]
    anticipo_v, anticipo_a = _ANTICIPO.get(variante, (0, 0))
    _CARTELLA.mkdir(exist_ok=True)
    video = _CARTELLA / f"{variante}-{_VERSIONE}-video.{vext}"
    audio = _CARTELLA / f"{variante}-{_VERSIONE}-audio.{aext}"
    if not video.exists():
        lampi = (f"color=black:s=640x360:r={FPS}:d={DURATA},"
                 f"drawbox=c=white:t=fill:enable='{_durante_evento(anticipo_v)}'")
        chiavi = ",".join(f"{k:.2f}" for k in KEYFRAME)
        codifica = ["-c:v", *vcod, "-pix_fmt", "yuv420p", "-g", "1000", "-keyint_min", "1000",
                    "-force_key_frames", chiavi, "-an"]
        _genera(video, ["-f", "lavfi", "-i", lampi], codifica, vext)
    if not audio.exists():
        bip = f"aevalsrc='0.8*sin(2*PI*1000*t)*({_durante_evento(anticipo_a)})':s=48000:d={DURATA}"
        _genera(audio, ["-f", "lavfi", "-i", bip], ["-c:a", *acod, "-ac", "2", "-vn"], aext)
    return {"video": video, "audio": audio, "vcodec": vcodec, "acodec": acodec}

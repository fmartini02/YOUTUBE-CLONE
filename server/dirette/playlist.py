"""
playlist.py — playlist variante di una diretta: finestra accorciata e URL dei
segmenti sostituiti da `seg/<itag>/<sq>.ts` (vedi dirette/__init__.py).
"""
import re
from collections import OrderedDict

# 30 minuti di diretta (segmenti da 5 s) a cui si può tornare indietro.
FINESTRA_SEGMENTI = 360
# Segmenti ricordati, per tutte le dirette e qualità: una manciata di MB.
_REGISTRO_MAX = 6000
_registro: "OrderedDict[tuple, str]" = OrderedDict()   # (video, itag, sq) -> URL

# Tag che valgono per il segmento che segue: se ne va il segmento, se ne vanno con lui.
# Confronto sul nome intero: "#EXT-X-DISCONTINUITY" è anche l'inizio di
# "#EXT-X-DISCONTINUITY-SEQUENCE", che invece è della testata.
_DEL_SEGMENTO = {"#EXTINF", "#EXT-X-PROGRAM-DATE-TIME", "#EXT-X-DISCONTINUITY", "#EXT-X-BYTERANGE", "#EXT-X-GAP"}
_GOOGLEVIDEO = re.compile(r"^https://[A-Za-z0-9.-]+\.googlevideo\.com/")


def _gruppi(testo: str):
    """(testata, segmenti, coda): ogni segmento è la lista dei suoi tag più l'URL."""
    testata, gruppi, corrente = [], [], []
    for riga in (r.strip() for r in testo.splitlines()):
        if not riga:
            continue
        if not riga.startswith("#"):
            gruppi.append(corrente + [riga])
            corrente = []
        elif gruppi or corrente or riga.split(":", 1)[0] in _DEL_SEGMENTO:
            corrente.append(riga)
        else:
            testata.append(riga)
    return testata, gruppi, corrente


def _sposta_sequenze(testata: list, tolti: list) -> tuple:
    """
    Testata aggiornata dopo aver tolto i primi segmenti, e il numero del primo
    rimasto. MEDIA-SEQUENCE e DISCONTINUITY-SEQUENCE devono avanzare quanto i
    segmenti tolti, altrimenti hls.js crederebbe che la diretta sia tornata
    indietro e ricomincerebbe a caricare.
    """
    salti = sum(1 for g in tolti for r in g if r == "#EXT-X-DISCONTINUITY")
    nuova, primo = [], 0
    for riga in testata:
        if riga.startswith("#EXT-X-MEDIA-SEQUENCE:"):
            primo = int(riga.split(":", 1)[1]) + len(tolti)
            riga = f"#EXT-X-MEDIA-SEQUENCE:{primo}"
        elif riga.startswith("#EXT-X-DISCONTINUITY-SEQUENCE:"):
            riga = f"#EXT-X-DISCONTINUITY-SEQUENCE:{int(riga.split(':', 1)[1]) + salti}"
        nuova.append(riga)
    return nuova, primo


def riscrivi_variante(testo: str, video_id: str, itag: str) -> str:
    """
    Playlist di YouTube -> playlist per il client. Gli URL dei segmenti si
    ricordano per (video, itag, numero di sequenza): un URL scaduto e
    rinnovato (vedi formati.formati_hls) ha lo stesso numero, quindi il
    client continua a chiedere lo stesso indirizzo e il proxy risponde con
    l'URL più recente. URL non googlevideo: il segmento si scarta.
    """
    testata, gruppi, coda = _gruppi(testo)
    tolti = gruppi[:-FINESTRA_SEGMENTI]
    testata, primo = _sposta_sequenze(testata, tolti)
    righe = list(testata)
    for sq, gruppo in enumerate(gruppi[len(tolti):], start=primo):
        if not _GOOGLEVIDEO.match(gruppo[-1]):
            continue
        _registro[(video_id, itag, sq)] = gruppo[-1]
        _registro.move_to_end((video_id, itag, sq))
        righe += gruppo[:-1] + [f"seg/{itag}/{sq}.ts"]
    while len(_registro) > _REGISTRO_MAX:
        _registro.popitem(last=False)
    return "\n".join(righe + coda) + "\n"


def url_segmento(video_id: str, itag: str, sq: int):
    """URL googlevideo più recente del segmento, o None se mai visto (o dimenticato)."""
    return _registro.get((video_id, itag, sq))

"""
analisi.py — misure sul contenuto di un file (sorgente o uscita di
/api/mux), sempre sui tempi scritti nel contenitore, senza normalizzarli:
è proprio quello che il player MSE usa per posizionare i campioni.

- `lampi(file)`: istanti dei fotogrammi bianchi (luminanza media alta);
- `bip(file)`: istanti in cui parte un bip (energia audio a finestre di 5 ms);
- `pacchetti(file, flusso)`: (pts, keyframe) di ogni pacchetto, per buchi e
  punto di partenza.
"""
import subprocess

_FINESTRA_AUDIO = 240          # campioni a 48 kHz = 5 ms
_SOGLIA_LUMA = 128
_SOGLIA_RMS_DB = -30


def _metadati(file, filtri: str, chiave: str) -> list:
    """
    Righe (pts, valore) di `chiave` stampata da `filtri` fotogramma per
    fotogramma. `-copyts`: i tempi restano quelli del contenitore (ffprobe
    col filtro `movie=` sarebbe più comodo, ma sull'AV1 si ferma dopo
    pochi fotogrammi).
    """
    audio = "astats" in filtri
    solo = ["-vn", "-af", f"{filtri},ametadata"] if audio else ["-an", "-vf", f"{filtri},metadata"]
    cmd = ["ffmpeg", "-v", "error", "-copyts", "-i", str(file),
           *solo[:2], f"{solo[2]}=print:key={chiave}:file=-", "-f", "null", "-"]
    righe, pts = [], None
    for riga in subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.splitlines():
        if riga.startswith("frame:"):
            pts = float(riga.rsplit("pts_time:", 1)[1])
        elif riga.startswith(chiave + "=") and pts is not None:
            valore = riga.split("=", 1)[1]
            if valore not in ("-inf", "nan", "inf"):
                righe.append((pts, float(valore)))
    return righe


def _fronti(righe: list, soglia: float) -> list:
    """Istanti in cui il valore passa sopra la soglia (inizio di ogni evento)."""
    fronti, sopra = [], False
    for t, v in righe:
        if v >= soglia and not sopra:
            fronti.append(round(t, 3))
        sopra = v >= soglia
    return fronti


def lampi(file) -> list:
    return _fronti(_metadati(file, "signalstats", "lavfi.signalstats.YAVG"), _SOGLIA_LUMA)


def bip(file) -> list:
    filtri = f"aresample=48000,asetnsamples=n={_FINESTRA_AUDIO}:p=0,astats=metadata=1:reset=1"
    return _fronti(_metadati(file, filtri, "lavfi.astats.Overall.RMS_level"), _SOGLIA_RMS_DB)


def pacchetti(file, flusso: str = "v:0") -> list:
    """[(pts, è_keyframe)] dei pacchetti di un flusso, in ordine di pts."""
    cmd = ["ffprobe", "-v", "error", "-select_streams", flusso,
           "-show_entries", "packet=pts_time,flags", "-of", "csv=p=0", str(file)]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    righe = [r.split(",") for r in out.splitlines() if r and not r.startswith("N/A")]
    return sorted((float(r[0]), r[1].startswith("K")) for r in righe)

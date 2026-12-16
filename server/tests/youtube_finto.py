"""
youtube_finto.py — sostituto di yt-dlp per i test: al posto dell'estrazione
da YouTube restituisce i file di `media_sintetici.py`, con la stessa forma
dei dizionari di yt-dlp (`requested_formats` video + audio, titolo, durata).

Id dei video: il nome della variante (`/api/mux/h264`, comodo nei test del
server) oppure un id da 11 caratteri come quelli veri (`ID_FINTI`, serve al
browser: la pagina e SponsorBlock validano il formato dell'id).

Qualità: fino a 480p si serve sempre la variante H.264, a 720p la VP9, sopra
quella dell'id. Così un cambio di qualità nel player cambia anche codec,
come su YouTube (360p in H.264, 1080p in AV1): il caso più duro per MSE,
che deve ricreare il SourceBuffer. Il contenuto (lampi e bip) è identico in
tutte le varianti, quindi la sincronia si misura allo stesso modo.
"""
import media_sintetici
from formati_finti import SelezioneFinta, flussi, formati, scegli

# "spons…": stessi video, ma con i segmenti SponsorBlock di server_finto.py;
# gli altri ne sono senza, così un salto qualsiasi non finisce per caso dentro
# una sponsorizzazione (che verrebbe saltata, spostando il video).
ID_FINTI = {"provaH264xx": "h264", "provaAV1xxx": "av1", "provaVP9xxx": "vp9",
            "sponsH264xx": "h264", "sponsAV1xxx": "av1", "sponsVP9xxx": "vp9"}


def _base(url: str):
    """Variante dell'id nell'URL (nome della variante o id finto), o None."""
    vid = url.rsplit("v=", 1)[-1]
    return vid if vid in media_sintetici.VARIANTI else ID_FINTI.get(vid)


class YdlFinto(SelezioneFinta):
    """Rimpiazza `yt_dlp.YoutubeDL` (quindi anche `crea_ydl`)."""

    def __init__(self, opts=None):
        self.opts = opts or {}

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def extract_info(self, url: str, download: bool = False) -> dict:
        base = _base(url)
        if not base:
            return None
        # `requested_formats` per chi estrae già con `format=` (il vecchio
        # modo); `formats` per chi sceglie dopo, in locale (formati_mux).
        variante = scegli(base, self.opts.get("format"))
        return {"id": url.rsplit("v=", 1)[-1], "title": f"Video di prova ({variante})",
                "uploader": "Canale di prova", "channel_id": "UCprova", "duration": media_sintetici.DURATA,
                "requested_formats": flussi(variante), "formats": formati(base)}

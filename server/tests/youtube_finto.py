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
import re

import media_sintetici

# "spons…": stessi video, ma con i segmenti SponsorBlock di server_finto.py;
# gli altri ne sono senza, così un salto qualsiasi non finisce per caso dentro
# una sponsorizzazione (che verrebbe saltata, spostando il video).
ID_FINTI = {"provaH264xx": "h264", "provaAV1xxx": "av1", "provaVP9xxx": "vp9",
            "sponsH264xx": "h264", "sponsAV1xxx": "av1", "sponsVP9xxx": "vp9"}


def _variante(url: str, formato: str):
    """Variante da servire per l'URL e il selettore di formato chiesti, o None."""
    vid = url.rsplit("v=", 1)[-1]
    variante = vid if vid in media_sintetici.VARIANTI else ID_FINTI.get(vid)
    altezza = re.search(r"height<=(\d+)", formato or "")
    if variante and altezza and int(altezza.group(1)) <= 480:
        return "h264"
    if variante and altezza and int(altezza.group(1)) <= 720:
        return "vp9"
    return variante


class YdlFinto:
    """Rimpiazza `yt_dlp.YoutubeDL` (quindi anche `crea_ydl`)."""

    def __init__(self, opts=None):
        self.opts = opts or {}

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def extract_info(self, url: str, download: bool = False) -> dict:
        variante = _variante(url, self.opts.get("format"))
        if not variante:
            return None
        s = media_sintetici.sorgente(variante)
        video = {"url": str(s["video"]), "ext": s["video"].suffix[1:], "vcodec": s["vcodec"],
                 "acodec": "none", "width": 640, "height": 360, "fps": media_sintetici.FPS}
        audio = {"url": str(s["audio"]), "ext": s["audio"].suffix[1:], "vcodec": "none", "acodec": s["acodec"]}
        return {"id": url.rsplit("v=", 1)[-1], "title": f"Video di prova ({variante})",
                "uploader": "Canale di prova", "channel_id": "UCprova", "duration": media_sintetici.DURATA,
                "requested_formats": [video, audio]}

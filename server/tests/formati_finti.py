"""
formati_finti.py — i formati di `youtube_finto` e la loro selezione.

Il server sceglie i flussi di /api/mux in locale, sulla lista `formats` di
un'estrazione già fatta (`formati_mux` in ytdlp/estrazione.py, con
`build_format_selector` e `_select_formats` di yt-dlp). Qui la stessa
regola di sempre del finto: fino a 480p la variante H.264, a 720p la VP9,
sopra quella dell'id — così un cambio di qualità cambia codec, come su
YouTube.
"""
import re

import media_sintetici


def scegli(base: str, formato: str) -> str:
    """Variante da servire per un video di variante `base` e il selettore `formato`."""
    altezza = re.search(r"height<=(\d+)", formato or "")
    if altezza and int(altezza.group(1)) <= 480:
        return "h264"
    if altezza and int(altezza.group(1)) <= 720:
        return "vp9"
    return base


def flussi(variante: str) -> list:
    """[video, audio] della variante, come i dizionari formato di yt-dlp."""
    s = media_sintetici.sorgente(variante)
    video = {"url": str(s["video"]), "ext": s["video"].suffix[1:], "vcodec": s["vcodec"], "acodec": "none",
             "width": 640, "height": 360, "fps": media_sintetici.FPS, "_variante": variante}
    audio = {"url": str(s["audio"]), "ext": s["audio"].suffix[1:], "vcodec": "none", "acodec": s["acodec"],
             "_variante": variante}
    return [video, audio]


def formati(base: str) -> list:
    """La lista `formats` di un'estrazione: le varianti che `scegli` può dare."""
    out = []
    for variante in dict.fromkeys(("h264", "vp9", base)):
        out += [{**f, "_base": variante == base} for f in flussi(variante)]
    return out


class SelezioneFinta:
    """I due metodi di `YoutubeDL` che usa `formati_mux`."""

    def build_format_selector(self, spec: str) -> str:
        return spec

    def _select_formats(self, formats: list, spec: str) -> list:
        base = next((f["_variante"] for f in formats if f.get("_base")), None)
        if not base:
            return []
        scelta = [f for f in formats if f["_variante"] == scegli(base, spec)]
        return [{"requested_formats": scelta}]

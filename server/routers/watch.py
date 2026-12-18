"""watch.py — metadati del video (pagina /watch) e sottotitoli."""
import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from auth.errors import LimiteYouTube
from dirette.formati import campi_diretta
from ytdlp.helpers import _estrai_video, in_executor

router = APIRouter()

# YouTube traduce automaticamente in ~150 lingue: senza filtro il menu
# sarebbe illeggibile. Nomi leggibili per i codici lingua più comuni — il
# fallback (codice in maiuscolo) copre quelli rari.
_LANGUAGE_NAMES = {
    "it": "Italiano", "en": "Inglese", "en-US": "Inglese (US)", "en-GB": "Inglese (UK)",
    "es": "Spagnolo", "es-419": "Spagnolo (America Latina)", "pt": "Portoghese", "pt-BR": "Portoghese (Brasile)",
    "fr": "Francese", "de": "Tedesco", "ru": "Russo", "ja": "Giapponese", "ko": "Coreano",
    "zh-Hans": "Cinese (semplificato)", "zh-Hant": "Cinese (tradizionale)", "ar": "Arabo",
    "hi": "Hindi", "nl": "Olandese", "pl": "Polacco", "tr": "Turco", "sv": "Svedese",
    "el": "Greco", "cs": "Ceco", "ro": "Rumeno", "hu": "Ungherese", "uk": "Ucraino",
    "id": "Indonesiano", "vi": "Vietnamita", "th": "Thailandese", "fi": "Finlandese",
    "da": "Danese", "no": "Norvegese", "he": "Ebraico", "bg": "Bulgaro", "sk": "Slovacco",
    "hr": "Croato", "sr": "Serbo", "ca": "Catalano",
}


@router.get("/api/watch/{video_id}")
async def watch(video_id: str):
    """
    Metadati del video (titolo, canale, descrizione, durata...) per la pagina
    video. Nessun URL di stream: la riproduzione passa da /api/mux (le
    dirette da /api/live, vedi dirette/).
    """
    try:
        # yt-dlp è configurato con ignoreerrors, quindi un video non
        # estraibile (rimosso, privato...) dà `None` invece di sollevare.
        info = await in_executor(_estrai_video, video_id, None, True)
        if not info or not info.get("title"):
            raise HTTPException(404, "Video non trovato o non disponibile")
        return {
            "id": info.get("id"),
            "title": info.get("title"),
            # Il troncamento resta (certe descrizioni sono crediti chilometrici
            # che non ha senso spedire al frontend), ma 500 caratteri tagliavano
            # via anche le descrizioni normali con capitoli e link.
            "description": (info.get("description") or "")[:5000],
            "channel": info.get("uploader"),
            "channel_id": info.get("channel_id"),
            "duration": info.get("duration"),
            "views": info.get("view_count"), "likes": info.get("like_count"),
            "thumbnail": f"https://i.ytimg.com/vi/{video_id}/maxresdefault.jpg",
            "published": info.get("upload_date"),
            "tags": info.get("tags", [])[:10],
            "subscribers": info.get("channel_follower_count"),
            "chapters": _capitoli(info),
            # live_status, concurrent_view_count, release_timestamp.
            **campi_diretta(video_id, info),
        }
    except (HTTPException, LimiteYouTube):
        raise   # LimiteYouTube: 429/503 spiegato, vedi core/errori_youtube.py
    except Exception as ex:
        raise HTTPException(500, str(ex))


def _capitoli(info: dict) -> list:
    """Capitoli del video, se YouTube li espone. Arrivano gratis dalla stessa
    estrazione (yt-dlp li mette in info['chapters'] da initial_data): niente
    richieste in più. Lista vuota per i video che non ne hanno."""
    voci = info.get("chapters") or []
    return [{"start": int(c.get("start_time") or 0), "title": (c.get("title") or "").strip()}
            for c in voci[:100] if c.get("title")]


def _subtitle_tracks(info: dict) -> dict:
    """Unione sottotitoli manuali (priorità, se presenti) + automatici, solo lingue con formato vtt."""
    subs = info.get("subtitles") or {}
    auto = info.get("automatic_captions") or {}
    merged = {}
    for lang in set(subs) | set(auto):
        tracks = subs.get(lang) or auto.get(lang) or []
        if any(t.get("ext") == "vtt" for t in tracks):
            merged[lang] = {"tracks": tracks, "auto": lang not in subs}
    return merged


@router.get("/api/subtitles/{video_id}")
async def list_subtitles(video_id: str):
    """Lingue sottotitoli disponibili per il video (quasi sempre solo automatici)."""
    try:
        info = await in_executor(_estrai_video, video_id) or {}
        merged = _subtitle_tracks(info)
        languages = sorted(
            [
                {"code": lang, "name": _LANGUAGE_NAMES.get(lang, lang), "auto": v["auto"]}
                for lang, v in merged.items()
                if lang in _LANGUAGE_NAMES or not v["auto"]
            ],
            key=lambda x: (x["auto"], x["name"]),
        )
        return {"languages": languages}
    except Exception as ex:
        return {"languages": [], "error": str(ex)}


@router.get("/api/subtitles/{video_id}/{lang}.vtt")
async def get_subtitle_vtt(video_id: str, lang: str):
    """Proxy del sottotitolo WebVTT — evita problemi di CORS puntando il <track> direttamente a YouTube."""
    try:
        info = await in_executor(_estrai_video, video_id) or {}
        merged = _subtitle_tracks(info)
        entry = merged.get(lang)
        if not entry:
            raise HTTPException(404, "Lingua non disponibile per questo video")
        url = next(t["url"] for t in entry["tracks"] if t.get("ext") == "vtt")
        async with httpx.AsyncClient() as client:
            r = await client.get(url, timeout=15)
            r.raise_for_status()
        # Access-Control-Allow-Origin: * serve al Chromecast — il receiver
        # scarica i track sottotitolo side-loaded con una fetch che, a
        # differenza del flusso <video>, applica il CORS. È testo di
        # sottotitoli pubblici su una GET di sola lettura: aprirlo non allarga
        # la superficie (la guardia blocca_scritture_esterne copre solo le
        # scritture). Vedi CastRemote / api.castSubtitleUrl.
        return Response(content=r.content, media_type="text/vtt",
                        headers={"Access-Control-Allow-Origin": "*"})
    except HTTPException:
        raise
    except Exception as ex:
        raise HTTPException(500, str(ex))

"""
Stato della diretta nelle schede dei canali (badge LIVE).

Le schede `lockupViewModel` (pagina canale, home, iscrizioni, correlati)
possono arrivare da yt-dlp senza `live_status`: in modalità flat, senza le
opzioni del server, la scheda /streams di un canale dà le dirette in corso con
`live_status`, `duration` e `view_count` tutti `None`; con le opzioni del
server `live_status` c'è ma gli spettatori no (yt-dlp 2026.03.17). L'informazione
però c'è, nel badge sulla miniatura:

    contentImage.thumbnailViewModel.overlays[].thumbnailBottomOverlayViewModel
        .badges[].thumbnailBadgeViewModel = {text: "LIVE",
                                             badgeStyle: "THUMBNAIL_OVERLAY_BADGE_STYLE_LIVE"}

e gli spettatori nella prima riga dei metadati ("10K watching"). yt-dlp
chiede le pagine in inglese, quindi i testi non dipendono dalla lingua.

Come `patch.py`, completa solo i campi che mancano: il giorno in cui
yt-dlp lo estrarrà da sé diventa inerte. Il riconoscimento delle prime
visioni e delle dirette programmate (badge "UPCOMING"/"PREMIERE") è
indicativo: non c'era un esempio da verificare.
"""
try:
    from yt_dlp.extractor.youtube._tab import YoutubeTabBaseInfoExtractor
    from yt_dlp.utils import parse_count, traverse_obj
except ImportError as e:  # pragma: no cover
    YoutubeTabBaseInfoExtractor = None
    print(f"[ytdlp_patch] yt-dlp incompatibile, patch dirette non applicata: {e}")

_BADGE = ("contentImage", "thumbnailViewModel", "overlays", ..., "thumbnailBottomOverlayViewModel",
          "badges", ..., "thumbnailBadgeViewModel")
_METADATI = ("metadata", "lockupMetadataViewModel", "metadata", "contentMetadataViewModel",
             "metadataRows", ..., "metadataParts", ..., "text", "content", {str})


def _stato_diretta(view_model: dict):
    """`is_live`, `is_upcoming` o None, dai badge sulla miniatura."""
    for badge in traverse_obj(view_model, (*_BADGE, {dict})) or []:
        testo = str(badge.get("text") or "").upper()
        if badge.get("badgeStyle") == "THUMBNAIL_OVERLAY_BADGE_STYLE_LIVE" or testo == "LIVE":
            return "is_live"
        if testo in ("UPCOMING", "PREMIERE"):
            return "is_upcoming"
    return None


def _con_stato_diretta(self, view_model, originale):
    """Completa `live_status` e gli spettatori, ciascuno solo se manca."""
    entry = originale(self, view_model)
    if not isinstance(entry, dict):
        return entry
    entry["live_status"] = entry.get("live_status") or _stato_diretta(view_model)
    if entry["live_status"] in ("is_live", "is_upcoming") and not entry.get("concurrent_view_count"):
        spettatori = next((t for t in traverse_obj(view_model, _METADATI) or [] if "watching" in t), None)
        entry["concurrent_view_count"] = parse_count(spettatori) if spettatori else None
    return entry


def applica_patch_dirette():
    """Avvolge l'estrattore delle schede `lockupViewModel`. Una volta, all'avvio."""
    if YoutubeTabBaseInfoExtractor is None:
        return
    attuale = YoutubeTabBaseInfoExtractor._extract_lockup_view_model
    if getattr(attuale, "_ytproxy_dirette", False):
        return

    def _extract_lockup_view_model(self, view_model):
        return _con_stato_diretta(self, view_model, attuale)

    _extract_lockup_view_model._ytproxy_dirette = True
    # Il segno della patch delle collaborazioni resta: sotto c'è ancora lei.
    _extract_lockup_view_model._ytproxy_patched = getattr(attuale, "_ytproxy_patched", False)
    YoutubeTabBaseInfoExtractor._extract_lockup_view_model = _extract_lockup_view_model

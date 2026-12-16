"""
server_finto.py — il server vero, ma senza YouTube: lo avvia Playwright
(frontend/playwright.config.js) per i test nel browser.

    .venv/bin/python server/tests/server_finto.py      # porta YTPROXY_PORT, 8098

- yt-dlp è sostituito da `youtube_finto` (video `ID_FINTI`, 60 s di lampi e bip);
- SponsorBlock risponde con `SEGMENTI` per i video "spons…": una
  sponsorizzazione (saltata di default) e un'intro (saltata perché
  `PREFERENZE` lo chiede); per gli altri nessun segmento;
- dati in una cartella temporanea nuova a ogni avvio: niente cronologia o
  posizioni salvate da un giro precedente (la ripresa dal punto lasciato
  sposterebbe l'inizio del video).
"""
import os
import sys
import tempfile
from pathlib import Path

os.environ["YTPROXY_DATA"] = tempfile.mkdtemp(prefix="ytproxy-e2e-")
QUI = Path(__file__).resolve().parent
sys.path[:0] = [str(QUI.parent), str(QUI)]

import yt_dlp  # noqa: E402

from youtube_finto import ID_FINTI, YdlFinto  # noqa: E402

yt_dlp.YoutubeDL = YdlFinto

# Istanti scelti lontani dai salti degli scenari, e con eventi dentro e
# subito dopo: se il salto atterra male, il primo lampo dopo lo dice.
SEGMENTI = [
    {"start": 3.0, "end": 6.5, "category": "intro", "uuid": "intro-prova"},
    {"start": 40.0, "end": 46.0, "category": "sponsor", "uuid": "sponsor-prova"},
]
# `autoplay` resta acceso (il predefinito): decide se un video aperto parte da
# solo. Il test che lo spegne (riproduzione-avvio.spec.js) lo rimette a posto.
PREFERENZE = {"sponsorCategories": {"intro": "salta"}, "resume": False}


async def _segmenti_finti(video_id: str) -> list:
    return [dict(s) for s in SEGMENTI] if video_id in ID_FINTI and video_id.startswith("spons") else []


def avvia():
    import uvicorn
    from auth import prefs
    from auth.state import state
    from main import app
    from routers import sponsorblock
    sponsorblock._scarica = _segmenti_finti
    prefs.update_prefs(state, PREFERENZE)
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("YTPROXY_PORT", 8098)), log_level="warning")


if __name__ == "__main__":
    avvia()

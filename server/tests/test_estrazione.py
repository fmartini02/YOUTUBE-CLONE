"""
Estrazione condivisa (ytdlp/estrazione.py, issue #26): all'apertura di un
video /api/watch, /api/mux e /api/subtitles arrivano insieme e devono pagare
una sola estrazione yt-dlp; un cambio di qualità sceglie un altro formato
sulla stessa estrazione, senza rifarla.
"""
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from youtube_finto import YdlFinto


@pytest.fixture
def conta_estrazioni(client, monkeypatch):
    """Conta le estrazioni vere; ognuna dura 0,3 s, come una lenta su YouTube."""
    from ytdlp import estrazione
    contatore = {"n": 0}
    lock = threading.Lock()

    def lenta(video_id, format_selector=None):
        with lock:
            contatore["n"] += 1
        time.sleep(0.3)
        return YdlFinto().extract_info(f"https://www.youtube.com/watch?v={video_id}")
    monkeypatch.setattr(estrazione, "_estrai_video", lenta)
    return contatore


def test_richieste_insieme_una_estrazione(conta_estrazioni):
    from ytdlp.estrazione import info_video
    with ThreadPoolExecutor(4) as pool:
        risultati = list(pool.map(info_video, ["provaAV1xxx"] * 4))
    assert conta_estrazioni["n"] == 1
    assert all(r is risultati[0] for r in risultati)


def test_cambio_qualita_senza_nuova_estrazione(conta_estrazioni):
    from routers.streaming import _mux_formats
    alta = _mux_formats("provaAV1xxx", "best", False)
    bassa = _mux_formats("provaAV1xxx", "360", False)
    assert conta_estrazioni["n"] == 1
    assert alta[0] != bassa[0], "a 360p il finto serve la variante H.264"

"""
test_mux_flusso.py — forma del flusso di /api/mux, quella da cui dipende il
non bloccarsi del player: parte non dopo il punto chiesto (sennò il playhead
aspetta dati che non arrivano), non ha buchi (il `<video>` resterebbe a
bufferare), arriva fino alla fine (sennò il video "finisce" prima), e
dichiara negli header i codec esatti (sennò MSE rifiuta il SourceBuffer).
"""
import pytest

import analisi
import media_sintetici
from verifiche import buco_massimo

# Due fotogrammi a 25 fps, con margine: oltre, il browser vede un buco.
BUCO_VIDEO_MAX = 0.085
# Un pacchetto Opus/AAC dura 20-21 ms: oltre il doppio è un buco udibile.
BUCO_AUDIO_MAX = 0.045
# Il primo fotogramma può stare un po' dopo il punto chiesto: i 2 B-frame
# dell'H.264 (80 ms) o il pre-skip dell'Opus (7 ms). Il player lo regge
# (`partenzaNelBuffer` in mseStream.js porta il playhead all'inizio del
# buffer): oltre, salterebbe contenuto visibile.
RITARDO_PARTENZA_MAX = 0.1
BUG_AUDIO_STIRATO = (
    "SOSPETTO: timeline relativa H.264, il primo pacchetto audio è a 0 e il secondo a "
    "0.10 s (0.16 dopo un salto): il muxer 'stira' il primo campione (vedi mux_stream in "
    "streaming.py) e un lettore che lo suona per la sua durata vera anticipa l'audio.")
CODEC_ATTESI = {"h264": "avc1.64001e,mp4a.40.2", "av1": "av01.0.04M.08,opus", "vp9": "vp09.00.21.08,opus"}


@pytest.mark.parametrize("variante", media_sintetici.VARIANTI)
@pytest.mark.parametrize("tempi", ["sorgente", ""])
@pytest.mark.parametrize("start", [0, 7.3, 30.79, 55.0])
def test_continuo_fino_alla_fine(variante, tempi, start, scarica, request):
    if variante == "h264" and not tempi:
        request.applymarker(pytest.mark.xfail(strict=True, reason=BUG_AUDIO_STIRATO))
    file, header = scarica(variante, start=start, tempi=tempi)
    origine = 0.0 if tempi else float(header["x-mux-start"])
    video, audio = analisi.pacchetti(file, "v:0"), analisi.pacchetti(file, "a:0")
    assert video[0][1], "il flusso non comincia da un keyframe"
    assert video[0][0] + origine <= start + RITARDO_PARTENZA_MAX, "il video parte dopo il punto chiesto"
    assert audio[0][0] + origine <= start + 0.03, "l'audio parte dopo il punto chiesto"
    assert buco_massimo(video) <= BUCO_VIDEO_MAX
    assert buco_massimo(audio) <= BUCO_AUDIO_MAX
    fine = media_sintetici.DURATA - 0.1
    assert video[-1][0] + origine >= fine and audio[-1][0] + origine >= fine, "flusso troncato"


@pytest.mark.parametrize("variante", media_sintetici.VARIANTI)
def test_header_per_mse(variante, scarica):
    """Codec esatti per il SourceBuffer; dopo un salto relativo l'audio diventa AAC."""
    _, header = scarica(variante, tempi="sorgente")
    assert header["x-mux-codecs"] == CODEC_ATTESI[variante]
    assert header["accept-ranges"] == "none"
    _, header = scarica(variante, start=20)
    assert header["x-mux-codecs"].split(",") == [CODEC_ATTESI[variante].split(",")[0], "mp4a.40.2"]


@pytest.mark.parametrize("percorso", ["/api/mux/nonesiste", "/api/download/nonesiste"])
def test_video_inesistente(client, percorso):
    """Issue #40: yt-dlp dà `None` (inesistente, privato, rimosso) → 404 con
    una frase per l'utente, non 500 con l'eccezione Python nel `detail`."""
    r = client.get(percorso, params={"tempi": "sorgente"})
    assert r.status_code == 404
    assert "non disponibile" in r.json()["detail"]

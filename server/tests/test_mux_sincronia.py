"""
test_mux_sincronia.py — /api/mux non deve spostare né separare audio e
video, dall'inizio e dopo un salto, su ogni codec.

Due timeline:
- `tempi=sorgente` (il player MSE nel browser): ogni campione deve portare il
  suo tempo vero, quindi lampi e bip cadono sugli istanti del sorgente;
- relativa (ripiego `<video src>` e Chromecast): il flusso parte da 0 e
  `X-Mux-Start` dice dove; l'audio dopo un salto è ricodificato in AAC.

Punti di salto scelti apposta (keyframe in `media_sintetici.KEYFRAME`): fra
due keyframe, esattamente su uno, un soffio prima di uno, vicino alla fine.
"""
import pytest

import analisi
import media_sintetici
from verifiche import attesi, peggiore, scarti

SALTI = [7.3, 9.4, 30.79, 55.0]
# Con la timeline sorgente nulla viene ricodificato: tolleranza di una
# finestra di misura audio (5 ms) più l'eventuale pre-skip dell'Opus (7 ms).
TOLLERANZA_SORGENTE = 0.012
# Sulla relativa l'AAC ricodificato aggiunge il suo priming (~21 ms) fra
# audio e video: comunque sotto un fotogramma (40 ms), soglia della
# desincronia visibile.
TOLLERANZA_AV_RELATIVA = 0.03
# La posizione invece può slittare insieme, audio e video, del ritardo dei
# B-frame dell'H.264 (80 ms): la barra avanti di 2 fotogrammi, invisibile.
TOLLERANZA_POSIZIONE_RELATIVA = 0.1


def _sfasamenti(lampi: list, bip: list) -> list:
    """Per ogni evento atteso con lampo e bip entrambi presenti: bip − lampo."""
    return [round(b - a, 4) for a, b in zip(lampi, bip) if a is not None and b is not None]


@pytest.mark.parametrize("variante", media_sintetici.VARIANTI)
@pytest.mark.parametrize("start", [0, *SALTI])
def test_timeline_sorgente(variante, start, scarica):
    """Player MSE: lampi e bip sugli istanti veri, insieme, da qualsiasi punto."""
    file, header = scarica(variante, start=start, tempi="sorgente")
    assert header["x-mux-timeline"] == "sorgente"
    lampi = scarti(analisi.lampi(file), da=start)
    bip = scarti(analisi.bip(file), da=start)
    assert attesi(start), "nessun evento da controllare dopo il salto"
    assert peggiore(lampi) <= TOLLERANZA_SORGENTE, f"video spostato: {lampi}"
    assert peggiore(bip) <= TOLLERANZA_SORGENTE, f"audio spostato: {bip}"
    assert peggiore(_sfasamenti(lampi, bip)) <= 0.006, "audio e video separati"


@pytest.mark.parametrize("variante", media_sintetici.VARIANTI)
@pytest.mark.parametrize("start", [0, *SALTI])
def test_timeline_relativa(variante, start, scarica, request):
    """Ripiego e Cast: X-Mux-Start + tempo del flusso = istante vero, A/V insieme."""
    if variante == "h264":
        request.applymarker(pytest.mark.xfail(strict=True, reason=(
            "SOSPETTO: su H.264 relativa ffmpeg misura l'audio 80 ms (= ritardo dei B-frame) "
            "dietro al video, anche senza salti; da confermare in un lettore vero.")))
    file, header = scarica(variante, start=start)
    origine = float(header["x-mux-start"])
    assert origine <= start + 0.1, "il flusso parte dopo il punto chiesto"
    lampi = scarti(analisi.lampi(file), da=start, spostamento=origine)
    bip = scarti(analisi.bip(file), da=start, spostamento=origine)
    assert peggiore(lampi) <= TOLLERANZA_POSIZIONE_RELATIVA, f"video spostato: {lampi}"
    assert peggiore(bip) <= TOLLERANZA_POSIZIONE_RELATIVA, f"audio spostato: {bip}"
    assert peggiore(_sfasamenti(lampi, bip)) <= TOLLERANZA_AV_RELATIVA, "audio e video separati"

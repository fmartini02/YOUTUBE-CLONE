"""
test_sorgenti.py — i media finti sono il metro di tutti gli altri test: se
un ffmpeg diverso cambiasse i ritardi di codifica (vedi ANTICIPO in
`media_sintetici.py`), ogni misura successiva sarebbe sbagliata in silenzio.
"""
import pytest

import analisi
import media_sintetici
from verifiche import peggiore, scarti


@pytest.mark.parametrize("variante", media_sintetici.VARIANTI)
def test_sorgente_esatto(variante, riferimento):
    """Nel sorgente lampi e bip cadono esattamente sul calendario degli eventi."""
    assert len(riferimento[variante]["lampi"]) == len(media_sintetici.EVENTI)
    assert peggiore(scarti(riferimento[variante]["lampi"], da=-1)) <= 0.001
    assert peggiore(scarti(riferimento[variante]["bip"], da=-1)) <= 0.006


@pytest.mark.parametrize("variante", media_sintetici.VARIANTI)
def test_keyframe_irregolari(variante):
    """I keyframe ci sono e sono distanziati in modo irregolare, come su YouTube."""
    chiavi = [t for t, k in analisi.pacchetti(media_sintetici.sorgente(variante)["video"]) if k]
    distanze = {round(b - a, 2) for a, b in zip(chiavi, chiavi[1:])}
    assert len(chiavi) >= len(media_sintetici.KEYFRAME)
    assert len(distanze) > 3

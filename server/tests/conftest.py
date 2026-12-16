"""
conftest.py — base comune dei test del server.

- `YTPROXY_DATA` punta a una cartella temporanea PRIMA di importare il
  server: i test non toccano mai `data/` vero (cookie, token, cronologia).
- `client`: l'app FastAPI vera, con yt-dlp sostituito da `youtube_finto` e
  le cache di `streaming.py` e `ytdlp/estrazione.py` svuotate a ogni test (un URL o un keyframe
  rimasti da un test precedente nasconderebbero un errore).
- `riferimento`: lampi e bip misurati sul sorgente stesso, la "verità"
  con cui confrontare l'uscita di /api/mux (vedi `media_sintetici.py`).
- `scarica`: GET su /api/mux salvato su file, con gli header della risposta.
"""
import os
import tempfile

os.environ["YTPROXY_DATA"] = tempfile.mkdtemp(prefix="ytproxy-test-")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import analisi  # noqa: E402
import media_sintetici  # noqa: E402
from youtube_finto import YdlFinto  # noqa: E402


@pytest.fixture
def client(monkeypatch):
    import yt_dlp
    from main import app
    from routers import streaming
    from ytdlp import estrazione
    # `crea_ydl` legge `yt_dlp.YoutubeDL` a ogni chiamata: così il finto vale
    # ovunque (estrazione condivisa, scelta dei formati), non in un solo modulo.
    monkeypatch.setattr(yt_dlp, "YoutubeDL", YdlFinto)
    streaming._mux_fmt_cache.clear()
    streaming._keyframe_cache.clear()
    estrazione._cache.clear()
    # Senza `with`: niente evento di startup, quindi niente scheduler delle
    # iscrizioni né feed dei cookie che provino a parlare con YouTube.
    return TestClient(app)


@pytest.fixture(scope="session")
def riferimento():
    """{variante: {"lampi": [...], "bip": [...]}} misurati sui sorgenti."""
    out = {}
    for variante in media_sintetici.VARIANTI:
        s = media_sintetici.sorgente(variante)
        out[variante] = {"lampi": analisi.lampi(s["video"]), "bip": analisi.bip(s["audio"])}
    return out


@pytest.fixture
def scarica(client, tmp_path):
    """`scarica(variante, **parametri)` → (percorso del file, header della risposta)."""
    def _scarica(variante: str, **parametri):
        risposta = client.get(f"/api/mux/{variante}", params=parametri)
        assert risposta.status_code == 200, risposta.text
        percorso = tmp_path / f"{variante}-{len(list(tmp_path.iterdir()))}.mp4"
        percorso.write_bytes(risposta.content)
        return percorso, risposta.headers
    return _scarica

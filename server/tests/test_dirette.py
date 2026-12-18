"""
test_dirette.py — le dirette in HLS (server/dirette/, routers/live.py), offline.

Niente YouTube: le playlist sono scritte qui come quelle di una diretta vera
(segmenti da 5 s, URL googlevideo lunghi) e googlevideo è un MockTransport
di httpx. Si controlla la finestra accorciata con i numeri di sequenza che
avanzano, la master nelle due forme che YouTube dà, e il segmento scaduto
(403) rinnovato senza che il client se ne accorga.
"""
import httpx

from dirette import playlist
from dirette.formati import playlist_master
from routers import live

GV = "https://rr1---sn-test.googlevideo.com/videoplayback/id/{n}/sq/{sq}/file/seg.ts"


def _playlist_youtube(primo: int, quanti: int, versione: int = 0) -> str:
    """Playlist variante come quella di YouTube, con una discontinuità al segmento 5."""
    righe = ["#EXTM3U", "#EXT-X-VERSION:3", "#EXT-X-TARGETDURATION:5",
             f"#EXT-X-MEDIA-SEQUENCE:{primo}", "#EXT-X-DISCONTINUITY-SEQUENCE:7"]
    for i in range(quanti):
        righe += ["#EXT-X-DISCONTINUITY"] if i == 5 else []
        righe += ["#EXTINF:5.0,", GV.format(n=versione, sq=primo + i)]
    return "\n".join(righe) + "\n"


def test_finestra_e_sequenze():
    """Restano gli ultimi FINESTRA_SEGMENTI, con MEDIA- e DISCONTINUITY-SEQUENCE spostate."""
    quanti = playlist.FINESTRA_SEGMENTI + 40
    testo = playlist.riscrivi_variante(_playlist_youtube(1000, quanti), "abcdefghijk", "95")
    righe = testo.splitlines()
    segmenti = [r for r in righe if not r.startswith("#")]
    assert len(segmenti) == playlist.FINESTRA_SEGMENTI
    assert "#EXT-X-MEDIA-SEQUENCE:1040" in righe
    assert "#EXT-X-DISCONTINUITY-SEQUENCE:8" in righe   # la discontinuità tolta conta
    assert segmenti[0] == "seg/95/1040.ts" and segmenti[-1] == f"seg/95/{1000 + quanti - 1}.ts"
    assert playlist.url_segmento("abcdefghijk", "95", 1040) == GV.format(n=0, sq=1040)
    assert playlist.url_segmento("abcdefghijk", "95", 1000) is None   # fuori finestra: mai registrato


def test_master_uniti_e_separati():
    """Qualità con l'audio dentro, oppure video più la traccia audio migliore come EXT-X-MEDIA."""
    uniti = {"95": {"url": "u", "width": 1280, "height": 720, "tbr": 2500, "vcodec": "avc1.4d401f", "acodec": "mp4a.40.2"},
             "91": {"url": "u", "width": 256, "height": 144, "tbr": 290, "vcodec": "avc1.4d400c", "acodec": "mp4a.40.5"}}
    righe = playlist_master(uniti).splitlines()
    assert [r for r in righe if not r.startswith("#")] == ["91.m3u8", "95.m3u8"]
    assert not any(r.startswith("#EXT-X-MEDIA:") for r in righe)
    separati = {"232": {"url": "u", "width": 1280, "height": 720, "tbr": 2000, "vcodec": "avc1.4d401f", "acodec": "none"},
                "233": {"url": "u", "tbr": 48, "vcodec": "none", "acodec": "mp4a.40.5"},
                "234": {"url": "u", "tbr": 128, "vcodec": "none", "acodec": "mp4a.40.2"}}
    testo = playlist_master(separati)
    assert 'GROUP-ID="audio"' in testo and 'URI="234.m3u8"' in testo and "\n232.m3u8\n" in testo
    assert 'CODECS="avc1.4d401f,mp4a.40.2"' in testo and "BANDWIDTH=2128000" in testo


def test_segmento_scaduto_rinnovato(client, monkeypatch):
    """403 sul segmento: si rinnovano i formati, si rilegge la playlist e il client riceve i byte."""
    vid, rinnovi = "zyxwvutsrqp", []
    formati = {"95": {"url": "https://rr1---sn-test.googlevideo.com/playlist/95.m3u8", "vcodec": "avc1", "acodec": "mp4a"}}

    def formati_hls(video_id, rinnova=False):
        rinnovi.append(rinnova)
        return formati

    def googlevideo(richiesta):
        if richiesta.url.path.endswith(".m3u8"):   # la playlist ora porta gli URL nuovi (versione 1)
            return httpx.Response(200, text=_playlist_youtube(2000, 10, versione=1))
        scaduto = "/id/0/" in richiesta.url.path
        return httpx.Response(403 if scaduto else 200, content=b"" if scaduto else b"\x47segmento")

    monkeypatch.setattr(live, "formati_hls", formati_hls)
    monkeypatch.setattr(live, "_client", httpx.AsyncClient(transport=httpx.MockTransport(googlevideo)))
    playlist.riscrivi_variante(_playlist_youtube(2000, 10), vid, "95")
    r = client.get(f"/api/live/{vid}/seg/95/2003.ts")
    assert r.status_code == 200 and r.content == b"\x47segmento"
    assert r.headers["content-type"] == "video/mp2t" and True in rinnovi
    assert client.get(f"/api/live/{vid}/seg/95/9999.ts").status_code == 404   # mai visto: niente proxy aperto

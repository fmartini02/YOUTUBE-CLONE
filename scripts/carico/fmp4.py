"""
fmp4.py — legge al volo l'MP4 frammentato di /api/mux e dice quanti secondi
di media sono arrivati, senza tenere in memoria i dati (gli `mdat` vengono
saltati byte per byte).

Serve a simulare il player: il buffer di un player si misura in secondi di
video, non in byte, e i byte al secondo cambiano da video a video (i finti
dei test sono 640x360 quasi neri, un 1080p vero pesa cento volte tanto).

Come: `moov` dà la timescale di ogni traccia (`trak/mdia/mdhd`, in ordine di
track id, come le scrive ffmpeg); ogni `moof` porta in `traf/tfdt` l'istante
di partenza del suo frammento. Quando arriva il `moof` N il frammento N-1 è
arrivato tutto, quindi il media disponibile arriva fino al `tfdt` di N. Si
guarda la traccia 1 (il video: ffmpeg mette prima l'input video).
"""
import struct

_DA_LEGGERE = (b"moov", b"moof")


def _testa(dati: bytes):
    """(taglia, tipo, byte di intestazione) della scatola all'inizio di `dati`, o None se mancano byte."""
    if len(dati) < 8:
        return None
    taglia, tipo = struct.unpack(">I4s", dati[:8])
    testa = 8
    if taglia == 1:
        if len(dati) < 16:
            return None
        taglia, testa = struct.unpack(">Q", dati[8:16])[0], 16
    if taglia and taglia < testa:
        raise ValueError(f"scatola MP4 rotta: {tipo!r} di {taglia} byte")
    return taglia, tipo, testa


def _cerca(dati: bytes, percorso: list):
    """Contenuto di ogni scatola che segue `percorso` (es. [b"trak", b"mdia", b"mdhd"])."""
    i = 0
    while i + 8 <= len(dati):
        taglia, tipo, testa = _testa(dati[i:i + 16])
        taglia = taglia or len(dati) - i
        if tipo == percorso[0]:
            corpo = dati[i + testa:i + taglia]
            if len(percorso) == 1:
                yield corpo
            else:
                yield from _cerca(corpo, percorso[1:])
        i += taglia


def _analizza(tipo: bytes, corpo: bytes, lettore) -> None:
    """Aggiorna `lettore` con un `moov` (timescale) o un `moof` (istante del frammento)."""
    if tipo == b"moov":
        for traccia, mdhd in enumerate(_cerca(corpo, [b"trak", b"mdia", b"mdhd"]), 1):
            pos = 4 + (16 if mdhd[0] == 1 else 8)
            lettore.scale[traccia] = struct.unpack(">I", mdhd[pos:pos + 4])[0]
        return
    for traf in _cerca(corpo, [b"traf"]):
        tfhd, tfdt = next(_cerca(traf, [b"tfhd"]), None), next(_cerca(traf, [b"tfdt"]), None)
        if not tfhd or not tfdt or struct.unpack(">I", tfhd[4:8])[0] != 1 or 1 not in lettore.scale:
            continue
        grezzo = struct.unpack(">Q", tfdt[4:12])[0] if tfdt[0] == 1 else struct.unpack(">I", tfdt[4:8])[0]
        istante = grezzo / lettore.scale[1]
        if lettore.primo is None:
            lettore.primo = istante
        lettore.secondi = istante - lettore.primo


class LettoreFmp4:
    """`nutri(pezzo)` a ogni blocco ricevuto; `secondi` = media arrivato per intero."""

    def __init__(self):
        self.scale, self.primo, self.secondi = {}, None, 0.0
        self._buf, self._salta = bytearray(), 0

    def nutri(self, pezzo: bytes) -> None:
        self._buf += pezzo
        while self._buf:
            if self._salta:
                n = min(self._salta, len(self._buf))
                del self._buf[:n]
                self._salta -= n
                continue
            intestazione = _testa(bytes(self._buf[:16]))
            if not intestazione:
                return
            taglia, tipo, testa = intestazione
            if tipo not in _DA_LEGGERE:
                self._salta = taglia or float("inf")
                continue
            if not taglia or len(self._buf) < taglia:
                return
            _analizza(tipo, bytes(self._buf[testa:taglia]), self)
            del self._buf[:taglia]

"""
cadenza.py — il ritmo con cui la prova apre video nuovi, per non farsi
bloccare da YouTube.

Con YouTube vero ogni video aperto costa al server più richieste a YouTube:
metadati e formati con yt-dlp, commenti, il Mix dei correlati, miniature.
Troppe in poco tempo dallo stesso IP e YouTube risponde "Sign in to confirm
you're not a bot" o 429; il server lo traduce in 503/429 con Retry-After
(server/core/errori_youtube.py) e da lì la prova misura il blocco, non il
server.

Un solo `Cadenza` per tutta la prova, condiviso dagli utenti virtuali e
dai passi:
- fra due aperture di un video nuovo passano almeno `--apertura-ogni` s
  (±30 %, per non far partire tutti nello stesso istante), chiunque le
  faccia: chi arriva prima del suo turno aspetta in coda. L'attesa NON entra
  nei tempi misurati: l'apertura si cronometra dopo il turno;
- a ogni blocco nuovo (429/503) l'intervallo raddoppia, fino a
  `MOLTIPLICATORE_MAX` volte quello scelto, e nessuno apre video nuovi per
  `--pausa-limite` s (meno, se il Retry-After del server dice che la sua
  pausa finisce prima). Le risposte buone lo riportano, piano, al valore
  scelto. I 503 che arrivano mentre la pausa è in corso sono l'eco dello
  stesso blocco: si contano, ma non allungano niente.

I salti dentro un video già aperto non passano di qui: i formati sono in
cache sul server e non chiedono niente a YouTube. Con i video finti
l'intervallo è 0: nessun freno.
"""
import asyncio
import random
import time

LIMITI = (429, 503)
MOLTIPLICATORE_MAX = 8
INTERVALLO_MINIMO_S = 5.0   # da cui raddoppiare se `--apertura-ogni` è 0


def _retry_after(risposta) -> float:
    """I secondi dell'header Retry-After (0 se manca o non è un numero)."""
    try:
        return float(risposta.headers.get("retry-after", 0))
    except ValueError:
        return 0.0


class Cadenza:
    """Il turno per aprire video nuovi e il freno dopo i blocchi di YouTube."""

    def __init__(self, intervallo: float, pausa: float):
        self.base, self.intervallo, self.pausa = intervallo, intervallo, pausa
        self.prossima, self.fine_pausa = 0.0, 0.0
        self._coda = asyncio.Lock()

    async def turno(self, limite: float) -> bool:
        """Aspetta il turno per aprire un video nuovo → False se cadrebbe dopo `limite` (fine del passo)."""
        async with self._coda:
            while (attesa := max(self.prossima, self.fine_pausa) - time.monotonic()) > 0:
                if time.monotonic() + attesa >= limite:
                    return False
                await asyncio.sleep(min(attesa, 1.0))
            self.prossima = time.monotonic() + self.intervallo * random.uniform(0.7, 1.3)
        return True

    def segnala(self, risposta, stat: dict) -> bool:
        """Guarda una risposta del server → True (contata in `stat["limiti"]`, e si frena) se YouTube lo limita."""
        if risposta.status_code not in LIMITI:
            if risposta.status_code == 200 and self.intervallo > self.base:
                self.intervallo = max(self.base, self.intervallo * 0.9)
            return False
        stat["limiti"] = stat.get("limiti", 0) + 1
        adesso = time.monotonic()
        if adesso >= self.fine_pausa:
            minimo = max(self.base, INTERVALLO_MINIMO_S)
            self.intervallo = min(max(self.intervallo, minimo) * 2, minimo * MOLTIPLICATORE_MAX)
            self.fine_pausa = adesso + min(self.pausa, _retry_after(risposta) or self.pausa)
        return True

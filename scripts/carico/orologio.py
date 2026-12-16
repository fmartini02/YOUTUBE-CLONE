"""
orologio.py — il tempo del player simulato.

La riproduzione parte quando il buffer ha `SOGLIA_AVVIO` secondi (il tempo
che ci mette è l'"avvio" di ogni apertura, misurato dalla richiesta) e da lì
avanza con l'orologio a muro. Se il player arriva in fondo al buffer prima
che arrivi altro, quel tempo è STALLO (la rotellina sullo schermo): si somma
e la posizione resta ferma all'ultimo secondo disponibile.

Lo stallo si conta all'arrivo del blocco successivo, perché è lì che si sa
quanto è durato il buco; a flusso finito non si conta (l'ultimo frammento
non finisce nei `secondi` del lettore, non è un buco vero).
"""
import time

SOGLIA_AVVIO = 1.0
STALLO_VISIBILE = 0.25


class Orologio:
    def __init__(self):
        self.t0 = time.monotonic()
        self.avvio, self.gioco, self.stallo, self.stalli = None, 0.0, 0.0, 0
        self._ultimo = None

    def avanza(self, disponibile: float, finito: bool = False) -> None:
        """Porta il player all'istante attuale, dato il media arrivato finora."""
        ora = time.monotonic()
        if self.avvio is None:
            if disponibile >= SOGLIA_AVVIO or finito:
                self.avvio, self._ultimo = ora - self.t0, ora
            return
        self.gioco += ora - self._ultimo
        self._ultimo = ora
        buco = self.gioco - disponibile
        if buco > 0 and not finito:
            self.stallo += buco
            self.stalli += buco > STALLO_VISIBILE
            self.gioco = disponibile

    def anticipo(self, disponibile: float) -> float:
        """Secondi di buffer davanti alla posizione del player."""
        return disponibile - self.gioco

"""
orologio.py — il tempo del player simulato.

La riproduzione parte quando il buffer ha `SOGLIA_AVVIO` secondi (il tempo
che ci mette è l'"avvio" di ogni apertura, misurato dalla richiesta) e da lì
avanza con l'orologio a muro, tranne durante una PAUSA. Se il player arriva
in fondo al buffer prima che arrivi altro, quel tempo è STALLO (la rotellina
sullo schermo): si somma e la posizione resta ferma all'ultimo secondo
disponibile.

Due misure distinte: `gioco` è la posizione nel flusso aperto (un salto
dentro il buffer la sposta), `visto` il tempo passato davvero a guardare
(i salti non lo toccano, pause e stalli non lo fanno crescere): è su questo
che si contano gli eventi del piano di `visione.py`.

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
        self.avvio, self.gioco, self.visto, self.stallo, self.stalli = None, 0.0, 0.0, 0.0, 0
        self._ultimo, self._pausa = None, (0.0, 0.0)

    def avanza(self, disponibile: float, finito: bool = False) -> None:
        """Porta il player all'istante attuale, dato il media arrivato finora."""
        ora = time.monotonic()
        if self.avvio is None:
            if disponibile >= SOGLIA_AVVIO or finito:
                self.avvio, self._ultimo = ora - self.t0, ora
            return
        inizio, fine = self._pausa
        passo = (ora - self._ultimo) - max(0.0, min(ora, fine) - max(self._ultimo, inizio))
        self._ultimo = ora
        self.gioco += passo
        self.visto += passo
        buco = self.gioco - disponibile
        if buco > 0:
            self.gioco = disponibile
            self.visto -= buco
            if not finito:
                self.stallo += buco
                self.stalli += buco > STALLO_VISIBILE

    def pausa(self, secondi: float) -> None:
        """Ferma la riproduzione per `secondi` da adesso (il flusso intanto continua ad arrivare)."""
        ora = time.monotonic()
        self._pausa = (ora, ora + secondi)

    def in_pausa(self) -> bool:
        return time.monotonic() < self._pausa[1]

    def anticipo(self, disponibile: float) -> float:
        """Secondi di buffer davanti alla posizione del player."""
        return disponibile - self.gioco

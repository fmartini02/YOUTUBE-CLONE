"""
visione.py — cosa fa una persona mentre guarda un video: un PIANO di eventi
deciso all'apertura, in secondi di visione (`Orologio.visto`).

- doppio tocco ±10 s (70% avanti), in media ogni `--tocco-ogni` s;
- salto con la barra in un punto a caso, ogni `--salto-ogni` s;
- pausa da 5 a 60 s, ogni `--pausa-ogni` s;
- dopo `--per-video` s in media si passa ad altro. Distribuzione esponenziale,
  come nella realtà: tanti video lasciati dopo pochi secondi, pochi visti a
  lungo (o fino in fondo: il flusso finisce prima del piano).

Come il player vero (`seekTo` in VideoPlayer/index.jsx): un salto che cade
nel buffer — fino a `INDIETRO_S` dietro (MSE_EVICT_BEHIND_S) e fino a
`--mse-s` davanti (MSE_TARGET_AHEAD_S: quel che il browser ha scaricato oltre
sta ancora nella coda del `fetch()`, non nel SourceBuffer, e non si può
mostrare) — si fa lì, senza chiedere niente al server; gli altri riaprono
/api/mux dal punto chiesto.
"""
import random

INDIETRO_S = 30
TOCCO_S = 10


def _piano(cfg) -> list:
    """[(secondi di visione, tipo, valore)] in ordine, chiuso dall'evento 'fine'."""
    totale = max(5.0, random.expovariate(1 / cfg.per_video))
    eventi = [(totale, "fine", 0.0)]
    for tipo, media in (("tocco", cfg.tocco_ogni), ("barra", cfg.salto_ogni), ("pausa", cfg.pausa_ogni)):
        t = random.expovariate(1 / media) if media > 0 else totale
        while t < totale:
            valore = (TOCCO_S if random.random() < 0.7 else -TOCCO_S) if tipo == "tocco" else random.uniform(5, 60)
            eventi.append((t, tipo, valore))
            t += random.expovariate(1 / media)
    return sorted(eventi)


class Visione:
    """Un video aperto: il piano, dove parte il flusso attuale e quanto si è già visto nei flussi prima."""

    def __init__(self, cfg, video: str):
        self.video, self.eventi, self.durata = video, _piano(cfg), 0.0
        self.base, self.visto_prima, self.prossimo = 0.0, 0.0, 0.0
        self.locali, self.pause, self.avanti, self.riaperture = 0, 0, cfg.mse_s, 0

    def applica(self, orologio, disponibile: float):
        """Esegue gli eventi ormai dovuti → None, 'riapri' (salto fuori dal buffer) o 'fine'."""
        while self.eventi and self.eventi[0][0] <= self.visto_prima + orologio.visto:
            _, tipo, valore = self.eventi.pop(0)
            if tipo == "fine":
                return "fine"
            if tipo == "pausa":
                orologio.pausa(valore)
                self.pause += 1
                continue
            durata = self.durata or 60.0   # /api/watch non ha ancora risposto
            casuale = random.uniform(0, max(0.0, durata - 15))
            bersaglio = self.base + orologio.gioco + valore if tipo == "tocco" else casuale
            relativo = min(max(0.0, bersaglio), max(0.0, durata - 1)) - self.base
            if max(0.0, orologio.gioco - INDIETRO_S) <= relativo <= min(disponibile, orologio.gioco + self.avanti) - 1:
                orologio.gioco = relativo
                self.locali += 1
                continue
            self.prossimo = self.base + relativo
            return "riapri"
        return None

    def riparti(self, orologio) -> None:
        """Il flusso si riapre da `prossimo`: quanto visto finora resta nel conto del piano."""
        self.visto_prima += orologio.visto
        self.base = self.prossimo
        self.riaperture += 1

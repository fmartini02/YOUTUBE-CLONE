"""
schermo.py — quello che si vede durante la prova: una riga di avanzamento
che si aggiorna sul posto mentre un passo gira, un riepilogo compatto alla
fine di ogni passo, i colori delle celle e la modalità `--monitor`.

Colori e righe aggiornate sul posto solo su un terminale vero (e senza
NO_COLOR): rediretto su file l'output resta testo semplice.
"""
import asyncio
import os
import shutil
import sys
import time

import sistema
from tabella import testo
from verdetto import dettagli_passo

TERMINALE = sys.stdout.isatty()
COLORI = TERMINALE and not os.environ.get("NO_COLOR")
VERDE, ROSSO, GIALLO, GRASSETTO = "32", "31", "33", "1"


def stile(cella: str, *codici: str) -> str:
    return f"\033[{';'.join(codici)}m{cella}\033[0m" if COLORI and codici else cella


def progresso(n: int, trascorso: float, durata: float, stat: dict) -> None:
    """Riga di avanzamento del passo, riscritta sul posto (solo su terminale)."""
    if not TERMINALE:
        return
    larghezza = shutil.get_terminal_size((100, 24)).columns
    pieni = int(20 * min(1.0, trascorso / durata))
    riga = (f"  {n:>3} utenti  [{'█' * pieni}{'░' * (20 - pieni)}] {trascorso:3.0f}/{durata:.0f} s"
            f"  video {stat['video']} · salti {stat['salti']}+{stat['salti_buffer']} nel buffer"
            f" · errori {stat['errori']} · API {sum(sum(m.values()) for m in stat['err_api'].values())}"
            + (f" · blocchi YouTube {stat['limiti']}" if stat["limiti"] else ""))
    print("\r\033[K" + riga[:larghezza - 1], end="", flush=True)


def riepilogo(riga: dict) -> None:
    """Una riga compatta per il passo appena finito (al posto di quella di avanzamento), e il perché se va male."""
    ok = riga["esito"] == "OK"
    larghezza = shutil.get_terminal_size((100, 24)).columns if TERMINALE else 1000
    parti = [f"apertura p95 {testo(riga['apertura p95'], 2)} s", f"salto p95 {testo(riga['salto p95'], 2)} s",
             f"stallo {testo(riga['stallo'], 1)} %", f"errori {riga['errori']}", f"API {riga['err api']}",
             f"CPU py {testo(riga['cpu py'], 0)} %", f"RAM lib {testo(riga['ram lib'], 0)} MB"]
    testo_riga = f"{'✓' if ok else '✗'} {riga['utenti']:>3} utenti  " + " · ".join(parti)
    print(("\r\033[K" if TERMINALE else "") + stile(testo_riga[:larghezza - 1], VERDE if ok else ROSSO), flush=True)
    for dettaglio in dettagli_passo(riga):
        print(stile(f"      {dettaglio}"[:larghezza - 1], GIALLO), flush=True)


def colora(chiave: str, riga: dict, cella: str) -> str:
    """Colori delle celle della tabella finale: verde/rosso l'esito, giallo/rosso quel che non va."""
    valore = riga.get(chiave)
    if chiave == "esito":
        return stile(cella, GRASSETTO, VERDE if valore == "OK" else ROSSO)
    if chiave in ("errori", "ram lib") and valore is not None and (valore > 0 if chiave == "errori" else valore < 50):
        return stile(cella, ROSSO)
    if chiave in ("err api", "stallo", "stalli") and valore:
        return stile(cella, GIALLO)
    if chiave == "cpu py" and valore is not None and valore >= 90:
        return stile(cella, GIALLO)
    return cella


async def monitor(radice) -> None:
    """Modalità --monitor: una riga di consumi ogni 2 s, fino a Ctrl+C."""
    prima = sistema.campiona(radice)
    print("     ora  CPU tot %  CPU srv %  CPU py %  RAM srv  RAM lib  swap  ffmpeg   °C")
    while True:
        await asyncio.sleep(2)
        ora = sistema.campiona(radice)
        cpu = 100 * (ora["tick_occupati"] - prima["tick_occupati"]) / max(1, ora["tick_totali"] - prima["tick_totali"])
        srv, py = ((100 * (ora[k] - prima[k]) / 2 if k in ora and k in prima else 0)
                   for k in ("cpu_server", "cpu_python"))
        print(f"{time.strftime('%H:%M:%S')} {cpu:>10.0f} {srv:>10.0f} {py:>9.0f} {ora.get('ram_server', 0):>8.0f} "
              f"{ora['ram_libera']:>8.0f} {ora['swap']:>5.0f} {ora.get('ffmpeg', 0):>7} {ora['temperatura'] or 0:>4.0f}",
              flush=True)
        prima = ora

"""
tabella.py — tabelle leggibili che si adattano alla larghezza del terminale.

Le colonne sono divise in GRUPPI (es. "Esperienza", "Server"): ogni gruppo ha
la sua etichetta sopra e un separatore verticale dagli altri. Se la tabella
intera non ci sta, si spezza in più blocchi uno sotto l'altro, tenendo
insieme i gruppi quando possibile e ripetendo in ogni blocco le colonne
FISSE (es. il numero di utenti all'inizio e l'esito alla fine), così ogni
blocco si legge da solo.

Una colonna è `(gruppo, chiave, titolo, unità, decimali)`: `decimali` None
per interi e testo. I numeri vanno a destra, con la virgola decimale; un
valore con l'attributo `pochi` vero (report.Stima) esce con un asterisco.
"""
import shutil

SPAZIO, SEPARATORE = "  ", " │ "


def testo(valore, decimali) -> str:
    """Il valore come appare nella cella: '–' se manca (None o NaN)."""
    if valore is None or (isinstance(valore, float) and valore != valore):
        return "–"
    if decimali is None or not isinstance(valore, (int, float)):
        return str(valore)
    return f"{valore:.{decimali}f}".replace(".", ",") + ("*" if getattr(valore, "pochi", False) else "")


def _gruppi(colonne: list) -> list:
    """Colonne consecutive dello stesso gruppo, in liste."""
    gruppi = []
    for c in colonne:
        if gruppi and gruppi[-1][0][0] == c[0]:
            gruppi[-1].append(c)
        else:
            gruppi.append([c])
    return gruppi


def _blocchi(colonne: list, larghezze: dict, fisse: tuple, massimo: int) -> list:
    """Le colonne divise in blocchi larghi al più `massimo`, con le fisse in testa e in coda a ognuno."""
    testa = [c for c in colonne if c[1] == fisse[0]]
    coda = [c for c in colonne if c[1] in fisse[1:]]
    costo = lambda cs: sum(larghezze[c[1]] + len(SEPARATORE) for c in testa + cs + coda)  # noqa: E731
    blocchi, attuale = [], []
    for gruppo in _gruppi([c for c in colonne if c[1] not in fisse]):
        for pezzo in ([gruppo] if costo(gruppo) <= massimo else [[c] for c in gruppo]):
            if attuale and costo(attuale + pezzo) > massimo:
                blocchi.append(attuale)
                attuale = []
            attuale += pezzo
    return [testa + b + coda for b in blocchi + ([attuale] if attuale else [])]


def _linea(gruppi: list, cella) -> str:
    return SEPARATORE.join(SPAZIO.join(cella(c) for c in g) for g in gruppi).rstrip()


def stampa(righe: list, colonne: list, fisse: tuple, colora=None, larghezza: int = 0) -> None:
    """
    Stampa `righe` (dizionari per chiave). `colora(chiave, riga, cella)` può
    restituire la cella già allineata con i colori ANSI attorno.
    """
    larghezza = larghezza or shutil.get_terminal_size((120, 24)).columns
    larghezze = {c[1]: max(len(c[2]), len(c[3]), *(len(testo(r.get(c[1]), c[4])) for r in righe)) for c in colonne}
    colora = colora or (lambda chiave, riga, cella: cella)
    for n, blocco in enumerate(_blocchi(colonne, larghezze, fisse, larghezza)):
        gruppi = _gruppi(blocco)
        spazi = [sum(larghezze[c[1]] for c in g) + len(SPAZIO) * (len(g) - 1) for g in gruppi]
        print(("\n" if n else "") + SEPARATORE.join((g[0][0] + " ").ljust(s, "─") if g[0][0] else " " * s
                                                    for g, s in zip(gruppi, spazi)).rstrip())
        print(_linea(gruppi, lambda c: c[2].rjust(larghezze[c[1]])))
        print(_linea(gruppi, lambda c: c[3].rjust(larghezze[c[1]])))
        for r in righe:
            print(_linea(gruppi, lambda c: colora(c[1], r, testo(r.get(c[1]), c[4]).rjust(larghezze[c[1]]))))

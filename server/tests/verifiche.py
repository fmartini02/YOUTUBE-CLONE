"""
verifiche.py — confronti fra quello che è uscito da /api/mux e il calendario
degli eventi di `media_sintetici.EVENTI`, condivisi dai test del server.
"""
from media_sintetici import EVENTI

# Dopo un salto il primo evento può essere tagliato a metà (il video parte
# dal keyframe, l'audio dal secondo chiesto): si guardano solo quelli che
# cominciano almeno questo margine dopo il punto di partenza.
MARGINE_TAGLIO = 0.1


def attesi(da: float = 0.0) -> list:
    """Eventi che devono comparire interi in un flusso partito da `da`."""
    return [t for t in EVENTI if t >= da + MARGINE_TAGLIO]


def scarti(misurati: list, da: float = 0.0, spostamento: float = 0.0) -> list:
    """
    Per ogni evento atteso, lo scarto in secondi dell'evento misurato più
    vicino (`spostamento` sommato ai misurati: l'X-Mux-Start della timeline
    relativa). Un evento senza nulla entro mezzo secondo vale `None`: è
    sparito, o è spostato così tanto da non essere più lui.
    """
    out = []
    for t in attesi(da):
        vicino = min((m + spostamento for m in misurati), key=lambda m: abs(m - t), default=None)
        out.append(None if vicino is None or abs(vicino - t) > 0.5 else round(vicino - t, 4))
    return out


def peggiore(scarti_: list) -> float:
    """Lo scarto più grande in valore assoluto; infinito se manca un evento."""
    if any(s is None for s in scarti_):
        return float("inf")
    return max((abs(s) for s in scarti_), default=0.0)


def buco_massimo(pacchetti: list) -> float:
    """La distanza più grande fra due pacchetti consecutivi di un flusso."""
    tempi = [p[0] for p in pacchetti]
    return max((b - a for a, b in zip(tempi, tempi[1:])), default=0.0)

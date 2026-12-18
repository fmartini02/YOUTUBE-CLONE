"""
report.py — dai numeri grezzi di un passo (N utenti insieme) alla sua riga
di tabella, con i motivi per cui il passo è KO.

Due attese diverse, giudicate a parte:
- APERTURA: dal clic su un video nuovo a 1 s di video pronto. Con YouTube
  vero comprende l'estrazione yt-dlp: secondi. Soglia `--max-apertura`.
- SALTO: la riapertura dopo un salto fuori dal buffer, coi formati già in
  cache: deve essere quasi immediata. Soglia `--max-salto`.

Un passo è OK se: nessun errore, apertura e salto al 95° percentile entro
le soglie, stallo entro `--max-stallo` % del tempo di visione e (se il
server è su questa macchina) almeno 50 MB di RAM ancora libera. Gli errori
delle chiamate della pagina (commenti, correlati, miniature) si vedono, con
il motivo, ma non bocciano il passo: il video si guarda lo stesso.

Un percentile calcolato su meno di `MIN_CAMPIONI` valori è poco più del
caso peggiore: esce con un asterisco (vedi `Stima` e tabella.testo).
"""
from tabella import testo

RAM_MINIMA_MB = 50
MIN_CAMPIONI = 10
FISSE = ("utenti", "esito")
# (gruppo, chiave, titolo, unità, decimali) — vedi tabella.py
COLONNE = [
    ("", "utenti", "utenti", "", None),
    ("Esperienza", "apertura p50", "apertura", "p50 s", 2), ("Esperienza", "apertura p95", "apertura", "p95 s", 2),
    ("Esperienza", "salto p50", "salto", "p50 s", 2), ("Esperienza", "salto p95", "salto", "p95 s", 2),
    ("Esperienza", "stallo", "stallo", "%", 1), ("Esperienza", "errori", "errori", "n", None),
    ("Uso", "video", "video", "aperti", None), ("Uso", "salti", "salti", "riaperti", None),
    ("Uso", "salti buffer", "salti", "nel buffer", None), ("Uso", "pause", "pause", "n", None),
    ("Pagina", "watch", "watch", "p95 s", 2), ("Pagina", "commenti", "commenti", "p95 s", 2),
    ("Pagina", "correlati", "correlati", "p95 s", 2), ("Pagina", "img", "miniature", "p95 s", 2),
    ("Pagina", "err api", "errori", "API", None),
    ("Server", "banda", "banda", "Mbit/s", 1), ("Server", "cpu srv", "CPU srv", "% 1 core", 0),
    ("Server", "cpu py", "CPU py", "% 1 core", 0), ("Server", "ram srv", "RAM srv", "MB", 0),
    ("Macchina", "cpu tot", "CPU tot", "%", 0), ("Macchina", "ram lib", "RAM lib", "MB min", 0),
    ("Macchina", "swap", "swap", "MB", 0), ("Macchina", "temp", "temp", "°C max", 0),
    ("", "esito", "esito", "", None),
]


class Stima(float):
    """Un percentile che ricorda se i campioni erano pochi (`pochi`): la tabella lo marca con '*'."""
    pochi = False


def _percentile(valori: list, p: float):
    if not valori:
        return None
    ordinati = sorted(valori)
    stima = Stima(ordinati[min(len(ordinati) - 1, int(p * len(ordinati)))])
    stima.pochi = p > 0.5 and len(valori) < MIN_CAMPIONI
    return stima


def _server(campioni: list, durata: float) -> dict:
    """RAM di picco e CPU di server+ffmpeg e del solo Python, se il server è su questa macchina."""
    con = [c for c in campioni if "ram_server" in c]
    if len(con) < 2:
        return {"ram srv": None, "cpu srv": None, "cpu py": None}
    return {"ram srv": max(c["ram_server"] for c in con),
            "cpu srv": 100 * (con[-1]["cpu_server"] - con[0]["cpu_server"]) / durata,
            "cpu py": 100 * (con[-1]["cpu_python"] - con[0]["cpu_python"]) / durata}


def _motivi_ko(riga: dict, cfg) -> list:
    """Perché il passo è KO, in parole (lista vuota = OK)."""
    motivi = [] if riga["apertura p50"] is not None else ["nessun video è partito"]
    if riga["errori"]:
        motivi.append(f"{riga['errori']} errori")
    for nome, soglia in (("apertura", cfg.max_apertura), ("salto", cfg.max_salto)):
        valore = riga[f"{nome} p95"]
        if valore is not None and valore > soglia:
            motivi.append(f"{nome} p95 {testo(valore, 2)} s > {soglia:g} s".replace(".", ","))
    if riga["stallo"] > cfg.max_stallo:
        motivi.append(f"stallo {testo(riga['stallo'], 1)} % > {cfg.max_stallo:g} %".replace(".", ","))
    if riga["ram lib"] < RAM_MINIMA_MB:
        motivi.append(f"RAM libera {testo(riga['ram lib'], 0)} MB < {RAM_MINIMA_MB} MB")
    return motivi


def riassumi(n: int, stat: dict, campioni: list, durata: float, cfg) -> dict:
    """La riga del passo con `n` utenti, da statistiche degli utenti e campioni di sistema."""
    primo, ultimo = campioni[0], campioni[-1]
    tempo = stat["visto"] + stat["stallo"]
    riga = {"utenti": n, "stallo": 100 * stat["stallo"] / tempo if tempo else 0.0, "errori": stat["errori"],
            "video": stat["video"], "salti": stat["salti"], "salti buffer": stat["salti_buffer"],
            "pause": stat["pause"], "err api": sum(sum(m.values()) for m in stat["err_api"].values()),
            "banda": stat["byte"] * 8 / durata / 1e6, "ram lib": min(c["ram_libera"] for c in campioni),
            "cpu tot": 100 * (ultimo["tick_occupati"] - primo["tick_occupati"])
            / max(1, ultimo["tick_totali"] - primo["tick_totali"]),
            "swap": max(c["swap"] for c in campioni), "temp": max((c["temperatura"] or 0) for c in campioni) or None,
            "dettaglio err": stat["motivi_err"], "dettaglio api": stat["err_api"], "limiti": stat["limiti"]}
    for nome, valori in (("apertura", stat["aperture_t"]), ("salto", stat["salti_t"])):
        riga[f"{nome} p50"], riga[f"{nome} p95"] = _percentile(valori, 0.5), _percentile(valori, 0.95)
    riga.update({k: _percentile(stat["api"].get(k, []), 0.95) for k in ("watch", "commenti", "correlati", "img")})
    riga.update(_server(campioni, durata))
    riga["motivi ko"] = _motivi_ko(riga, cfg)
    riga["esito"] = "KO" if riga["motivi ko"] else "OK"
    return riga

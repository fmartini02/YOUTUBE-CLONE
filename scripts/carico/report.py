"""
report.py — dai numeri grezzi di un passo (N utenti insieme) alla sua riga
di tabella, e il verdetto finale: quanti utenti il server ha retto.

Un passo è OK se: nessun errore, avvio al 95° percentile entro
`--max-avvio` secondi, stallo entro `--max-stallo` % del tempo di visione,
e (se il server è sulla stessa macchina) almeno 50 MB di RAM ancora libera.
Gli errori delle chiamate della pagina (commenti, correlati, miniature) si
vedono nella colonna "errori API" ma non bocciano il passo: il video si
guarda lo stesso.
"""
RAM_MINIMA_MB = 50
FISSE = ("utenti", "esito")
# (gruppo, chiave, titolo, unità, decimali) — vedi tabella.py
COLONNE = [
    ("", "utenti", "utenti", "", None),
    ("Esperienza", "avvio p50", "avvio", "p50 s", 2), ("Esperienza", "avvio p95", "avvio", "p95 s", 2),
    ("Esperienza", "stallo", "stallo", "%", 1), ("Esperienza", "stalli", "stalli", "n", None),
    ("Esperienza", "errori", "errori", "n", None),
    ("Uso", "aperture", "flussi", "aperti", None), ("Uso", "salti", "salti", "riaperti", None),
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


def _percentile(valori: list, p: float):
    if not valori:
        return None
    ordinati = sorted(valori)
    return ordinati[min(len(ordinati) - 1, int(p * len(ordinati)))]


def _server(campioni: list, durata: float) -> dict:
    """RAM di picco e CPU di server+ffmpeg e del solo Python, se il server è su questa macchina."""
    con = [c for c in campioni if "ram_server" in c]
    if len(con) < 2:
        return {"ram srv": None, "cpu srv": None, "cpu py": None}
    return {"ram srv": max(c["ram_server"] for c in con),
            "cpu srv": 100 * (con[-1]["cpu_server"] - con[0]["cpu_server"]) / durata,
            "cpu py": 100 * (con[-1]["cpu_python"] - con[0]["cpu_python"]) / durata}


def riassumi(n: int, stat: dict, campioni: list, durata: float, cfg) -> dict:
    """La riga del passo con `n` utenti, da statistiche degli utenti e campioni di sistema."""
    primo, ultimo = campioni[0], campioni[-1]
    tempo = stat["visto"] + stat["stallo"]
    riga = {"utenti": n, "avvio p50": _percentile(stat["avvii"], 0.5), "avvio p95": _percentile(stat["avvii"], 0.95),
            "stallo": 100 * stat["stallo"] / tempo if tempo else 0.0, "stalli": stat["stalli"],
            "errori": stat["errori"], "aperture": stat["aperture"], "salti": stat["salti"],
            "salti buffer": stat["salti_buffer"], "pause": stat["pause"],
            "err api": sum(stat["err_api"].values()), "banda": stat["byte"] * 8 / durata / 1e6,
            "cpu tot": 100 * (ultimo["tick_occupati"] - primo["tick_occupati"])
            / max(1, ultimo["tick_totali"] - primo["tick_totali"]),
            "ram lib": min(c["ram_libera"] for c in campioni), "swap": max(c["swap"] for c in campioni),
            "temp": max((c["temperatura"] or 0) for c in campioni) or None}
    riga.update({k: _percentile(stat["api"].get(k, []), 0.95) for k in ("watch", "commenti", "correlati", "img")})
    riga.update(_server(campioni, durata))
    ok = (stat["avvii"] and riga["errori"] == 0 and riga["avvio p95"] <= cfg.max_avvio
          and riga["stallo"] <= cfg.max_stallo and riga["ram lib"] >= RAM_MINIMA_MB)
    riga["esito"] = "OK" if ok else "KO"
    return riga


def verdetto(righe: list, ultimo_errore: str) -> None:
    """Quanti utenti regge: fino all'ultimo OK PRIMA del primo KO; un OK dopo un KO va ripetuto."""
    primo_ko = next((i for i, r in enumerate(righe) if r["esito"] == "KO"), len(righe))
    print()
    if not righe:
        print("Nessun passo completato.")
    elif primo_ko:
        print(f"Regge {righe[primo_ko - 1]['utenti']} utenti contemporanei con questi parametri.")
    else:
        print("Nessun passo OK: già con il primo numero di utenti il server non regge.")
    if any(r["esito"] == "OK" for r in righe[primo_ko:]):
        print(f"Attenzione: KO a {righe[primo_ko]['utenti']} utenti ma passi OK dopo: forse un intoppo "
              "isolato (vedi errori), ripeti la prova.")
    if ultimo_errore:
        print(f"Ultimo errore: {ultimo_errore}")
    print("Esperienza: avvio = dalla richiesta a 1 s di video pronto; stallo = % del tempo a guardare la rotellina.\n"
          "Uso: flussi aperti e salti che li riaprono; i salti nel buffer non chiedono niente al server.\n"
          "Server: server+ffmpeg e il solo Python in % di UN core (Python oltre ~90 = saturo, GIL).\n"
          "Macchina: CPU di tutto il computer (script compreso), RAM libera minima, swap e temperatura di picco.")

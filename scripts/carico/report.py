"""
report.py — una riga di tabella per ogni passo (N utenti insieme) e il
verdetto finale: il numero più alto di utenti che il server ha retto.

Un passo è OK se: nessun errore, avvio al 95° percentile entro
`--max-avvio` secondi, stallo entro `--max-stallo` % del tempo di visione,
e (se il server è sulla stessa macchina) almeno 50 MB di RAM ancora libera.
"""
RAM_MINIMA_MB = 50
# (nome, larghezza, decimali: None per interi e testo)
_COLONNE = [("utenti", 6, None), ("avvio p50", 9, 2), ("avvio p95", 9, 2), ("watch p95", 9, 2),
            ("stallo %", 8, 1), ("stalli", 6, None), ("salti", 5, None), ("errori", 6, None),
            ("Mbit/s", 6, 1), ("CPU srv %", 9, 0), ("CPU py %", 8, 0), ("CPU tot %", 9, 0), ("RAM srv", 7, 0),
            ("RAM lib", 7, 0), ("swap", 5, 0), ("°C", 4, 0), ("esito", 5, None)]


def _percentile(valori: list, p: float):
    if not valori:
        return float("nan")
    ordinati = sorted(valori)
    return ordinati[min(len(ordinati) - 1, int(p * len(ordinati)))]


def riassumi(n: int, stat: dict, campioni: list, durata: float, cfg) -> dict:
    """La riga del passo con `n` utenti, da statistiche degli utenti e campioni di sistema."""
    primo, ultimo = campioni[0], campioni[-1]
    visto = stat["gioco"] + stat["stallo"]
    riga = {"utenti": n, "avvio p50": _percentile(stat["avvii"], 0.5), "avvio p95": _percentile(stat["avvii"], 0.95),
            "watch p95": _percentile(stat["watch"], 0.95), "stallo %": 100 * stat["stallo"] / visto if visto else 0.0,
            "stalli": stat["stalli"], "salti": stat["salti"], "errori": stat["errori"],
            "Mbit/s": stat["byte"] * 8 / durata / 1e6,
            "CPU tot %": 100 * (ultimo["tick_occupati"] - primo["tick_occupati"])
            / max(1, ultimo["tick_totali"] - primo["tick_totali"]),
            "RAM lib": min(c["ram_libera"] for c in campioni), "swap": max(c["swap"] for c in campioni),
            "°C": max((c["temperatura"] or 0) for c in campioni)}
    con_server = [c for c in campioni if "ram_server" in c]
    riga["RAM srv"] = max((c["ram_server"] for c in con_server), default=float("nan"))
    for colonna, chiave in (("CPU srv %", "cpu_server"), ("CPU py %", "cpu_python")):
        riga[colonna] = (100 * (con_server[-1][chiave] - con_server[0][chiave]) / durata
                         if len(con_server) > 1 else float("nan"))
    ok = (riga["errori"] == 0 and riga["avvio p95"] <= cfg.max_avvio and riga["stallo %"] <= cfg.max_stallo
          and riga["RAM lib"] >= RAM_MINIMA_MB and stat["avvii"])
    riga["esito"] = "OK" if ok else "KO"
    return riga


def stampa_intestazione() -> None:
    print(" ".join(f"{nome:>{larghezza}}" for nome, larghezza, _ in _COLONNE), flush=True)


def stampa_riga(riga: dict) -> None:
    celle = []
    for nome, larghezza, decimali in _COLONNE:
        valore = riga[nome]
        if decimali is None or valore != valore:  # NaN: dato mancante
            celle.append(f"{valore if valore == valore else '-':>{larghezza}}")
        else:
            celle.append(f"{valore:>{larghezza}.{decimali}f}")
    print(" ".join(celle), flush=True)


def verdetto(righe: list, stat_ultimo: dict) -> None:
    """Stampa quanti utenti il server regge e, se c'è, l'ultimo errore visto."""
    # Regge fino all'ultimo OK PRIMA del primo KO: un OK dopo un KO non conta
    # come limite, ma un KO isolato (es. un timeout di YouTube) va segnalato.
    primo_ko = next((i for i, r in enumerate(righe) if r["esito"] == "KO"), len(righe))
    print()
    if primo_ko:
        print(f"Regge {righe[primo_ko - 1]['utenti']} utenti contemporanei con questi parametri.")
    else:
        print("Nessun passo OK: già con il primo numero di utenti il server non regge.")
    if any(r["esito"] == "OK" for r in righe[primo_ko:]):
        print(f"Attenzione: KO a {righe[primo_ko]['utenti']} utenti ma passi OK dopo: forse un intoppo "
              "isolato (vedi errori), ripeti la prova.")
    if stat_ultimo.get("ultimo_errore"):
        print(f"Ultimo errore: {stat_ultimo['ultimo_errore']}")
    print("Colonne: avvio = s dalla richiesta a 1 s di video pronto; watch = s di /api/watch;\n"
          "  CPU srv % = server+ffmpeg in % di UN core; CPU py % = il solo Python (oltre ~90 è saturo, GIL);\n"
          "  CPU tot % = tutta la macchina (script compreso);\n"
          "  RAM srv = picco RSS server+ffmpeg (MB); RAM lib = minimo MemAvailable (MB); swap = picco (MB).")

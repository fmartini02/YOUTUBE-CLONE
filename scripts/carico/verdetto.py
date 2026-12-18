"""
verdetto.py — le parole sotto la tabella: quanti utenti regge il server,
perché ogni passo KO è KO, quali chiamate sono fallite e con che motivo, e
quando i numeri sono troppo pochi per fidarsi del 95° percentile.

`dettagli_passo` serve anche al riepilogo di fine passo (schermo.py).
"""


def _conteggi(motivi: dict) -> str:
    """{'ReadTimeout': 2, 'HTTP 500': 1} → '2× ReadTimeout, 1× HTTP 500' (i più frequenti prima)."""
    return ", ".join(f"{n}× {motivo}" for motivo, n in sorted(motivi.items(), key=lambda m: -m[1]))


def dettagli_passo(riga: dict) -> list:
    """
    Righe di spiegazione di un passo: blocchi di YouTube, motivi del KO,
    errori degli utenti, errori API per endpoint.
    """
    righe = []
    if riga["limiti"]:
        righe.append(f"YouTube ha limitato il server {riga['limiti']}× (429/503): errori e tempi di questo "
                     "passo dipendono da YouTube, non dal server")
    if riga["motivi ko"]:
        righe.append("KO: " + "; ".join(riga["motivi ko"]))
    if riga["dettaglio err"]:
        righe.append("errori: " + _conteggi(riga["dettaglio err"]))
    if riga["dettaglio api"]:
        righe.append("API: " + "; ".join(f"{nome} {_conteggi(m)}" for nome, m in sorted(riga["dettaglio api"].items())))
    return righe


def _legenda(pochi: bool) -> None:
    if pochi:
        print("* = meno di 10 campioni: il p95 è quasi il caso peggiore. Per numeri stabili allunga --durata.")
    print("Esperienza: apertura = da un video nuovo a 1 s pronto (estrazione compresa); salto = riapertura dopo\n"
          "  un salto fuori dal buffer; stallo = % del tempo a guardare la rotellina.\n"
          "Uso: video aperti e salti che riaprono il flusso; quelli nel buffer non chiedono niente al server.\n"
          "Pagina: p95 delle chiamate della pagina; i loro errori non bocciano il passo.\n"
          "Server: server+ffmpeg e il solo Python in % di UN core (Python oltre ~90 = saturo, GIL).\n"
          "Macchina: CPU di tutto il computer (script compreso), RAM libera minima, swap e temperatura di picco.")


def stampa_verdetto(righe: list) -> None:
    """Quanti utenti regge: fino all'ultimo OK PRIMA del primo KO; poi i dettagli di ogni passo."""
    primo_ko = next((i for i, r in enumerate(righe) if r["esito"] == "KO"), len(righe))
    print()
    if not righe:
        print("Nessun passo completato.")
    elif primo_ko:
        print(f"Regge {righe[primo_ko - 1]['utenti']} utenti contemporanei con questi parametri.")
    else:
        print("Nessun passo OK: già con il primo numero di utenti qualcosa non va (vedi sotto il perché).")
    if any(r["esito"] == "OK" for r in righe[primo_ko:]):
        print(f"Attenzione: KO a {righe[primo_ko]['utenti']} utenti ma passi OK dopo: forse un intoppo "
              "isolato, ripeti la prova.")
    for r in righe:
        for n, testo_riga in enumerate(dettagli_passo(r)):
            print(f"  {str(r['utenti']) + ' utenti:' if n == 0 else '':<11} {testo_riga}")
    print()
    _legenda(any(getattr(r[k], "pochi", False) for r in righe for k in ("apertura p95", "salto p95")))

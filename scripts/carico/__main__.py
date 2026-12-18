"""
scripts/carico — prova di carico di YTProxy: quanti utenti che usano l'app
INSIEME regge il server su questa macchina (pensato per il Raspberry).

    python3 scripts/carico                               # server su :8090, video finti
    python3 scripts/carico --utenti 1,2,4,6,8 --durata 120
    python3 scripts/carico --video aqz-KE-bpKQ,eRsGyueVLvQ --qualita 1080   # YouTube vero
    python3 scripts/carico --monitor                     # solo i consumi, ogni 2 s

Per ogni passo avvia N utenti virtuali che si comportano come persone (vedi
`utente.py`, `visione.py`, `pagina.py`: aprono la pagina intera, guardano,
fanno doppi tocchi e salti, mettono in pausa, cambiano video) per `--durata`
secondi; misura avvio, stalli, errori e, se il server gira sulla stessa
macchina, CPU e RAM di server+ffmpeg da /proc (`sistema.py`). Alla fine una
tabella che si adatta alla larghezza del terminale (`tabella.py`) e quanti
utenti ha retto. Ctrl+C a metà: tabella dei passi finiti. Dipende solo da
httpx, che il server installa già.

Due modi di provare:
- VIDEO FINTI (predefinito): il server finto dei test, senza YouTube:
  `YTPROXY_PORT=8098 python3 server/tests/server_finto.py`. Misura il costo
  del server (remux ffmpeg, RAM per flusso, Python) senza limiti di YouTube né
  banda Internet; i video sono 640x360 leggeri, quindi i Mbit/s sono bassi.
- YOUTUBE VERO: il server normale e `--video` con id veri. Conta anche
  le estrazioni yt-dlp (metadati, flussi, commenti, correlati) e la banda;
  troppe aperture di fila possono far scattare i limiti di YouTube sull'IP
  di casa. Per questo i video nuovi si aprono al massimo uno ogni
  `--apertura-ogni` s fra tutti gli utenti, e dopo un blocco (429/503) la
  prova frena da sola (`cadenza.py`); i blocchi si contano a parte, e il
  passo che li ha avuti lo dice: i suoi numeri dipendono da YouTube.
"""
import argparse
import asyncio
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import httpx  # noqa: E402

import report  # noqa: E402
from cadenza import LIMITI, Cadenza  # noqa: E402
import schermo  # noqa: E402
import sistema  # noqa: E402
import tabella  # noqa: E402
import verdetto  # noqa: E402
from utente import utente  # noqa: E402

FINTI = "provaH264xx"
TENTATIVI_RISCALDAMENTO = 4
MOTIVO_LIMITE = ("YouTube limita ancora il server. Aspetta 10-15 minuti, controlla i cookie "
                 "(Impostazioni → Cookie) e riprova, magari con --apertura-ogni più alto.")
OPZIONI = [  # (opzione, predefinito, aiuto); il tipo è quello del predefinito
    ("--server", "http://127.0.0.1:8090", "indirizzo del server"),
    ("--utenti", "1,2,3,4,6,8,10,12", "passi: utenti insieme, es. 1,2,4,8"),
    ("--durata", 90.0, "secondi per passo"),
    ("--video", FINTI, "id separati da virgola (predefinito: video finto)"),
    ("--qualita", "best", "best, 1080, 720... (come il player)"),
    ("--codec", "", "av1, vp9, h264; vuoto = il migliore"),
    ("--per-video", 180.0, "media dei secondi guardati per video (esponenziale)"),
    ("--tocco-ogni", 45.0, "media dei secondi fra doppi tocchi ±10 s (0 = mai)"),
    ("--salto-ogni", 120.0, "media dei secondi fra salti con la barra (0 = mai)"),
    ("--pausa-ogni", 240.0, "media dei secondi fra pause da 5-60 s (0 = mai)"),
    ("--scelta", 8.0, "media dei secondi fra un video e il successivo"),
    ("--mse-s", 60.0, "buffer del player in secondi (MSE_TARGET_AHEAD_S)"),
    ("--browser-mb", 100.0, "MB che il browser scarica oltre il buffer (vedi proxy_blocchi.py)"),
    ("--max-apertura", 8.0, "soglia OK dell'apertura di un video nuovo, p95 (s)"),
    ("--max-salto", 3.0, "soglia OK della ripartenza dopo un salto, p95 (s)"),
    ("--timeout-api", 30.0, "secondi prima di dare per fallita una chiamata della pagina"),
    ("--max-stallo", 2.0, "soglia OK dello stallo (%%)"),
    ("--apertura-ogni", 20.0, "secondi minimi fra due video nuovi, fra tutti gli utenti: anti-blocco "
                              "di YouTube (0 = nessun freno; coi video finti sempre 0)"),
    ("--pausa-limite", 120.0, "secondi senza video nuovi dopo un blocco di YouTube (429/503)"),
    ("--larghezza", 0, "colonne della tabella (0 = quelle del terminale)"),
    ("--pid", 0, "pid del server (0 = cercato da solo)"),
]
INTERRUTTORI = [
    ("--senza-mse", "player senza MSE: i salti ricodificano l'audio in AAC"),
    ("--solo-player", "solo /api/watch e /api/mux: niente commenti, correlati e miniature"),
    ("--monitor", "stampa solo i consumi di server e macchina, ogni 2 s"),
]


def _argomenti():
    a = argparse.ArgumentParser(prog="scripts/carico", description="Prova di carico di YTProxy.",
                                formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    for opzione, predefinito, aiuto in OPZIONI:
        a.add_argument(opzione, default=predefinito, type=type(predefinito), help=aiuto)
    for opzione, aiuto in INTERRUTTORI:
        a.add_argument(opzione, action="store_true", help=aiuto)
    cfg = a.parse_args()
    cfg.video, cfg.passi = cfg.video.split(","), [int(n) for n in cfg.utenti.split(",")]
    cfg.parametri_mux = (f"quality={cfg.qualita}" + (f"&codec={cfg.codec}" if cfg.codec else "")
                         + ("" if cfg.senza_mse else "&tempi=sorgente"))
    finti = all(v.startswith(("prova", "spons")) for v in cfg.video)
    cfg.immagini = not cfg.solo_player and not finti
    cfg.cadenza = Cadenza(0.0 if finti else cfg.apertura_ogni, cfg.pausa_limite)
    return cfg


async def _campionatore(radice, campioni: list, fermo: asyncio.Event, mostra) -> None:
    """Un campione di sistema al secondo (e la riga di avanzamento, se `mostra`) finché `fermo` non scatta."""
    while not fermo.is_set():
        campioni.append(sistema.campiona(radice))
        if mostra:
            mostra()
        try:
            await asyncio.wait_for(fermo.wait(), 1)
        except asyncio.TimeoutError:
            pass
    campioni.append(sistema.campiona(radice))


async def _passo(cfg, n: int, radice, durata: float, avanzamento: bool):
    """N utenti per `durata` secondi → (riga della tabella, statistiche grezze)."""
    stat = {"aperture_t": [], "salti_t": [], "api": {}, "err_api": {}, "motivi_err": {}, "video": 0,
            "aperture": 0, "salti": 0, "salti_buffer": 0, "pause": 0, "stallo": 0.0, "stalli": 0,
            "visto": 0.0, "byte": 0, "errori": 0, "limiti": 0}
    campioni, fermo = [], asyncio.Event()
    t0 = time.monotonic()
    mostra = (lambda: schermo.progresso(n, time.monotonic() - t0, durata, stat)) if avanzamento else None
    async with httpx.AsyncClient(base_url=cfg.server, timeout=httpx.Timeout(30, connect=10),
                                 limits=httpx.Limits(max_connections=12 * n + 4)) as client:
        sonda = asyncio.create_task(_campionatore(radice, campioni, fermo, mostra))
        await asyncio.gather(*(utente(client, cfg, stat, t0 + durata, i) for i in range(n)))
        fermo.set()
        await sonda
    return report.riassumi(n, stat, campioni, time.monotonic() - t0, cfg), stat


async def _riscalda(cfg) -> None:
    """
    Un /api/watch per video prima di misurare: i finti si generano al primo
    uso, i veri entrano in cache. Anche qui un video nuovo per turno
    (`cadenza.py`); se YouTube limita il server si aspetta e si riprova.
    """
    print("Riscaldamento (i finti si generano al primo uso, anche minuti sul Raspberry; non conta)...", flush=True)
    async with httpx.AsyncClient(base_url=cfg.server, timeout=600) as client:
        for video in cfg.video:
            for tentativo in range(1, TENTATIVI_RISCALDAMENTO + 1):
                await cfg.cadenza.turno(math.inf)
                risposta = await client.get(f"/api/watch/{video}")
                if not cfg.cadenza.segnala(risposta, {}) or tentativo == TENTATIVI_RISCALDAMENTO:
                    break
                attesa = max(0.0, cfg.cadenza.fine_pausa - time.monotonic())
                print(f"  YouTube limita il server ({video}: HTTP {risposta.status_code}): "
                      f"riprovo fra {attesa:.0f} s ({tentativo}/{TENTATIVI_RISCALDAMENTO - 1})...", flush=True)
            if risposta.status_code != 200:
                sys.exit(f"/api/watch/{video} risponde HTTP {risposta.status_code}: "
                         + (MOTIVO_LIMITE if risposta.status_code in LIMITI else "server o id sbagliati?"))


async def main() -> None:
    cfg = _argomenti()
    radice = cfg.pid or sistema.trova_server()
    print(f"Server: {cfg.server}  |  processo: {radice or 'non trovato (niente CPU/RAM del server)'}  |  "
          f"core: {os.cpu_count()}  |  video: {','.join(cfg.video)}  |  qualità: {cfg.qualita}")
    if cfg.monitor:
        return await schermo.monitor(radice)
    await _riscalda(cfg)
    righe = []
    try:
        for n in cfg.passi:
            riga, _ = await _passo(cfg, n, radice, cfg.durata, True)
            schermo.riepilogo(riga)
            righe.append(riga)
            if len(righe) >= 2 and all(r["esito"] == "KO" for r in righe[-2:]):
                print("Due passi KO di fila: mi fermo qui.")
                break
    except asyncio.CancelledError:   # Ctrl+C: si mostra comunque quel che c'è
        print("\nInterrotta: risultati dei passi finiti.")
    if righe:
        print()
        tabella.stampa(righe, report.COLONNE, report.FISSE, schermo.colora, cfg.larghezza)
    verdetto.stampa_verdetto(righe)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

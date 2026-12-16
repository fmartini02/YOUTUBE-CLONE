"""
scripts/carico — prova di carico di YTProxy: quanti utenti che guardano
video INSIEME regge il server su questa macchina (pensato per il Raspberry).

    python3 scripts/carico                               # server su :8090, video finti
    python3 scripts/carico --utenti 1,2,4,6,8 --durata 90
    python3 scripts/carico --video dQw4w9WgXcQ,jNQXAC9IVRw --qualita 1080   # YouTube vero
    python3 scripts/carico --monitor                     # solo i consumi, ogni 2 s

Per ogni passo avvia N utenti virtuali (vedi `utente.py`: aprono video,
bufferizzano come il player, saltano) per `--durata` secondi e misura avvio,
stalli, errori; se il server gira sulla stessa macchina, anche CPU e RAM di
server+ffmpeg da /proc (vedi `sistema.py`). Alla fine dice quanti utenti
regge. Dipende solo da httpx, che il server installa già.

Due modi di provare:
- VIDEO FINTI (predefinito): il server finto dei test, senza YouTube:
  `YTPROXY_PORT=8090 python3 server/tests/server_finto.py`. Misura il costo
  del server (remux ffmpeg, RAM per flusso, Python) senza limiti di YouTube né
  banda Internet; i video sono 640x360 leggeri, quindi i Mbit/s sono bassi.
- YOUTUBE VERO: il server normale e `--video` con id veri. Conta anche
  l'estrazione yt-dlp e la banda; troppe aperture di fila possono far
  scattare i limiti di YouTube sull'IP di casa: meglio pochi passi.
"""
import argparse
import asyncio
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import httpx  # noqa: E402

import report  # noqa: E402
import sistema  # noqa: E402
from utente import utente  # noqa: E402

FINTI = "provaH264xx"


def _argomenti():
    a = argparse.ArgumentParser(prog="scripts/carico", description="Prova di carico di YTProxy.")
    a.add_argument("--server", default="http://127.0.0.1:8090")
    a.add_argument("--utenti", default="1,2,3,4,6,8,10,12", help="passi, es. 1,2,4,8")
    a.add_argument("--durata", type=float, default=60, help="secondi per passo")
    a.add_argument("--video", default=FINTI, help="id separati da virgola (predefinito: video finto)")
    a.add_argument("--qualita", default="best", help="best, 1080, 720... (come il player)")
    a.add_argument("--codec", default="", help="av1, vp9, h264; vuoto = il migliore")
    a.add_argument("--senza-mse", action="store_true", help="player senza MSE: i salti ricodificano l'audio")
    a.add_argument("--buffer", type=float, default=30, help="secondi di buffer davanti alla posizione")
    a.add_argument("--salto-ogni", type=float, default=25, help="media dei secondi fra due salti (0 = mai)")
    a.add_argument("--per-video", type=float, default=120, help="secondi di visione prima del video dopo")
    a.add_argument("--max-avvio", type=float, default=4, help="soglia OK dell'avvio p95 (s)")
    a.add_argument("--max-stallo", type=float, default=2, help="soglia OK dello stallo (%%)")
    a.add_argument("--pid", type=int, help="pid del server (predefinito: cercato da solo)")
    a.add_argument("--monitor", action="store_true", help="stampa solo i consumi di server e macchina")
    cfg = a.parse_args()
    cfg.video, cfg.passi = cfg.video.split(","), [int(n) for n in cfg.utenti.split(",")]
    return cfg


async def _campionatore(radice, campioni: list, fermo: asyncio.Event) -> None:
    """Un campione di sistema al secondo finché `fermo` non scatta."""
    while not fermo.is_set():
        campioni.append(sistema.campiona(radice))
        try:
            await asyncio.wait_for(fermo.wait(), 1)
        except asyncio.TimeoutError:
            pass
    campioni.append(sistema.campiona(radice))


async def _passo(cfg, n: int, radice, durata: float):
    """N utenti per `durata` secondi → (riga della tabella, statistiche grezze)."""
    stat = {"avvii": [], "watch": [], "aperture": 0, "salti": 0, "stallo": 0.0, "stalli": 0,
            "gioco": 0.0, "byte": 0, "errori": 0}
    campioni, fermo = [], asyncio.Event()
    tempi = httpx.Timeout(30, connect=10)
    async with httpx.AsyncClient(base_url=cfg.server, timeout=tempi,
                                 limits=httpx.Limits(max_connections=2 * n + 4)) as client:
        sonda = asyncio.create_task(_campionatore(radice, campioni, fermo))
        t0 = time.monotonic()
        limite = t0 + durata
        await asyncio.gather(*(utente(client, cfg, stat, limite, i) for i in range(n)))
        fermo.set()
        await sonda
    return report.riassumi(n, stat, campioni, time.monotonic() - t0, cfg), stat


async def _monitor(radice) -> None:
    """Modalità --monitor: una riga di consumi ogni 2 s, fino a Ctrl+C."""
    prima = sistema.campiona(radice)
    print("   ora  CPU tot %  CPU srv %  RAM srv  RAM lib  swap  ffmpeg  °C")
    while True:
        await asyncio.sleep(2)
        ora = sistema.campiona(radice)
        cpu = 100 * (ora["tick_occupati"] - prima["tick_occupati"]) / max(1, ora["tick_totali"] - prima["tick_totali"])
        srv = 100 * (ora["cpu_server"] - prima["cpu_server"]) / 2 if "cpu_server" in ora and "cpu_server" in prima else 0
        print(f"{time.strftime('%H:%M:%S')} {cpu:>9.0f} {srv:>10.0f} {ora.get('ram_server', 0):>8.0f} "
              f"{ora['ram_libera']:>8.0f} {ora['swap']:>5.0f} {ora.get('ffmpeg', 0):>7} {ora['temperatura'] or 0:>3.0f}",
              flush=True)
        prima = ora


async def main() -> None:
    cfg = _argomenti()
    radice = cfg.pid or sistema.trova_server()
    print(f"Server: {cfg.server}  |  processo: {radice or 'non trovato (niente CPU/RAM del server)'}  |  "
          f"core: {os.cpu_count()}  |  video: {','.join(cfg.video)}  |  qualità: {cfg.qualita}")
    if cfg.monitor:
        return await _monitor(radice)
    print("Riscaldamento (i finti si generano al primo uso, anche minuti sul Raspberry; non conta)...", flush=True)
    async with httpx.AsyncClient(base_url=cfg.server, timeout=600) as client:
        for video in cfg.video:
            if (await client.get(f"/api/watch/{video}")).status_code != 200:
                sys.exit(f"/api/watch/{video} non risponde 200: server o id sbagliati?")
    riga, stat = await _passo(cfg, 1, radice, 10)
    if not stat["avvii"]:
        sys.exit(f"Il server non risponde come previsto: {stat.get('ultimo_errore', 'nessun video partito')}")
    report.stampa_intestazione()
    righe, errori = [], {}
    for n in cfg.passi:
        riga, stat = await _passo(cfg, n, radice, cfg.durata)
        report.stampa_riga(riga)
        righe.append(riga)
        errori = stat if stat.get("ultimo_errore") else errori
        if len(righe) >= 2 and all(r["esito"] == "KO" for r in righe[-2:]):
            print("Due passi KO di fila: mi fermo qui.")
            break
    report.verdetto(righe, errori)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

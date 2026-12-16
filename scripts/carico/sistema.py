"""
sistema.py — quanto consuma il server, letto da /proc (solo Linux, e solo
se lo script gira sulla stessa macchina del server, es. il Raspberry).

Il server è il processo uvicorn (o `server_finto.py`) più tutti i suoi
discendenti: ogni flusso è un processo ffmpeg figlio. La CPU dell'albero è
utime+stime dei vivi più cutime+cstime della radice, dove finisce il tempo
dei figli già chiusi (ffmpeg dei flussi terminati): così la somma non cala
quando un ffmpeg esce.
"""
import os

_TICK = os.sysconf("SC_CLK_TCK")
_PAGINA_MB = os.sysconf("SC_PAGE_SIZE") / 2**20


def _stat(pid: int):
    """(ppid, tick propri, tick dei figli chiusi, RSS in MB, nome) di `pid`, o None se sparito."""
    try:
        with open(f"/proc/{pid}/stat") as f:
            riga = f.read()
    except OSError:
        return None
    nome, resto = riga[riga.index("(") + 1:riga.rindex(")")], riga[riga.rindex(")") + 2:].split()
    return (int(resto[1]), int(resto[11]) + int(resto[12]), int(resto[13]) + int(resto[14]),
            int(resto[21]) * _PAGINA_MB, nome)


def trova_server():
    """Pid del server YTProxy in esecuzione (uvicorn main:app o server_finto.py), o None."""
    for voce in os.listdir("/proc"):
        if not voce.isdigit() or int(voce) == os.getpid():
            continue
        try:
            with open(f"/proc/{voce}/cmdline", "rb") as f:
                argv = f.read().decode(errors="replace").split("\0")
        except OSError:
            continue
        # Argomento per argomento: una shell `bash -c "... server_finto.py ..."`
        # ha il nome nel testo del comando, ma non è il server.
        uvicorn = any(a.endswith("uvicorn") for a in argv) and "main:app" in argv
        if uvicorn or ("python" in os.path.basename(argv[0]) and any(a.endswith("server_finto.py") for a in argv)):
            return int(voce)
    return None


def _albero(radice: int) -> dict:
    """{pid: stat} della radice e di tutti i suoi discendenti."""
    tutti = {}
    for voce in os.listdir("/proc"):
        if voce.isdigit():
            s = _stat(int(voce))
            if s:
                tutti[int(voce)] = s
    albero, nuovi = {}, [radice] if radice in tutti else []
    while nuovi:
        pid = nuovi.pop()
        albero[pid] = tutti[pid]
        nuovi += [p for p, s in tutti.items() if s[0] == pid and p not in albero]
    return albero


def _macchina() -> dict:
    """Memoria libera, swap usato, tick CPU (occupati, totali) e temperatura della macchina."""
    with open("/proc/meminfo") as f:
        mem = {r.split(":")[0]: int(r.split()[1]) / 1024 for r in f}
    with open("/proc/stat") as f:
        tick = [int(x) for x in f.readline().split()[1:]]
    temperatura = None
    try:
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            temperatura = int(f.read()) / 1000
    except OSError:
        pass
    return {"ram_libera": mem.get("MemAvailable", 0), "swap": mem.get("SwapTotal", 0) - mem.get("SwapFree", 0),
            "tick_occupati": sum(tick) - tick[3] - (tick[4] if len(tick) > 4 else 0), "tick_totali": sum(tick),
            "temperatura": temperatura}


def campiona(radice) -> dict:
    """Un campione: macchina + (se `radice`) RSS, secondi CPU (tutto e solo Python) e numero di ffmpeg."""
    dati = _macchina()
    albero = _albero(radice) if radice else {}
    if albero:
        dati["ram_server"] = sum(s[3] for s in albero.values())
        dati["cpu_server"] = (sum(s[1] for s in albero.values()) + albero[radice][2]) / _TICK
        # Il solo processo Python (senza figli): per il GIL non va oltre un core.
        dati["cpu_python"] = albero[radice][1] / _TICK
        dati["ffmpeg"] = sum(1 for s in albero.values() if s[4] == "ffmpeg")
    return dati

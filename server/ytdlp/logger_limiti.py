"""
logger_limiti.py — logger di yt-dlp che si accorge dei limiti di YouTube.

Lo installa `crea_ydl` su ogni istanza. Serve perché le opzioni base hanno
`ignoreerrors`: un errore di estrazione non solleva, viene solo scritto (qui)
e l'estrazione ritorna `None`. Senza questo logger un 429 diventava "video
non trovato" o un feed vuoto, indistinguibile da un video rimosso.

Sull'errore di blocco si solleva LimiteYouTube: dentro yt-dlp passa per
`report_error`, quindi esce da `extract_info` e arriva al router (che la
trasforma in 429/503, vedi core/errori_youtube.py) invece di sparire. Gli
altri errori restano come prima: scritti su stderr, e `None` a chi chiama.
"""
import sys

from auth.errors import LimiteYouTube
from ytdlp.limiti import registra


class LoggerLimiti:
    """Interfaccia `logger` di yt-dlp: debug, warning, error."""

    def debug(self, msg):
        # Con `quiet` yt-dlp qui manda solo il proprio debug: non serve.
        pass

    def warning(self, msg):
        # Un 429 in un avviso (es. sui sottotitoli) di solito si risolve da
        # solo con un nuovo tentativo: si scrive, ma non apre la pausa.
        print(msg, file=sys.stderr)

    def error(self, msg):
        print(msg, file=sys.stderr)
        reason = registra(msg)
        if reason:
            raise LimiteYouTube(reason, msg)


class LoggerLimitiAvvisi(LoggerLimiti):
    """
    Per le estrazioni con `ignore_no_formats_error` (/api/watch, vedi
    `_estrai_video(senza_formati=True)`): lì yt-dlp declassa ad AVVISO il
    motivo per cui un video non ha formati, che è anche il punto da cui passano
    la verifica anti-bot e "try again later". Senza questo un blocco di
    YouTube diventerebbe una pagina video senza riproduzione invece di un
    429/503 spiegato.
    """

    def warning(self, msg):
        self.error(msg)

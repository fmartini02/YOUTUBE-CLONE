"""
limiti.py — quando YouTube limita il server: riconoscerlo, ricordarlo, aspettare.

Su una macchina sempre accesa (un Raspberry) o dopo molte estrazioni YouTube
smette di rispondere all'IP del server, con tre messaggi tipici di yt-dlp:

- `HTTP Error 429: Too Many Requests`
- `This content isn't available, try again later` (e "rate-limited")
- `Sign in to confirm you're not a bot`

Prima finivano in un errore 500 generico o, peggio, in un feed vuoto senza
spiegazione. Qui c'è il punto unico che li riconosce (`classifica`), tiene
l'ultimo episodio per /api/health (`stato`) e apre una pausa di PAUSA_S
durante la quale le richieste in background (sync iscrizioni, feed dei
cookie) e i feed pigri non vanno a YouTube: insistere allunga il blocco.

Le estrazioni chieste direttamente dall'utente (la pagina di un video, il
mux) non sono fermate dalla pausa: sono una richiesta sola, e se il blocco è
già passato è giusto che funzionino.

Token PO / plugin `bgutil` per yt-dlp: valutato e non adottato. Riduce le
verifiche anti-bot sui client web, ma vuole un server Node (o Docker) in più
da tenere aggiornato al ritmo dei cambi di YouTube; contro il 429 sull'IP non
serve. Il rimedio documentato resta importare i cookie di un account loggato.
"""
import time

from auth.errors import LimiteYouTube

PAUSA_S = 600  # 10 minuti: i blocchi brevi di YouTube durano da alcuni minuti a un'ora

# L'ordine conta: un messaggio anti-bot può contenere anche "try again later".
_MOTIVI = (
    ("verifica-bot", ("not a bot", "sign in to confirm")),
    ("limite-youtube", ("http error 429", "too many requests", "try again later",
                        "rate-limited", "rate limited")),
)

_ultimo = {"reason": "", "message": "", "at": 0.0}


def classifica(testo) -> str:
    """`verifica-bot`, `limite-youtube` o "" se il testo non è un blocco di YouTube."""
    t = str(testo or "").lower().replace("’", "'")
    for reason, frasi in _MOTIVI:
        if any(f in t for f in frasi):
            return reason
    return ""


def registra(testo) -> str:
    """Se `testo` è un blocco lo ricorda (e apre la pausa); ritorna il motivo o ""."""
    reason = classifica(testo)
    if reason:
        nuovo = secondi_di_pausa() == 0
        _ultimo.update(reason=reason, message=str(testo)[:300], at=time.time())
        if nuovo:
            print(f"[youtube] Server limitato ({reason}): pausa di {PAUSA_S // 60} minuti "
                  "per le richieste in background.")
    return reason


def secondi_di_pausa() -> float:
    """Quanto manca alla fine della pausa seguita all'ultimo blocco (0 se non c'è)."""
    if not _ultimo["at"]:
        return 0.0
    return max(0.0, _ultimo["at"] + PAUSA_S - time.time())


def controlla_pausa():
    """Solleva LimiteYouTube se si è ancora in pausa: chi la chiama non va a YouTube."""
    if secondi_di_pausa() > 0:
        raise LimiteYouTube(_ultimo["reason"], "In pausa dopo un limite di YouTube")


def stato() -> dict:
    """L'ultimo blocco visto e se la pausa è ancora in corso, per /api/health."""
    resta = secondi_di_pausa()
    return {
        "limitato": resta > 0,
        "reason": _ultimo["reason"],
        "message": _ultimo["message"],
        "at": _ultimo["at"],
        "retry_after": int(resta + 0.999),
    }

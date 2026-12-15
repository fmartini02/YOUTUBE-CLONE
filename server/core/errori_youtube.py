"""
errori_youtube.py — i limiti di YouTube diventano una risposta che il
frontend sa spiegare.

Molti router chiudono con `except Exception as ex: raise HTTPException(500,
str(ex))`: invece di toccarli uno per uno, il gestore delle HTTPException
guarda la catena dell'eccezione (`raise` dentro un `except` la conserva in
`__context__`) e, se sotto c'è una LimiteYouTube, risponde come se fosse
uscita lei. Per gli errori che arrivano solo come testo (un 500 col messaggio
di yt-dlp nel `detail`) si riconosce il messaggio con `classifica`.

Risposta: 429 per `limite-youtube`, 503 per `verifica-bot`, con
`{"detail": <frase per l'utente>, "reason": ..., "retry_after": ...}` e
l'header Retry-After. Il frontend (api/core.js) la riconosce dal `reason`.
"""
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import JSONResponse

from auth.errors import LimiteYouTube
from ytdlp.limiti import PAUSA_S, classifica, registra, secondi_di_pausa

_RISPOSTE = {
    "limite-youtube": (429, "YouTube sta limitando questo server, riprova tra qualche minuto."),
    "verifica-bot": (503, "YouTube chiede di confermare che non sei un bot: importa i cookie "
                          "di un account loggato da Impostazioni → Cookie."),
}


def risposta_limite(reason: str) -> JSONResponse:
    """La risposta strutturata per un blocco di YouTube."""
    status, frase = _RISPOSTE.get(reason, _RISPOSTE["limite-youtube"])
    attesa = int(secondi_di_pausa() + 0.999) or PAUSA_S
    return JSONResponse(
        status_code=status,
        content={"detail": frase, "reason": reason, "retry_after": attesa},
        headers={"Retry-After": str(attesa)},
    )


def _limite_nella_catena(exc) -> str:
    """Il motivo della LimiteYouTube da cui è nata `exc`, se c'è."""
    visti = set()
    while exc is not None and id(exc) not in visti:
        visti.add(id(exc))
        if isinstance(exc, LimiteYouTube):
            return exc.reason
        exc = exc.__cause__ or exc.__context__
    return ""


async def gestisci_http(request, exc):
    """HTTPException: se nasconde un blocco di YouTube risponde 429/503, altrimenti come sempre."""
    reason = _limite_nella_catena(exc.__cause__ or exc.__context__)
    if not reason and exc.status_code >= 500:
        reason = registra(exc.detail)
    if reason:
        return risposta_limite(reason)
    return await http_exception_handler(request, exc)


async def gestisci_limite(request, exc: LimiteYouTube):
    """LimiteYouTube uscita da un endpoint senza passare per una HTTPException."""
    return risposta_limite(exc.reason)

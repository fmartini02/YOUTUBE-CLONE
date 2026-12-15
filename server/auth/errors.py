"""errors.py — errori di YouTube: Data API e limiti imposti al server."""


class YouTubeAPIError(Exception):
    """
    Errore restituito dalla Data API, con il 'reason' di Google conservato:
    serve a distinguere i casi che l'utente può risolvere (commenti
    disattivati sul video, scope insufficiente, quota finita) da un guasto.
    """
    def __init__(self, message: str, reason: str = "", status: int = 400):
        super().__init__(message)
        self.message = message
        self.reason = reason
        self.status = status


class LimiteYouTube(Exception):
    """
    YouTube sta limitando l'IP del server: troppe richieste (`limite-youtube`)
    o verifica anti-bot (`verifica-bot`). Non è un guasto né un logout: la
    sessione dei cookie resta com'è (vedi crea_ydl), si aspetta e si riprova.

    La solleva il logger di yt-dlp (ytdlp/logger_limiti.py) appena riconosce
    il messaggio, o `controlla_pausa` (ytdlp/limiti.py) quando si è ancora
    dentro la pausa seguita a un blocco. Il gestore in core/errori_youtube.py
    la traduce nella risposta HTTP che il frontend sa spiegare.
    """
    def __init__(self, reason: str, message: str = ""):
        super().__init__(message or reason)
        self.reason = reason

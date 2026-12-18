"""
dirette/ — le dirette di YouTube (`live_status: is_live`) servite in HLS dal server.

Una diretta non passa da /api/mux: yt-dlp dà solo formati HLS
(`m3u8_native`, segmenti MPEG-TS da 5 s) e nessuna durata. Il player la
legge con hls.js (il Cast nativamente) da `/api/live/<id>/master.m3u8`, vedi
`routers/live.py`. I video normali e le dirette concluse (`was_live`)
restano su /api/mux, invariati.

Due forme, a seconda del client di yt-dlp che risponde (stessa diretta,
stessa yt-dlp 2026.03.17, a pochi minuti di distanza):
- `android_vr`: itag 91-96 (144p-1080p), H.264 + AAC già uniti;
- `web_safari`: video senza audio (itag 269, 229-232, 270) più due tracce
  audio AAC (233 bassa, 234 alta). `formati.playlist_master` gestisce tutte e due.

PERCHÉ UN PROXY. Gli URL googlevideo sono legati all'IP del server (dentro
c'è `/ip/<ip>/`) e non mandano CORS: il browser non li può leggere da sé.

TRE PLAYLIST, TRE SCELTE (`playlist.py`, `formati.py`):
- la master la scriviamo noi dai formati di yt-dlp (una riga per qualità);
- la variante di YouTube è una finestra DVR di ~4 ore (~2900 segmenti con URL
  da 1,3 KB: 3 MB a ogni aggiornamento, cioè ogni 5 s). Se ne tengono gli
  ultimi `FINESTRA_SEGMENTI`, e ogni URL diventa `seg/<itag>/<sq>.ts`: corto
  e stabile, e il proxy non è aperto (serve solo segmenti visti in una
  playlist di YouTube, ritrovati per numero);
- i segmenti passano così come sono.

SCADENZA DEI SEGMENTI. Con i formati di `android_vr` (il client
che yt-dlp prova sempre, e l'unico senza runtime JS) TUTTI i segmenti, anche quelli vecchi
della finestra, diventano 403 circa 30 secondi dopo l'estrazione; la
playlist invece continua a rispondere. yt-dlp lo dice nel codice ("HLS
Livestreams require POT 30 seconds in": serve un PO token). Con quelli di
`web_safari` la stessa diretta è andata avanti più di 5 minuti senza un 403.
Per il primo caso, al 403 il proxy rifà l'estrazione e riprova lo stesso
segmento (`formati_hls(rinnova=True)`), al massimo una volta ogni
`RINNOVO_MIN_S` per diretta e solo mentre qualcuno la guarda: circa due
estrazioni al minuto. Estrazioni molto più fitte hanno fatto scattare la
verifica anti-bot sull'IP del server (vedi ytdlp/limiti.py).
"""

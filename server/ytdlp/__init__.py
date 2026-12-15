"""
ytdlp/ — tutto ciò che riguarda yt-dlp in sé, non un endpoint.

  helpers.py            opzioni base ed esecuzione fuori dall'event loop
  format_selectors.py    selettori di formato per la riproduzione
  patch.py                correzioni locali all'estrattore YouTube
  search_filters.py       filtri della ricerca -> parametro `sp` di YouTube
  proxy_blocchi.py        proxy locale: ffmpeg/ffprobe scaricano googlevideo a blocchi chiusi
  limiti.py               limiti di YouTube (429 / verifica bot): riconoscerli, pausa, stato
  logger_limiti.py        logger di yt-dlp che solleva LimiteYouTube (installato da crea_ydl)
"""

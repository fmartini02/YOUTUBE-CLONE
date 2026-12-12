# Informazioni ricavabili da yt-dlp (YouTube)

Elenco dei campi che `extract_info()` restituisce per YouTube, verificato con
**yt-dlp 2026.03.17** (12/12/2026) su un video, un canale, una playlist, una
ricerca e i commenti. Nel progetto yt-dlp si crea sempre con `crea_ydl()`
(`server/auth/cookie_session.py`).

> Un campo può valere `None` se YouTube non lo fornisce per quel contenuto.
> Senza un runtime JavaScript (deno) alcuni formati possono mancare.

---

## 1. Video singolo (`extract_info(url)`)

### Identità e testi

| Campo | Esempio | Note |
|---|---|---|
| `id` / `display_id` | `jNQXAC9IVRw` | ID di 11 caratteri |
| `title` / `fulltitle` | `Me at the zoo` | |
| `description` | testo completo | con i link e i timestamp dei capitoli |
| `tags` | `['me at the zoo', ...]` | parole chiave dell'autore |
| `categories` | `['Film & Animation']` | |
| `location` | `SAN DIEGO ZOO` | raro |
| `language` | `en` | lingua dell'audio, spesso `None` |

### Canale / autore

| Campo | Esempio |
|---|---|
| `channel` / `uploader` | `jawed` |
| `channel_id` | `UC4QobU6STFB0P71PMvOGN5A` |
| `channel_url` | `https://www.youtube.com/channel/UC...` |
| `uploader_id` | `@jawed` (handle) |
| `uploader_url` | `https://www.youtube.com/@jawed` |
| `channel_follower_count` | `6760000` (iscritti, arrotondato da YouTube) |
| `channel_is_verified` | `True` |
| `creators` | elenco dei coautori (video in collaborazione) |

### Statistiche

| Campo | Note |
|---|---|
| `view_count` | visualizzazioni |
| `like_count` | Mi piace |
| `comment_count` | numero di commenti (arrotondato) |
| `concurrent_view_count` | spettatori in diretta (solo live) |
| `average_rating` | sempre `None` su YouTube |

I **Non mi piace** non sono disponibili (YouTube li ha nascosti).

### Date e durata

| Campo | Esempio | Note |
|---|---|---|
| `upload_date` | `20050424` | `AAAAMMGG` |
| `timestamp` | `1114313512` | Unix, ora di pubblicazione |
| `release_timestamp` / `release_date` / `release_year` | | live e premiere programmate |
| `duration` | `19` | secondi |
| `duration_string` | `19`, `3:45`, `1:02:10` | |

### Stato e disponibilità

| Campo | Valori |
|---|---|
| `availability` | `public`, `unlisted`, `private`, `needs_auth`, `subscriber_only`, `premium_only` |
| `live_status` | `not_live`, `is_live`, `is_upcoming`, `was_live`, `post_live` |
| `is_live` / `was_live` | booleani |
| `media_type` | `video`, `short`, `livestream`, `clip` |
| `age_limit` | `0` oppure `18` |
| `playable_in_embed` | booleano |
| `_has_drm` | contenuti protetti (film a noleggio) |

### Miniature

- `thumbnail`: URL della miniatura migliore.
- `thumbnails`: lista (~45 voci) con `url`, `width`, `height`, `resolution`,
  `id`, `preference`. Da servire tramite `/api/img` (`proxyImg()`).

### Capitoli e heatmap

- `chapters`: `[{start_time, end_time, title}]`.
- `heatmap`: ~100 segmenti `{start_time, end_time, value}` con `value` da 0 a 1:
  è la curva dei "momenti più rivisti" mostrata sopra la barra di avanzamento.

### Sottotitoli

- `subtitles`: sottotitoli scritti dall'autore, per lingua.
- `automatic_captions`: sottotitoli automatici e traduzioni automatiche, per lingua.
- Ogni voce è `{ext, url, name}` con `ext` tra `json3`, `srv1`, `srv2`, `srv3`,
  `ttml`, `srt`, `vtt`.

### Formati (stream)

`formats` è la lista di tutti gli stream disponibili. Ogni formato ha:

| Campo | Significato |
|---|---|
| `format_id`, `format`, `format_note` | `251`, `audio only (medium)`, `1080p60` |
| `url` | URL diretto (scade dopo alcune ore) |
| `protocol` | `https`, `m3u8_native`, `http_dash_segments` |
| `ext`, `container`, `video_ext`, `audio_ext` | `mp4`, `webm`, `m4a`... |
| `vcodec`, `acodec` | `avc1...`, `vp9`, `av01...`, `mp4a.40.2`, `opus`; `none` se assente |
| `width`, `height`, `resolution`, `aspect_ratio` | |
| `fps`, `dynamic_range` | `30`, `60`; `SDR`, `HDR10`, `HLG` |
| `tbr`, `vbr`, `abr` | bitrate totale / video / audio (kbit/s) |
| `asr`, `audio_channels` | frequenza audio (Hz), canali |
| `filesize`, `filesize_approx` | byte |
| `language`, `language_preference` | tracce audio multilingua / doppiate |
| `has_drm` | |
| `quality`, `preference`, `source_preference` | priorità interna di yt-dlp |
| `http_headers`, `downloader_options` | header da usare per scaricare |
| `available_at` | |

Dopo la selezione del formato (`format=...`) compaiono anche
`requested_formats` (la coppia video+audio scelta), `requested_downloads`,
`format_id` (es. `395+251`) e i campi del formato scelto a livello principale
(`width`, `height`, `vcodec`, `acodec`, `fps`, `tbr`...).

### Metadati tecnici di yt-dlp

`webpage_url`, `original_url`, `webpage_url_basename`, `webpage_url_domain`,
`extractor` (`youtube`), `extractor_key`, `epoch` (ora dell'estrazione),
`_type`, `_version`, `_format_sort_fields`, `playlist`, `playlist_index`
(valorizzati se il video arriva da una playlist).

---

## 2. Commenti

Con l'opzione `getcomments=True` compare `comments`, una lista di:

| Campo | Note |
|---|---|
| `id`, `parent` | `parent` = `root` o l'ID del commento a cui risponde |
| `text` | |
| `like_count` | |
| `author`, `author_id`, `author_url`, `author_thumbnail` | |
| `author_is_uploader`, `author_is_verified` | |
| `is_pinned`, `is_favorited` | fissato / "cuore" dell'autore |
| `timestamp`, `_time_text` | `_time_text` = `6 years ago` |

Quantità e ordinamento si regolano con
`extractor_args={'youtube': {'max_comments': [...], 'comment_sort': ['top' | 'new']}}`.

---

## 3. Canale (`/@handle/videos`, `/shorts`, `/streams`, `/playlists`)

Risultato di tipo `playlist` (`extractor` = `youtube:tab`):

- Livello principale: `id` (= `channel_id`), `title` (`jawed - Videos`),
  `channel`, `uploader`, `uploader_id`, `uploader_url`, `channel_url`,
  `channel_follower_count`, `description`, `tags`, `thumbnails`
  (avatar e banner), `playlist_count`.
- `entries`: con `extract_flat=True` ogni video ha solo `id`, `url`, `title`,
  `duration`, `thumbnails`, `timestamp` (spesso `None`), `view_count` (non sempre).
  Per tutti gli altri campi serve un `extract_info()` sul singolo video.

---

## 4. Playlist (`/playlist?list=...`)

- Livello principale: `id`, `title`, `description`, `availability`,
  `modified_date` (ultimo aggiornamento), `view_count`, `playlist_count`,
  `thumbnails`, `channel`, `channel_id`, `uploader`, `uploader_id`,
  `uploader_url`, `channel_url`, `tags`, `requested_entries`.
- `entries`: come per il canale (vista "flat").

---

## 5. Ricerca (`ytsearchN:query`, `ytsearchdateN:query`)

Con `extract_flat=True` ogni risultato è già ricco:
`id`, `url`, `title`, `description` (estratto), `duration`, `view_count`,
`concurrent_view_count`, `live_status`, `channel`, `channel_id`,
`channel_url`, `channel_is_verified`, `uploader`, `uploader_id`,
`uploader_url`, `thumbnails`, `timestamp`, `release_timestamp`, `availability`.

---

## 6. Feed personali (richiedono i cookie dell'account)

| URL | Contenuto |
|---|---|
| `:ytsubs` / `:ytsubscriptions` | feed delle iscrizioni |
| `:ytrec` | consigliati della home |
| `:ythis` / `:ythistory` | cronologia |
| `:ytwatchlater` | Guarda più tardi |
| `:ytfav` | video piaciuti |
| `:ytnotif` | notifiche della campanella |
| `https://www.youtube.com/feed/channels` | elenco dei canali a cui si è iscritti |

Il formato delle `entries` è quello flat dei paragrafi 3–4.

---

## Cosa yt-dlp **non** fornisce

- Numero di Non mi piace.
- Post della scheda Community e sondaggi.
- Impostazione della campanella per un canale (tutte / personalizzate / nessuna).
- Iscritti esatti (YouTube li arrotonda).
- Dati di YouTube Studio (statistiche private, entrate).

---

## Campi già usati dal server

`id`, `title`, `description`, `uploader`, `uploader_id`, `upload_date`,
`modified_date`, `channel`, `channel_id`, `channel_follower_count`,
`channel_is_verified`, `view_count`, `like_count`, `comment_count`,
`comments`, `duration`, `thumbnails`, `tags`, `chapters`, `subtitles`,
`automatic_captions`, `requested_formats`, `acodec`, `playlist_count`,
`entries`, `url`.

Ancora **non usati** e interessanti: `heatmap`, `categories`, `live_status`,
`concurrent_view_count`, `media_type`, `age_limit`, `availability`,
`release_timestamp`, `creators`, `language` dei formati (audio multilingua),
`dynamic_range` (HDR), commenti `is_pinned` / `is_favorited` / `author_is_uploader`.

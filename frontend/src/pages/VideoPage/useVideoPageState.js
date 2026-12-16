import { useState, useEffect, useMemo } from "react";
import { api } from "../../api";
import { useCastContext } from "../../App";
import { useChannelAvatars } from "../../hooks/useChannelAvatars";
import { usePrefs } from "../../hooks/usePrefs";
import { useToast } from "../../hooks/useToast";
import { useVideoQuality } from "./useVideoQuality";
import { useVideoInfo } from "./useVideoInfo";
import { useRelatedVideos } from "./useRelatedVideos";
import { useSubtitleLanguages } from "./useSubtitleLanguages";
import { useTheaterMode } from "./useTheaterMode";

// Video da mandare al Chromecast. L'URL si costruisce in modo sincrono da
// videoId+quality (compat=1 → H.264/AAC): il rimux lato server parte solo
// quando la TV richiede davvero lo stream. A 1440p/4K il server passa al
// VP9 in WebM (l'unico 4K che un Chromecast decodifica), quindi cambia
// anche il contentType annunciato al receiver.
//
// Una diretta invece va al Chromecast come HLS (/api/live, letto
// nativamente dal receiver): `live` fa annunciare uno stream LIVE, e
// `audioSeparato` dice in che forma arrivano i segmenti (vedi buildMediaInfo).
function useCastMedia(videoId, quality, info) {
  const webm = quality === "2160" || quality === "1440";
  const live = info?.live_status === "is_live";
  return useMemo(() => ({
    streamUrl: live ? api.castLiveUrl(videoId) : api.castUrl(videoId, quality),
    contentType: live ? "application/x-mpegURL" : webm ? "video/webm" : "video/mp4",
    title: info?.title || "Video", channel: info?.channel || "",
    thumbnail: info?.thumbnail, duration: info?.duration, videoId,
    live, audioSeparato: !!info?.live_audio_separato,
  }), [videoId, quality, info, webm, live]);
}

// Salto chiesto da fuori dal player: un capitolo o una riga della trascrizione
// nel pannello descrizione. Il contatore `n` serve perché due tocchi sullo
// stesso capitolo sono due richieste distinte — senza, il secondo oggetto
// sarebbe identico al primo e l'effect nel player non scatterebbe.
function useSeekRequest() {
  const [seekRequest, setSeekRequest] = useState(null);
  const richiediSeek = t => setSeekRequest(r => ({ t, n: (r?.n || 0) + 1 }));
  return { seekRequest, richiediSeek };
}

/** Raccoglie tutto lo stato della pagina video, così index.jsx resta solo markup. */
export function useVideoPageState(videoId, authStatus) {
  const { prefs, pronte: prefsPronte } = usePrefs();
  const [quality, cambiaQualita] = useVideoQuality(prefsPronte, prefs.quality);
  const { addToast, ToastContainer } = useToast();
  const cast = useCastContext();
  const info = useVideoInfo(videoId, addToast);
  const related = useRelatedVideos(videoId);
  const subtitleLangs = useSubtitleLanguages(videoId);
  const [subtitleLang, setSubtitleLang] = useState("");
  const [subtitleSize, setSubtitleSize] = useState("normal");
  const [descExpanded, setDescExpanded] = useState(false);
  const [theater, toggleTheater] = useTheaterMode();
  const { seekRequest, richiediSeek } = useSeekRequest();

  useEffect(() => setSubtitleLang(""), [videoId]);

  // Cast: quando questo video sta girando sulla TV il player locale lascia il
  // posto a una schermata di stato — riprodurlo anche qui vorrebbe dire
  // scaricare due volte lo stesso stream.
  const isCasting = cast?.connected && cast?.castingVideoId === videoId;

  // Logo del canale: /api/watch non lo include (yt-dlp dà solo la copertina
  // del video), quindi lo risolviamo con lo stesso hook delle card.
  const channelAsList = useMemo(() => (info?.channel_id ? [info] : []), [info]);
  const channelAvatar = useChannelAvatars(channelAsList, authStatus?.authenticated)[info?.channel_id];
  const castMedia = useCastMedia(videoId, quality, info);

  return {
    prefs, quality, cambiaQualita, addToast, ToastContainer, cast, info, related,
    subtitleLangs, subtitleLang, setSubtitleLang, subtitleSize, setSubtitleSize,
    descExpanded, setDescExpanded, theater, toggleTheater, isCasting, channelAvatar, castMedia, seekRequest, richiediSeek,
    // "mi piace": lo stesso scope di scrittura di commenti/iscrizioni.
    canRate: !!authStatus?.can_comment,
  };
}

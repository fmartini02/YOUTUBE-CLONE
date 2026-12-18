import { formatDuration, formatViews, formatDate, proxyImg } from "../api";
import ChannelLink, { daLinkCanale } from "./ChannelLink";
import VideoCardMenu, { daMenuCard } from "./VideoCardMenu";
import WatchProgressBar from "./WatchProgressBar";

function Thumbnail({ video }) {
  return (
    <div className="thumbnail-wrap">
      {/* niente loading="lazy": nella WebView dell'APK le immagini lazy non
          partono finché lo schermo non è acceso e composto, e restavano vuote
          (le miniature ora passano comunque dal proxy locale, veloce). */}
      <img src={proxyImg(video.thumbnail)} alt={video.title} />
      {video.duration && <span className="duration">{formatDuration(video.duration)}</span>}
      <WatchProgressBar videoId={video.id} />
      {/* Sulla copertina non c'è nessun comando: cliccare ovunque fa partire
          il video, come su YouTube. Il download sta solo nella pagina video. */}
    </div>
  );
}

// Il separatore solo se c'è davvero qualcosa da separare: YouTube non dà le
// visualizzazioni per i video appena usciti, e senza questo la riga
// cominciava con un "• " orfano.
function videoStatsLine(video) {
  return [formatViews(video.views), formatDate(video.published, video.data_approssimata)]
    .filter(Boolean).join(" • ");
}

// referrerPolicy no-referrer: con il Referer di localhost i server
// yt3.ggpht.com rispondono 429 con una pagina HTML, e Chromium la blocca
// (ERR_BLOCKED_BY_ORB) — senza questo il logo resta vuoto.
function AvatarOrInitial({ video, avatar }) {
  return avatar
    ? <img src={proxyImg(avatar)} alt={video.channel} referrerPolicy="no-referrer" />
    : (video.channel || "?")[0];
}

function VideoMeta({ video, navigate, avatar }) {
  return (
    <div className="video-info">
      <ChannelLink channelId={video.channel_id} name={video.channel} navigate={navigate} className="avatar">
        <AvatarOrInitial video={video} avatar={avatar} />
      </ChannelLink>
      <div className="video-meta">
        <div className="video-title">{video.title}</div>
        <div className="video-channel">
          <ChannelLink channelId={video.channel_id} name={video.channel} navigate={navigate} />
        </div>
        <div className="video-stats">{videoStatsLine(video)}</div>
      </div>
      <VideoCardMenu video={video} />
    </div>
  );
}

export default function VideoCard({ video, navigate, onPlay, avatarUrl }) {
  const avatar = video.avatar || avatarUrl;

  return (
    <div
      className="video-card"
      onClick={e => {
        // Il tocco sul logo o sul nome del canale porta al canale, non al
        // video: qui si controlla la provenienza invece di fidarsi solo dello
        // stopPropagation del link (col dito quel click può non arrivare).
        // Lo stesso per il menu ⋮ (vedi VideoCardMenu).
        if (daLinkCanale(e) || daMenuCard(e)) return;
        navigate("video", { videoId: video.id });
      }}
    >
      <Thumbnail video={video} />
      <VideoMeta video={video} navigate={navigate} avatar={avatar} />
    </div>
  );
}

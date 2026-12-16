import { useState, useEffect, useCallback } from "react";
import { api } from "../../api";
import VideoCard from "../../components/VideoCard";
import { SkeletonGrid } from "./ChannelBody";
import { PAGE_SIZE } from "./channelMessages";

/**
 * Stato della scheda "Dirette" (/api/channel/<id>/streams): prima pagina
 * all'apertura della scheda, le altre a richiesta. Si carica solo aprendo
 * la scheda: chi guarda solo i video non paga un'estrazione in più.
 */
function useChannelStreams(channelId) {
  const [stato, setStato] = useState({ loading: true, video: [], hasMore: false, errore: false });
  useEffect(() => {
    let annullato = false;
    setStato({ loading: true, video: [], hasMore: false, errore: false });
    api.channelStreams(channelId, PAGE_SIZE, 0)
      .then(d => { if (!annullato) setStato({ loading: false, video: d.results || [], hasMore: !!d.has_more, errore: false }); })
      .catch(() => { if (!annullato) setStato({ loading: false, video: [], hasMore: false, errore: true }); });
    return () => { annullato = true; };
  }, [channelId]);
  const altre = useCallback(() => {
    api.channelStreams(channelId, PAGE_SIZE, stato.video.length).then(d => setStato(s => {
      const visti = new Set(s.video.map(v => v.id));
      return { ...s, video: [...s.video, ...(d.results || []).filter(v => !visti.has(v.id))], hasMore: !!d.has_more };
    })).catch(() => setStato(s => ({ ...s, hasMore: false })));
  }, [channelId, stato.video.length]);
  return { ...stato, altre };
}

/** Scheda "Dirette" di un canale: le schede hanno il badge LIVE / IN PROGRAMMA (vedi LiveBadge.jsx). */
export default function ChannelStreams({ channelId, navigate, avatar }) {
  const { loading, video, hasMore, errore, altre } = useChannelStreams(channelId);
  if (loading) return <SkeletonGrid count={8} />;
  if (!video.length) {
    return (
      <div style={{ textAlign: "center", padding: 60, color: "var(--text2)" }}>
        {errore ? "Il server non ha risposto. Riprova tra poco." : "Questo canale non ha dirette."}
      </div>
    );
  }
  return (
    <>
      <div className="video-grid">
        {video.map(v => <VideoCard key={v.id} video={v} navigate={navigate} avatarUrl={avatar} />)}
      </div>
      {hasMore && <div style={{ textAlign: "center", margin: 24 }}><button className="chip" onClick={altre}>Mostra altre</button></div>}
    </>
  );
}

import { useState } from "react";
import { CATEGORIES } from "./homeMessages";
import { useToast } from "../../hooks/useToast";
import { useChannelAvatars } from "../../hooks/useChannelAvatars";
import { useInfiniteScroll } from "../../hooks/useInfiniteScroll";
import { useHomeFeed } from "./useHomeFeed";
import CategoryChips from "./CategoryChips";
import ChannelBubbles from "./ChannelBubbles";
import EmptyHome, { InvitoCookie } from "./EmptyHome";
import HomeGrid, { SkeletonGrid } from "./HomeGrid";

// La riga "🎯 La tua home YouTube": c'è solo quando i video arrivano davvero
// dalla home dell'account (cookie validi), non dai ripieghi.
function FeedSourceBadge({ feed }) {
  if (feed.feedSource !== "youtube-home" || !feed.videos.length) return null;
  return (
    <div className="home-fonte">
      <span className="material-symbols-outlined" aria-hidden="true">person</span> La tua home YouTube
    </div>
  );
}

// La categoria scelta sopravvive all'andata e ritorno da un video (la home si
// smonta): Home → Musica → video → indietro torna su Musica (issue #31).
// sessionStorage e non le preferenze: riaprendo l'app si riparte da "Tutti".
const CHIAVE_CATEGORIA = "home-categoria";
function useCategoria() {
  const [category, setCategory] = useState(() => {
    const salvata = sessionStorage.getItem(CHIAVE_CATEGORIA);
    return CATEGORIES.includes(salvata) ? salvata : "Tutti";
  });
  const scegli = c => { sessionStorage.setItem(CHIAVE_CATEGORIA, c); setCategory(c); };
  return [category, scegli];
}

export default function HomePage({ navigate, authStatus }) {
  const [category, setCategory] = useCategoria();
  const feed = useHomeFeed(category);
  const { ToastContainer } = useToast();
  const avatars = useChannelAvatars(feed.videos, authStatus?.authenticated);
  const sentinelRef = useInfiniteScroll({ hasMore: feed.hasMore, loading: feed.loading || feed.loadingMore, onLoadMore: feed.loadMore });

  return (
    <div>
      {/* Solo sulla home vera: nelle altre categorie sotto si sta guardando
          il risultato di una ricerca, dove i canali iscritti non c'entrano. */}
      {category === "Tutti" && <ChannelBubbles navigate={navigate} authStatus={authStatus} />}
      <CategoryChips category={category} setCategory={setCategory} />
      <FeedSourceBadge feed={feed} />
      {feed.emptyReason === "no-cookies" && feed.videos.length > 0 && <InvitoCookie navigate={navigate} />}
      {feed.loading ? (
        <SkeletonGrid count={12} />
      ) : feed.videos.length === 0 ? (
        <EmptyHome emptyReason={feed.emptyReason} navigate={navigate} />
      ) : (
        <HomeGrid videos={feed.videos} navigate={navigate} avatars={avatars} sentinelRef={sentinelRef} loadingMore={feed.loadingMore} />
      )}
      <ToastContainer />
    </div>
  );
}

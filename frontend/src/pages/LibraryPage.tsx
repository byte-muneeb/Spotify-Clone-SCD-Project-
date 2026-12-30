import { Plus } from "lucide-react";
import { useState } from "react";
import { CreatePlaylistModal } from "../components/CreatePlaylistModal";
import { LibraryTabContent, type LibraryTab } from "../components/LibraryTabContent";
import { ErrorBanner, LoadingSkeleton } from "../components/StateViews";
import { useAsyncResource } from "../hooks/useAsyncResource";
import {
  fetchFollowedArtists,
  fetchLikedTracks,
  fetchRecentPlays,
} from "../services/libraryApi";
import { createPlaylist, fetchPlaylists } from "../services/playlistApi";
import { usePlayerStore } from "../stores/playerStore";
import { useQueueStore } from "../stores/queueStore";

const TABS: LibraryTab[] = ["playlists", "likes", "follows", "history"];

export function LibraryPage() {
  const [tab, setTab] = useState<LibraryTab>("playlists");
  const [modalOpen, setModalOpen] = useState(false);
  const playTrack = usePlayerStore((s) => s.playTrack);
  const enqueue = useQueueStore((s) => s.enqueue);

  const { data, status, error, reload } = useAsyncResource(
    async () => {
      const [playlists, likes, follows, history] = await Promise.all([
        fetchPlaylists(),
        fetchLikedTracks(),
        fetchFollowedArtists(),
        fetchRecentPlays(20),
      ]);
      return { playlists, likes, follows, history };
    },
    [],
  );

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 18 }}>
        <h1 style={{ fontSize: "1.85rem" }}>Your Library</h1>
        <button type="button" className="btn-primary" onClick={() => setModalOpen(true)}>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
            <Plus size={16} /> New Playlist
          </span>
        </button>
      </div>
      <div style={{ display: "flex", gap: 8, marginBottom: 20, flexWrap: "wrap" }}>
        {TABS.map((t) => (
          <button
            key={t}
            type="button"
            className={tab === t ? "btn-primary" : "btn-secondary"}
            onClick={() => setTab(t)}
          >
            {t[0].toUpperCase() + t.slice(1)}
          </button>
        ))}
      </div>
      {status === "loading" && <LoadingSkeleton count={4} />}
      {status === "error" && <ErrorBanner message={error ?? "Load failed."} onRetry={reload} />}
      {status === "success" && data && (
        <LibraryTabContent
          tab={tab}
          playlists={data.playlists}
          likes={data.likes}
          follows={data.follows}
          history={data.history}
          onPlay={playTrack}
          onEnqueue={enqueue}
        />
      )}
      <CreatePlaylistModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        onCreate={async (input) => {
          await createPlaylist(input);
          reload();
        }}
      />
    </div>
  );
}

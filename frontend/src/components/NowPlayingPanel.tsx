import { CheckCircle2, Music, PlusCircle, X } from "lucide-react";
import { Link } from "react-router-dom";
import { useQuickLibraryState } from "../hooks/useQuickLibraryState";
import { toggleLikeTrack } from "../services/libraryApi";
import { usePlayerStore } from "../stores/playerStore";
import { useQueueStore } from "../stores/queueStore";

export function NowPlayingPanel() {
  const track = usePlayerStore((s) => s.currentTrack);
  const toggleNowPlaying = usePlayerStore((s) => s.toggleNowPlaying);
  const nextItem = useQueueStore((s) => s.queue[0] ?? null);
  const { likedIds, setTrackLiked } = useQuickLibraryState();
  const isLiked = Boolean(track?.id && likedIds.has(track.id));

  const handleLike = async () => {
    if (!track?.id) return;
    const res = await toggleLikeTrack(track.id);
    setTrackLiked(track.id, res.liked);
  };

  return (
    <aside className="npv-panel" aria-label="Now Playing View">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <span style={{ fontWeight: 700, fontSize: "0.95rem" }}>Now Playing</span>
        <button type="button" className="btn-icon" aria-label="Close Now Playing" onClick={toggleNowPlaying}>
          <X size={17} />
        </button>
      </div>
      {!track ? (
        <div className="card" style={{ padding: 20, textAlign: "center" }}>
          <Music size={36} color="#b3b3b3" style={{ marginBottom: 10 }} />
          <p style={{ fontWeight: 600 }}>Nothing playing</p>
          <p className="muted" style={{ marginTop: 4 }}>Pick any track to see artwork, artist info, and Up Next.</p>
        </div>
      ) : (
        <>
          {track.artwork_url ? (
            <img src={track.artwork_url} alt={track.title} style={{ width: "100%", aspectRatio: "1/1", objectFit: "cover", borderRadius: 8 }} />
          ) : (
            <div style={{ width: "100%", aspectRatio: "1/1", borderRadius: 8, background: "#282828", display: "flex", alignItems: "center", justifyContent: "center" }}>
              <Music size={48} color="#b3b3b3" />
            </div>
          )}
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
            <div style={{ minWidth: 0, flex: 1 }}>
              <div style={{ fontWeight: 800, fontSize: "1.2rem" }} className="truncate">{track.title}</div>
              <Link to={`/artist/${encodeURIComponent(track.artist_name)}`} className="muted truncate" style={{ display: "block" }}>
                {track.artist_name}
              </Link>
            </div>
            {track.id && (
              <button type="button" className="btn-icon" aria-label={isLiked ? "Remove from Liked Songs" : "Save to Liked Songs"} onClick={() => void handleLike()}>
                {isLiked ? <CheckCircle2 size={20} color="#1ed760" /> : <PlusCircle size={20} color="#b3b3b3" />}
              </button>
            )}
          </div>
          <div className="card" style={{ padding: 14 }}>
            <div style={{ fontWeight: 700, fontSize: "0.9rem", marginBottom: 6 }}>About the artist</div>
            <Link to={`/artist/${encodeURIComponent(track.artist_name)}`} style={{ fontWeight: 700, display: "block" }}>
              {track.artist_name}
            </Link>
            <p className="muted" style={{ marginTop: 4 }}>Genre: {track.genre || "Music"} · Source: {track.provider}</p>
          </div>
          <div className="card" style={{ padding: 14 }}>
            <div style={{ fontWeight: 700, fontSize: "0.9rem", marginBottom: 8 }}>Credits</div>
            <div style={{ fontSize: "0.85rem", fontWeight: 600 }}>{track.artist_name}</div>
            <div className="muted" style={{ fontSize: "0.78rem", marginBottom: 6 }}>Main Artist</div>
            <div style={{ fontSize: "0.85rem", fontWeight: 600 }}>{track.provider.toUpperCase()}</div>
            <div className="muted" style={{ fontSize: "0.78rem" }}>Catalog Source</div>
          </div>
          {nextItem && (
            <div className="card" style={{ padding: 14 }}>
              <div className="muted" style={{ fontWeight: 700, marginBottom: 8 }}>Next in queue</div>
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <div style={{ width: 40, height: 40, borderRadius: 4, background: "#282828", overflow: "hidden", flexShrink: 0 }}>
                  {nextItem.track.artwork_url && (
                    <img src={nextItem.track.artwork_url} alt={nextItem.track.title} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                  )}
                </div>
                <div className="truncate">
                  <div className="truncate" style={{ fontWeight: 600, fontSize: "0.9rem" }}>{nextItem.track.title}</div>
                  <div className="muted truncate">{nextItem.track.artist_name}</div>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </aside>
  );
}

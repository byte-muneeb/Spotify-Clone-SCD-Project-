import { Heart, List, Play } from "lucide-react";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StateViews";
import { TrackQuickActions } from "../components/TrackQuickActions";
import { TrackRow } from "../components/TrackRow";
import { useAsyncResource } from "../hooks/useAsyncResource";
import { useQuickLibraryState } from "../hooks/useQuickLibraryState";
import { fetchLikedTracks } from "../services/libraryApi";
import { usePlayerStore } from "../stores/playerStore";
import { useQueueStore } from "../stores/queueStore";
import type { Track } from "../types/track";

export function LikedSongsPage() {
  const playTrack = usePlayerStore((s) => s.playTrack);
  const enqueue = useQueueStore((s) => s.enqueue);
  const enqueueMany = useQueueStore((s) => s.enqueueMany);
  const { playlists, likedIds, setTrackLiked } = useQuickLibraryState();
  const { data, status, error, reload } = useAsyncResource(fetchLikedTracks, []);

  if (status === "loading") return <LoadingSkeleton count={5} />;
  if (status === "error" || !data) {
    return <ErrorBanner message={error ?? "Unable to load Liked Songs."} onRetry={reload} />;
  }

  const tracks: Track[] = data.map((r) => r.tracks).filter((t): t is Track => Boolean(t));
  const playAll = () => {
    if (tracks.length === 0) return;
    playTrack(tracks[0]);
    if (tracks.length > 1) enqueueMany(tracks.slice(1));
  };

  return (
    <div>
      <section className="hero-banner liked-hero">
        <div className="hero-art liked-badge" style={{ width: 192, height: 192, borderRadius: 6 }}>
          <Heart size={76} fill="#fff" color="#fff" />
        </div>
        <div style={{ minWidth: 0, flex: 1 }}>
          <span style={{ fontSize: "0.78rem", fontWeight: 700, textTransform: "uppercase" }}>Playlist</span>
          <h1 className="hero-title" style={{ margin: "6px 0 10px" }}>Liked Songs</h1>
          <p className="muted" style={{ fontWeight: 600 }}>
            {tracks.length} {tracks.length === 1 ? "song" : "songs"}
          </p>
        </div>
      </section>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 20 }}>
        <button
          type="button"
          className="play-fab-green play-fab-lg"
          aria-label="Play all liked songs"
          onClick={playAll}
          disabled={tracks.length === 0}
        >
          <Play size={24} fill="#000" />
        </button>
        <span className="muted" style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: "0.86rem", fontWeight: 600 }}>
          List <List size={16} />
        </span>
      </div>
      <div className="track-table-head">
        <span>#</span><span /><span>Title</span><span>Genre</span><span>Time</span><span />
      </div>
      {tracks.length === 0 ? (
        <EmptyState title="Songs you like will appear here" subtitle="Save songs by tapping the heart icon." />
      ) : (
        tracks.map((track, idx) => (
          <TrackRow
            key={track.id ?? `${track.provider}:${track.provider_track_id}`}
            track={track}
            index={idx}
            onPlay={playTrack}
            onEnqueue={enqueue}
            extraActions={
              <TrackQuickActions
                track={track}
                playlists={playlists}
                likedIds={likedIds}
                onLikedChange={(id, liked) => {
                  setTrackLiked(id, liked);
                  if (!liked) reload();
                }}
              />
            }
          />
        ))
      )}
    </div>
  );
}

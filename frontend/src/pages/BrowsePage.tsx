import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StateViews";
import { TrackQuickActions } from "../components/TrackQuickActions";
import { TrackRow } from "../components/TrackRow";
import { useAsyncResource } from "../hooks/useAsyncResource";
import { useQuickLibraryState } from "../hooks/useQuickLibraryState";
import { browseTracks } from "../services/discoveryApi";
import { usePlayerStore } from "../stores/playerStore";
import { useQueueStore } from "../stores/queueStore";

const CATEGORIES = [
  { name: "Electronic", bg: "linear-gradient(135deg, #0d73ec, #1e3264)" },
  { name: "Hip-Hop/Rap", bg: "linear-gradient(135deg, #dc148c, #8c1932)" },
  { name: "Jazz", bg: "linear-gradient(135deg, #477d95, #1e3264)" },
  { name: "Lo-Fi", bg: "linear-gradient(135deg, #8d67ab, #503750)" },
  { name: "Pop", bg: "linear-gradient(135deg, #148a08, #006450)" },
  { name: "Rock", bg: "linear-gradient(135deg, #e8115b, #b02897)" },
];

export function BrowsePage() {
  const [params, setParams] = useSearchParams();
  const genre = params.get("genre") || "Electronic";
  const [offset, setOffset] = useState(0);
  const playTrack = usePlayerStore((s) => s.playTrack);
  const enqueue = useQueueStore((s) => s.enqueue);
  const { playlists, likedIds, setTrackLiked } = useQuickLibraryState();

  const { data, status, error, reload } = useAsyncResource(
    () => browseTracks(genre, undefined, 20, offset),
    [genre, offset],
  );

  const selectGenre = (next: string) => {
    setOffset(0);
    setParams({ genre: next });
  };

  return (
    <div>
      <h1 style={{ fontSize: "1.85rem", fontWeight: 800, marginBottom: 16 }}>Browse all</h1>
      <div className="category-grid">
        {CATEGORIES.map((cat) => (
          <button
            key={cat.name}
            type="button"
            className={`category-card${cat.name === genre ? " selected" : ""}`}
            style={{ background: cat.bg }}
            onClick={() => selectGenre(cat.name)}
          >
            {cat.name}
          </button>
        ))}
      </div>
      <h2 style={{ fontSize: "1.35rem", marginBottom: 12 }}>{genre}</h2>
      <div className="track-table-head">
        <span>#</span><span /><span>Title</span><span>Genre</span><span>Time</span><span />
      </div>
      {status === "loading" && <LoadingSkeleton count={6} />}
      {status === "error" && <ErrorBanner message={error ?? "Browse failed."} onRetry={reload} />}
      {status === "success" && data && (
        <>
          {data.tracks.length === 0 ? (
            <EmptyState title={`No ${genre} tracks found`} subtitle="Try another genre or search live providers." />
          ) : (
            data.tracks.map((track, idx) => (
              <TrackRow
                key={`${track.provider}:${track.provider_track_id}`}
                track={track}
                index={offset + idx}
                onPlay={playTrack}
                onEnqueue={enqueue}
                extraActions={<TrackQuickActions track={track} playlists={playlists} likedIds={likedIds} onLikedChange={setTrackLiked} />}
              />
            ))
          )}
          <div style={{ display: "flex", gap: 10, marginTop: 16 }}>
            <button type="button" className="btn-secondary" disabled={offset === 0} onClick={() => setOffset((o) => Math.max(0, o - 20))}>Previous</button>
            <button type="button" className="btn-secondary" disabled={data.tracks.length < 20} onClick={() => setOffset((o) => o + 20)}>Next</button>
          </div>
        </>
      )}
    </div>
  );
}

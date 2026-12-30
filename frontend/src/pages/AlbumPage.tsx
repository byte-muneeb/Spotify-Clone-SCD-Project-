import { Play } from "lucide-react";
import { useParams } from "react-router-dom";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StateViews";
import { TrackRow } from "../components/TrackRow";
import { useAsyncResource } from "../hooks/useAsyncResource";
import { fetchAlbumPage } from "../services/discoveryApi";
import { usePlayerStore } from "../stores/playerStore";
import { useQueueStore } from "../stores/queueStore";

export function AlbumPage() {
  const { id = "" } = useParams();
  const playTrack = usePlayerStore((s) => s.playTrack);
  const enqueue = useQueueStore((s) => s.enqueue);
  const enqueueMany = useQueueStore((s) => s.enqueueMany);

  const { data, status, error, reload } = useAsyncResource(
    () => fetchAlbumPage(id),
    [id],
  );

  if (status === "loading") return <LoadingSkeleton count={4} />;
  if (status === "error" || !data) {
    return <ErrorBanner message={error ?? "Album not found."} onRetry={reload} />;
  }

  const title = data.tracks[0]?.album_title || `Album ${data.album_id}`;
  const playAll = () => {
    if (data.tracks.length === 0) return;
    playTrack(data.tracks[0]);
    if (data.tracks.length > 1) enqueueMany(data.tracks.slice(1));
  };

  return (
    <div>
      <section style={{ marginBottom: 24 }}>
        <p className="muted">Album</p>
        <h1 style={{ fontSize: "2.1rem", marginBottom: 8 }}>{title}</h1>
        <p className="muted" style={{ marginBottom: 14 }}>
          {data.tracks.length} tracks · {data.metrics.total_minutes} min total
        </p>
        <button type="button" className="btn-primary" onClick={playAll}>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
            <Play size={16} fill="#000" /> Play Album
          </span>
        </button>
      </section>
      {data.tracks.length === 0 ? (
        <EmptyState title="Empty album" subtitle="No tracks found in this album." />
      ) : (
        data.tracks.map((track, idx) => (
          <TrackRow
            key={`${track.provider}:${track.provider_track_id}`}
            track={track}
            index={idx}
            onPlay={playTrack}
            onEnqueue={enqueue}
          />
        ))
      )}
    </div>
  );
}

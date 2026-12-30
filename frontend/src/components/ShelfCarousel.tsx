import type { Track } from "../types/track";
import { TrackCard } from "./TrackCard";

interface ShelfCarouselProps {
  title: string;
  tracks: Track[];
  onPlayTrack: (track: Track) => void;
}

export function ShelfCarousel({
  title,
  tracks,
  onPlayTrack,
}: ShelfCarouselProps) {
  if (tracks.length === 0) return null;

  return (
    <section style={{ marginBottom: 28 }}>
      <h2 style={{ fontSize: "1.25rem", marginBottom: 14 }}>{title}</h2>
      <div className="card-grid">
        {tracks.slice(0, 8).map((track) => (
          <TrackCard
            key={`${track.provider}:${track.provider_track_id}`}
            track={track}
            onPlay={onPlayTrack}
          />
        ))}
      </div>
    </section>
  );
}

import { Music, Pause, Play } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { usePlayerStore } from "../stores/playerStore";
import type { Track } from "../types/track";

interface TrackCardProps {
  track: Track;
  onPlay: (track: Track) => void;
}

export function TrackCard({ track, onPlay }: TrackCardProps) {
  const [imgErr, setImgErr] = useState(false);
  const current = usePlayerStore((s) => s.currentTrack);
  const isPlaying = usePlayerStore((s) => s.isPlaying);
  const togglePlay = usePlayerStore((s) => s.togglePlay);
  const isCurrent = current?.provider_track_id === track.provider_track_id;

  const handlePlay = () => {
    if (isCurrent) togglePlay();
    else onPlay(track);
  };

  return (
    <article className="track-card">
      <div style={{ position: "relative", aspectRatio: "1/1", width: "100%" }}>
        {track.artwork_url && !imgErr ? (
          <img
            src={track.artwork_url}
            alt={track.title}
            onError={() => setImgErr(true)}
            style={{ width: "100%", height: "100%", objectFit: "cover", borderRadius: 6 }}
          />
        ) : (
          <div style={{
            width: "100%", height: "100%", borderRadius: 6, background: "#282828",
            display: "flex", alignItems: "center", justifyContent: "center",
          }}>
            <Music size={34} color="#b3b3b3" />
          </div>
        )}
        <button
          type="button"
          className="play-fab-green card-fab"
          aria-label={isCurrent && isPlaying ? `Pause ${track.title}` : `Play ${track.title}`}
          onClick={handlePlay}
          style={isCurrent && isPlaying ? { opacity: 1, transform: "translateY(0)" } : undefined}
        >
          {isCurrent && isPlaying ? <Pause size={20} fill="#000" /> : <Play size={20} fill="#000" />}
        </button>
      </div>
      <div className="truncate" style={{ fontWeight: 700, color: isCurrent ? "var(--accent)" : undefined }}>
        {track.title}
      </div>
      <Link to={`/artist/${encodeURIComponent(track.artist_name)}`} className="muted truncate">
        {track.artist_name}
      </Link>
    </article>
  );
}

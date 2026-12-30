import { Music, Play } from "lucide-react";
import { Link } from "react-router-dom";
import type { Track } from "../types/track";

interface SearchTopResultCardProps {
  track: Track;
  onPlay: (track: Track) => void;
}

export function SearchTopResultCard({ track, onPlay }: SearchTopResultCardProps) {
  return (
    <div>
      <h2 style={{ fontSize: "1.3rem", fontWeight: 800, marginBottom: 12 }}>Top result</h2>
      <div className="top-result-card" onClick={() => onPlay(track)}>
        {track.artwork_url ? (
          <img
            src={track.artwork_url}
            alt={track.title}
            style={{ width: 92, height: 92, borderRadius: 8, objectFit: "cover" }}
          />
        ) : (
          <div style={{ width: 92, height: 92, borderRadius: 8, background: "#282828", display: "flex", alignItems: "center", justifyContent: "center" }}>
            <Music size={34} color="#b3b3b3" />
          </div>
        )}
        <div className="truncate" style={{ fontSize: "1.6rem", fontWeight: 800 }}>{track.title}</div>
        <div className="muted">
          Song ·{" "}
          <Link to={`/artist/${encodeURIComponent(track.artist_name)}`} onClick={(e) => e.stopPropagation()} style={{ color: "#fff", fontWeight: 600 }}>
            {track.artist_name}
          </Link>
        </div>
        <button
          type="button"
          className="play-fab-green card-fab"
          aria-label={`Play ${track.title}`}
          onClick={(e) => { e.stopPropagation(); onPlay(track); }}
        >
          <Play size={20} fill="#000" />
        </button>
      </div>
    </div>
  );
}

import { Heart, ListPlus, Music, Pause, Play } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { usePlayerStore } from "../stores/playerStore";
import type { Track } from "../types/track";

interface TrackRowProps {
  track: Track;
  index: number;
  isLiked?: boolean;
  onPlay: (track: Track) => void;
  onEnqueue: (track: Track) => void;
  onToggleLike?: (track: Track) => void;
  extraActions?: React.ReactNode;
}

function formatDuration(ms: number): string {
  const sec = Math.max(0, Math.floor(ms / 1000));
  return `${Math.floor(sec / 60)}:${(sec % 60).toString().padStart(2, "0")}`;
}

export function TrackRow({
  track, index, isLiked = false, onPlay, onEnqueue, onToggleLike, extraActions,
}: TrackRowProps) {
  const [imgErr, setImgErr] = useState(false);
  const current = usePlayerStore((s) => s.currentTrack);
  const isPlaying = usePlayerStore((s) => s.isPlaying);
  const togglePlay = usePlayerStore((s) => s.togglePlay);
  const isCurrent = current?.provider_track_id === track.provider_track_id;

  const handlePlayClick = () => {
    if (isCurrent) togglePlay();
    else onPlay(track);
  };

  return (
    <div className="track-row" onDoubleClick={handlePlayClick}>
      <button
        type="button"
        className="track-idx-btn"
        aria-label={isCurrent && isPlaying ? `Pause ${track.title}` : `Play ${track.title}`}
        onClick={handlePlayClick}
      >
        <span className="track-idx-num" style={isCurrent ? { color: "#1ed760" } : undefined}>
          {index + 1}
        </span>
        <span className="track-idx-play">
          {isCurrent && isPlaying ? <Pause size={14} fill="#1ed760" color="#1ed760" /> : <Play size={14} fill="#fff" color="#fff" />}
        </span>
      </button>
      {track.artwork_url && !imgErr ? (
        <img
          src={track.artwork_url}
          alt={track.title}
          onError={() => setImgErr(true)}
          style={{ width: 40, height: 40, borderRadius: 4, objectFit: "cover" }}
        />
      ) : (
        <div style={{ width: 40, height: 40, borderRadius: 4, background: "#2a2a2a", display: "flex", alignItems: "center", justifyContent: "center" }}>
          <Music size={16} color="#b3b3b3" />
        </div>
      )}
      <div style={{ minWidth: 0 }}>
        <div className="truncate" style={{ fontWeight: 600, color: isCurrent ? "#1ed760" : "#fff" }}>
          {track.title}
        </div>
        <Link to={`/artist/${encodeURIComponent(track.artist_name)}`} className="muted truncate" style={{ display: "block" }}>
          {track.artist_name}
        </Link>
      </div>
      <span className="muted truncate">{track.genre}</span>
      <span className="muted">{formatDuration(track.duration_ms)}</span>
      <div style={{ display: "flex", justifyContent: "flex-end", gap: 4 }}>
        {onToggleLike && (
          <button type="button" className="btn-icon" aria-label={isLiked ? "Unlike track" : "Like track"} onClick={() => onToggleLike(track)}>
            <Heart size={16} color={isLiked ? "#1ed760" : "#b3b3b3"} fill={isLiked ? "#1ed760" : "none"} />
          </button>
        )}
        <button type="button" className="btn-icon" aria-label="Add to queue" onClick={() => onEnqueue(track)}>
          <ListPlus size={16} />
        </button>
        {extraActions}
      </div>
    </div>
  );
}

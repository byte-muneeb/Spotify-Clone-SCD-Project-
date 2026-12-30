import {
  Pause, Play, Repeat, Repeat1, Shuffle, SkipBack, SkipForward,
} from "lucide-react";
import { usePlayerStore } from "../stores/playerStore";
import { useQueueStore } from "../stores/queueStore";

interface PlaybackControlsProps {
  onSeek: (sec: number) => void;
  onNext: () => void;
  onPrev: () => void;
}

function fmtTime(sec: number): string {
  const s = Math.max(0, Math.floor(sec));
  return `${Math.floor(s / 60)}:${(s % 60).toString().padStart(2, "0")}`;
}

export function PlaybackControls({ onSeek, onNext, onPrev }: PlaybackControlsProps) {
  const isPlaying = usePlayerStore((s) => s.isPlaying);
  const positionSec = usePlayerStore((s) => s.positionSec);
  const durationSec = usePlayerStore((s) => s.durationSec);
  const togglePlay = usePlayerStore((s) => s.togglePlay);
  const shuffle = useQueueStore((s) => s.shuffle);
  const repeat = useQueueStore((s) => s.repeat);
  const toggleShuffle = useQueueStore((s) => s.toggleShuffle);
  const cycleRepeat = useQueueStore((s) => s.cycleRepeat);

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 6 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
        <button
          type="button"
          className="btn-icon"
          aria-label="Toggle shuffle"
          onClick={toggleShuffle}
          style={{ color: shuffle ? "var(--accent)" : undefined }}
        >
          <Shuffle size={16} />
        </button>
        <button type="button" className="btn-icon" aria-label="Previous" onClick={onPrev}>
          <SkipBack size={18} fill="currentColor" />
        </button>
        <button
          type="button"
          className="play-fab-white"
          aria-label={isPlaying ? "Pause" : "Play"}
          onClick={togglePlay}
        >
          {isPlaying ? <Pause size={17} fill="#000" /> : <Play size={17} fill="#000" />}
        </button>
        <button type="button" className="btn-icon" aria-label="Next" onClick={onNext}>
          <SkipForward size={18} fill="currentColor" />
        </button>
        <button
          type="button"
          className="btn-icon"
          aria-label={`Repeat mode: ${repeat}`}
          onClick={cycleRepeat}
          style={{ color: repeat !== "off" ? "var(--accent)" : undefined }}
        >
          {repeat === "one" ? <Repeat1 size={16} /> : <Repeat size={16} />}
        </button>
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 8, width: "100%" }}>
        <span className="muted" style={{ fontSize: "0.72rem", minWidth: 34, textAlign: "right" }}>
          {fmtTime(positionSec)}
        </span>
        <input
          type="range"
          className="sp-range"
          aria-label="Seek position"
          min={0}
          max={Math.max(1, durationSec)}
          value={Math.min(positionSec, Math.max(1, durationSec))}
          onChange={(e) => onSeek(Number(e.target.value))}
          style={{ flex: 1 }}
        />
        <span className="muted" style={{ fontSize: "0.72rem", minWidth: 34 }}>
          {fmtTime(durationSec)}
        </span>
      </div>
    </div>
  );
}

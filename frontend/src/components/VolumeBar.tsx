import { ListMusic, Radio, SquarePlay, Volume2, VolumeX } from "lucide-react";
import { Link } from "react-router-dom";
import { usePlayerStore } from "../stores/playerStore";
import { useQueueStore } from "../stores/queueStore";

export function VolumeBar() {
  const volume = usePlayerStore((s) => s.volume);
  const muted = usePlayerStore((s) => s.muted);
  const queueOpen = usePlayerStore((s) => s.queueDrawerOpen);
  const nowPlayingOpen = usePlayerStore((s) => s.nowPlayingOpen);
  const setVolume = usePlayerStore((s) => s.setVolume);
  const toggleMute = usePlayerStore((s) => s.toggleMute);
  const toggleQueueDrawer = usePlayerStore((s) => s.toggleQueueDrawer);
  const toggleNowPlaying = usePlayerStore((s) => s.toggleNowPlaying);
  const queueCount = useQueueStore((s) => s.queue.length);

  return (
    <div style={{ display: "flex", alignItems: "center", justifyContent: "flex-end", gap: 8 }}>
      <button
        type="button"
        className="btn-icon"
        aria-label="Toggle Now Playing View"
        title="Now Playing View"
        onClick={toggleNowPlaying}
        style={{ color: nowPlayingOpen ? "var(--accent)" : undefined }}
      >
        <SquarePlay size={18} />
      </button>
      <Link to="/jam" className="btn-icon" aria-label="Open Jam Room" title="Live Jam Room">
        <Radio size={18} />
      </Link>
      <button
        type="button"
        className="btn-icon"
        aria-label="Toggle queue drawer"
        title="Queue"
        onClick={toggleQueueDrawer}
        style={{ color: queueOpen ? "var(--accent)" : undefined }}
      >
        <ListMusic size={18} />
        {queueCount > 0 && <span style={{ fontSize: "0.72rem", marginLeft: 3 }}>{queueCount}</span>}
      </button>
      <button type="button" className="btn-icon" aria-label={muted ? "Unmute" : "Mute"} onClick={toggleMute}>
        {muted || volume === 0 ? <VolumeX size={18} /> : <Volume2 size={18} />}
      </button>
      <input
        type="range"
        className="sp-range"
        aria-label="Volume"
        min={0}
        max={1}
        step={0.02}
        value={muted ? 0 : volume}
        onChange={(e) => setVolume(Number(e.target.value))}
        style={{ width: 92 }}
      />
    </div>
  );
}

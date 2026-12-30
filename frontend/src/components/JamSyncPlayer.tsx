import { Pause, Play, RefreshCw, SkipForward } from "lucide-react";
import type { JamRole, JamSyncSnapshot } from "../types/jam";

interface JamSyncPlayerProps {
  room: JamSyncSnapshot;
  myRole: JamRole;
  syncStatus: "synced" | "resyncing";
  onTogglePlay: () => void;
  onSkipNext: () => void;
  onResync: () => void;
}

export function JamSyncPlayer({
  room, myRole, syncStatus, onTogglePlay, onSkipNext, onResync,
}: JamSyncPlayerProps) {
  const canControl = myRole === "host" || myRole === "co_host";

  return (
    <section className="card" style={{ padding: 18, display: "flex", flexDirection: "column", gap: 12 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
        <div>
          <div style={{ fontSize: "0.8rem" }} className="muted">Synchronized Playback</div>
          <div style={{ fontWeight: 700, fontSize: "1.1rem" }}>
            {room.current_track_id ? `Track ${room.current_track_id.slice(0, 8)}` : "No track selected yet"}
          </div>
        </div>
        <span
          className="chip"
          style={{
            background: syncStatus === "synced" ? "rgba(29,185,84,0.18)" : "rgba(255,193,7,0.2)",
            color: syncStatus === "synced" ? "var(--accent)" : "#ffc107",
          }}
        >
          {syncStatus === "synced" ? "Synced (<= 0.4s)" : "Resyncing..."}
        </span>
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
        {canControl ? (
          <>
            <button type="button" className="btn-primary" onClick={onTogglePlay}>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                {room.is_playing ? <Pause size={16} /> : <Play size={16} />}
                {room.is_playing ? "Pause Room" : "Play Room"}
              </span>
            </button>
            <button type="button" className="btn-secondary" onClick={onSkipNext}>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <SkipForward size={16} /> Next Upvoted
              </span>
            </button>
          </>
        ) : (
          <span className="muted">Listening along with host ({room.is_playing ? "Playing" : "Paused"})</span>
        )}
        <button type="button" className="btn-secondary" onClick={onResync}>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
            <RefreshCw size={15} /> Resync to Host
          </span>
        </button>
      </div>
    </section>
  );
}

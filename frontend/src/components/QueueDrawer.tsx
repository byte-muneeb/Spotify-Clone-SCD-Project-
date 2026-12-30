import { Trash2, X } from "lucide-react";
import { usePlayerStore } from "../stores/playerStore";
import { useQueueStore } from "../stores/queueStore";

export function QueueDrawer() {
  const open = usePlayerStore((s) => s.queueDrawerOpen);
  const current = usePlayerStore((s) => s.currentTrack);
  const toggleOpen = usePlayerStore((s) => s.toggleQueueDrawer);
  const playTrack = usePlayerStore((s) => s.playTrack);
  const queue = useQueueStore((s) => s.queue);
  const removeAt = useQueueStore((s) => s.removeAt);
  const clearQueue = useQueueStore((s) => s.clearQueue);

  if (!open) return null;

  return (
    <aside className="drawer" aria-label="Playback queue">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h3>Play Queue</h3>
        <button type="button" className="btn-icon" aria-label="Close queue" onClick={toggleOpen}>
          <X size={18} />
        </button>
      </div>
      {current && (
        <div>
          <p className="muted" style={{ marginBottom: 6 }}>Now Playing</p>
          <div className="track-card" style={{ padding: 10 }}>
            <div className="truncate" style={{ fontWeight: 700 }}>{current.title}</div>
            <div className="muted truncate">{current.artist_name}</div>
          </div>
        </div>
      )}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <p className="muted">Next Up ({queue.length})</p>
        {queue.length > 0 && (
          <button type="button" className="muted" onClick={clearQueue}>
            Clear queue
          </button>
        )}
      </div>
      {queue.length === 0 ? (
        <p className="muted">Queue is empty. Add tracks from any list.</p>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          {queue.map((item, idx) => (
            <div
              key={item.key}
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: 8,
                padding: "6px 8px",
                borderRadius: 6,
                background: "var(--bg-card)",
              }}
            >
              <button
                type="button"
                style={{ textAlign: "left", minWidth: 0, flex: 1 }}
                onClick={() => {
                  removeAt(idx);
                  playTrack(item.track);
                }}
              >
                <div className="truncate" style={{ fontWeight: 600 }}>
                  {item.track.title}
                </div>
                <div className="muted truncate">{item.track.artist_name}</div>
              </button>
              <button
                type="button"
                className="btn-icon"
                aria-label={`Remove ${item.track.title}`}
                onClick={() => removeAt(idx)}
              >
                <Trash2 size={15} />
              </button>
            </div>
          ))}
        </div>
      )}
    </aside>
  );
}

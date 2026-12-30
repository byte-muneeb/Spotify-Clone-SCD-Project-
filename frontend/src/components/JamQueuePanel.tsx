import { Plus, ThumbsUp, Trash2 } from "lucide-react";
import { useState } from "react";
import { searchCatalog } from "../services/discoveryApi";
import type { JamQueueItem, JamRole } from "../types/jam";
import type { Track } from "../types/track";

interface JamQueuePanelProps {
  queue: JamQueueItem[];
  currentUserId: string;
  myRole: JamRole;
  allowGuestQueue: boolean;
  onAddTrack: (trackId: string) => void;
  onToggleVote: (itemId: string) => void;
  onRemoveItem: (itemId: string) => void;
}

export function JamQueuePanel({
  queue, currentUserId, myRole, allowGuestQueue, onAddTrack, onToggleVote, onRemoveItem,
}: JamQueuePanelProps) {
  const [query, setQuery] = useState("");
  const [matches, setMatches] = useState<Track[]>([]);
  const canAdd = myRole !== "listener" || allowGuestQueue;
  const canRemove = myRole === "host" || myRole === "co_host";

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    const res = await searchCatalog({ q: query.trim() });
    setMatches(res.tracks.filter((t) => Boolean(t.id)).slice(0, 5));
  };

  return (
    <section className="card" style={{ padding: 16 }}>
      <h2 style={{ fontSize: "1.05rem", marginBottom: 12 }}>Collaborative Queue ({queue.length})</h2>
      {canAdd ? (
        <form onSubmit={(e) => void handleSearch(e)} style={{ display: "flex", gap: 8, marginBottom: 12 }}>
          <input
            placeholder="Search cached tracks to add..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            style={{ flex: 1 }}
          />
          <button type="submit" className="btn-secondary">Find</button>
        </form>
      ) : (
        <p className="muted" style={{ marginBottom: 12 }}>Host disabled guest queue additions.</p>
      )}
      {matches.length > 0 && (
        <div style={{ display: "flex", flexDirection: "column", gap: 6, marginBottom: 14 }}>
          {matches.map((t) => (
            <div key={t.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span className="truncate">{t.title} — {t.artist_name}</span>
              <button
                type="button"
                className="btn-icon"
                aria-label={`Add ${t.title}`}
                onClick={() => { if (t.id) onAddTrack(t.id); setMatches([]); setQuery(""); }}
              >
                <Plus size={15} />
              </button>
            </div>
          ))}
        </div>
      )}
      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        {queue.length === 0 ? (
          <p className="muted">Queue is empty. Add a track to vote it up!</p>
        ) : (
          queue.map((item) => {
            const voted = item.voter_ids.includes(currentUserId);
            return (
              <div key={item.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                <div className="truncate">
                  <div className="truncate" style={{ fontWeight: 600 }}>{item.tracks?.title ?? item.track_id}</div>
                  <div className="muted truncate">{item.tracks?.artist_name ?? "Track"}</div>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                  <button
                    type="button"
                    className={voted ? "btn-primary" : "btn-secondary"}
                    style={{ padding: "4px 10px", fontSize: "0.8rem" }}
                    onClick={() => onToggleVote(item.id)}
                  >
                    <ThumbsUp size={13} style={{ marginRight: 4 }} /> {item.vote_count}
                  </button>
                  {canRemove && (
                    <button type="button" className="btn-icon" aria-label="Remove item" onClick={() => onRemoveItem(item.id)}>
                      <Trash2 size={14} />
                    </button>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>
    </section>
  );
}

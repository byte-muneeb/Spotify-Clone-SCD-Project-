import { Search } from "lucide-react";
import { useState } from "react";
import { lazyCacheTrack, searchCatalog } from "../services/discoveryApi";
import { addTrackToPlaylist } from "../services/playlistApi";
import type { Track } from "../types/track";

interface PlaylistAddSectionProps {
  playlistId: string;
  onAdded: () => void;
}

export function PlaylistAddSection({ playlistId, onAdded }: PlaylistAddSectionProps) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Track[]>([]);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [searching, setSearching] = useState(false);

  const runSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    setSearching(true);
    try {
      const res = await searchCatalog({ q: trimmed }, 6);
      setResults(res.tracks);
    } finally {
      setSearching(false);
    }
  };

  const handleAdd = async (track: Track) => {
    const key = `${track.provider}:${track.provider_track_id}`;
    setBusyId(key);
    try {
      const trackId = track.id ?? (await lazyCacheTrack(track)).id;
      if (trackId) {
        await addTrackToPlaylist(playlistId, trackId);
        onAdded();
      }
    } finally {
      setBusyId(null);
    }
  };

  return (
    <section className="playlist-finder">
      <h2 style={{ fontSize: "1.25rem", fontWeight: 800, marginBottom: 12 }}>
        Let&apos;s find something for your playlist
      </h2>
      <form onSubmit={(e) => void runSearch(e)} className="topbar-search" style={{ maxWidth: 420, marginBottom: 16 }}>
        <Search size={16} color="#b3b3b3" />
        <input
          placeholder="Search for songs or artists"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button type="submit" className="btn-secondary" style={{ padding: "4px 12px", fontSize: "0.8rem" }} disabled={searching}>
          {searching ? "..." : "Find"}
        </button>
      </form>
      {results.map((t) => {
        const key = `${t.provider}:${t.provider_track_id}`;
        return (
          <div key={key} className="playlist-finder-row">
            <div style={{ minWidth: 0 }}>
              <div className="truncate" style={{ fontWeight: 600, fontSize: "0.9rem" }}>{t.title}</div>
              <div className="muted truncate">{t.artist_name}</div>
            </div>
            <button type="button" className="btn-secondary" disabled={busyId === key} onClick={() => void handleAdd(t)}>
              {busyId === key ? "Adding..." : "Add"}
            </button>
          </div>
        );
      })}
    </section>
  );
}

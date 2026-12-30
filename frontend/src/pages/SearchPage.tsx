import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { SearchFilters } from "../components/SearchFilters";
import { SearchHistoryList } from "../components/SearchHistoryList";
import { SearchTopResultCard } from "../components/SearchTopResultCard";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StateViews";
import { TrackQuickActions } from "../components/TrackQuickActions";
import { TrackRow } from "../components/TrackRow";
import { useDebouncedValue } from "../hooks/useDebouncedValue";
import { useQuickLibraryState } from "../hooks/useQuickLibraryState";
import {
  clearSearchHistory, deleteSearchHistoryItem, fetchSearchHistory, lazyCacheTrack, searchCatalog,
} from "../services/discoveryApi";
import { usePlayerStore } from "../stores/playerStore";
import { useQueueStore } from "../stores/queueStore";
import type { SearchHistoryItem } from "../types/playlist";
import type { SearchResultPayload, Track, TrackFilterSpec } from "../types/track";

export function SearchPage() {
  const [params] = useSearchParams();
  const urlQ = params.get("q") ?? "";
  const [filters, setFilters] = useState<TrackFilterSpec>({ q: urlQ });
  const debouncedQ = useDebouncedValue(filters.q.trim(), 300);
  const [result, setResult] = useState<SearchResultPayload | null>(null);
  const [history, setHistory] = useState<SearchHistoryItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const playTrack = usePlayerStore((s) => s.playTrack);
  const enqueue = useQueueStore((s) => s.enqueue);
  const { playlists, likedIds, setTrackLiked } = useQuickLibraryState();
  const { genre, mood, provider, max_duration_ms } = filters;

  const loadHistory = () => void fetchSearchHistory().then(setHistory).catch(() => {});
  useEffect(() => { loadHistory(); }, []);
  useEffect(() => { if (urlQ) setFilters((f) => ({ ...f, q: urlQ })); }, [urlQ]);

  useEffect(() => {
    if (!debouncedQ) { setResult(null); return; }
    let active = true;
    setLoading(true); setError(null);
    searchCatalog({ q: debouncedQ, genre, mood, provider, max_duration_ms })
      .then((res) => { if (!active) return; setResult(res); loadHistory(); })
      .catch((ex: unknown) => { if (active) setError(ex instanceof Error ? ex.message : "Search failed."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [debouncedQ, genre, mood, provider, max_duration_ms]);

  const handlePlay = (track: Track) => {
    playTrack(track);
    if (!track.id) void lazyCacheTrack(track).catch(() => {});
  };
  const topHit = result?.tracks[0] ?? null;

  return (
    <div>
      <h1 style={{ fontSize: "1.85rem", fontWeight: 800, marginBottom: 14 }}>Search</h1>
      <input type="search" aria-label="Search tracks and artists" placeholder="What do you want to play?" value={filters.q} onChange={(e) => setFilters({ ...filters, q: e.target.value })} style={{ width: "min(520px, 100%)", borderRadius: 999 }} />
      <SearchFilters filters={filters} onChange={setFilters} onReset={() => setFilters({ q: filters.q })} />
      <SearchHistoryList items={history} onSelectQuery={(q) => setFilters((f) => ({ ...f, q }))} onDeleteItem={(id) => void deleteSearchHistoryItem(id).then(loadHistory)} onClearAll={() => void clearSearchHistory().then(loadHistory)} />
      <div style={{ marginTop: 22 }}>
        {loading && <LoadingSkeleton count={4} />}
        {error && <ErrorBanner message={error} />}
        {!loading && result && result.tracks.length === 0 && <EmptyState title="No matches" subtitle="Adjust filters or try another query." />}
        {!loading && result && topHit && (
          <>
            <div className="search-top-grid">
              <SearchTopResultCard track={topHit} onPlay={handlePlay} />
              <div>
                <h2 style={{ fontSize: "1.3rem", fontWeight: 800, marginBottom: 12 }}>Songs</h2>
                {result.tracks.slice(0, 4).map((track, idx) => (
                  <TrackRow key={`${track.provider}:${track.provider_track_id}`} track={track} index={idx} onPlay={handlePlay} onEnqueue={enqueue} extraActions={<TrackQuickActions track={track} playlists={playlists} likedIds={likedIds} onLikedChange={setTrackLiked} />} />
                ))}
              </div>
            </div>
            {result.tracks.length > 4 && (
              <div style={{ marginTop: 22 }}>
                <p className="muted" style={{ marginBottom: 8 }}>More results · Source: {result.provider_used}{result.degraded ? " (cache fallback)" : ""}</p>
                {result.tracks.slice(4).map((track, idx) => (
                  <TrackRow key={`${track.provider}:${track.provider_track_id}`} track={track} index={idx + 4} onPlay={handlePlay} onEnqueue={enqueue} extraActions={<TrackQuickActions track={track} playlists={playlists} likedIds={likedIds} onLikedChange={setTrackLiked} />} />
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
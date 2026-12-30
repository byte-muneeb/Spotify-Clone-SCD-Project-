import type { MusicProviderName, TrackFilterSpec } from "../types/track";

interface SearchFiltersProps {
  filters: TrackFilterSpec;
  onChange: (next: TrackFilterSpec) => void;
  onReset: () => void;
}

const GENRES = ["", "Electronic", "Hip-Hop/Rap", "Jazz", "Lo-Fi", "Pop", "Rock"];
const MOODS = ["", "Chill", "Energetic", "Peaceful", "Upbeat", "Melancholy"];

export function SearchFilters({
  filters,
  onChange,
  onReset,
}: SearchFiltersProps) {
  return (
    <div style={{ display: "flex", flexWrap: "wrap", gap: 10, marginTop: 12 }}>
      <select
        aria-label="Filter by genre"
        value={filters.genre ?? ""}
        onChange={(e) => onChange({ ...filters, genre: e.target.value || undefined })}
      >
        {GENRES.map((g) => (
          <option key={g || "all"} value={g}>
            {g || "All Genres"}
          </option>
        ))}
      </select>
      <select
        aria-label="Filter by mood"
        value={filters.mood ?? ""}
        onChange={(e) => onChange({ ...filters, mood: e.target.value || undefined })}
      >
        {MOODS.map((m) => (
          <option key={m || "all"} value={m}>
            {m || "All Moods"}
          </option>
        ))}
      </select>
      <select
        aria-label="Filter by provider"
        value={filters.provider ?? ""}
        onChange={(e) =>
          onChange({
            ...filters,
            provider: (e.target.value as MusicProviderName | "") || undefined,
          })
        }
      >
        <option value="">All Providers</option>
        <option value="audius">Audius</option>
        <option value="jamendo">Jamendo</option>
      </select>
      <select
        aria-label="Filter by max duration"
        value={filters.max_duration_ms ? String(filters.max_duration_ms) : ""}
        onChange={(e) =>
          onChange({
            ...filters,
            max_duration_ms: e.target.value ? Number(e.target.value) : undefined,
          })
        }
      >
        <option value="">Any Length</option>
        <option value="180000">Under 3 min</option>
        <option value="300000">Under 5 min</option>
        <option value="600000">Under 10 min</option>
      </select>
      <button type="button" className="btn-secondary" onClick={onReset}>
        Reset
      </button>
    </div>
  );
}

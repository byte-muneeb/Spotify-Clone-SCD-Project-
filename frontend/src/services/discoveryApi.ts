import type { SearchHistoryItem } from "../types/playlist";
import type {
  AlbumPagePayload,
  ArtistPagePayload,
  HomeShelves,
  SearchResultPayload,
  Track,
  TrackFilterSpec,
} from "../types/track";
import { apiRequest } from "./apiClient";

export function fetchHomeShelves(): Promise<HomeShelves> {
  return apiRequest<HomeShelves>("/discovery/home");
}

export function browseTracks(
  genre: string,
  mood?: string,
  limit = 20,
  offset = 0,
): Promise<SearchResultPayload> {
  const qs = new URLSearchParams({
    genre,
    limit: String(limit),
    offset: String(offset),
  });
  if (mood) qs.set("mood", mood);
  return apiRequest<SearchResultPayload>(`/discovery/browse?${qs.toString()}`);
}

export function fetchArtistPage(artistName: string): Promise<ArtistPagePayload> {
  return apiRequest<ArtistPagePayload>(
    `/discovery/artists/${encodeURIComponent(artistName)}`,
  );
}

export function fetchAlbumPage(albumId: string): Promise<AlbumPagePayload> {
  return apiRequest<AlbumPagePayload>(
    `/discovery/albums/${encodeURIComponent(albumId)}`,
  );
}

export function searchCatalog(
  spec: TrackFilterSpec,
  limit = 20,
): Promise<SearchResultPayload> {
  const qs = new URLSearchParams({ q: spec.q.trim(), limit: String(limit) });
  if (spec.genre) qs.set("genre", spec.genre);
  if (spec.mood) qs.set("mood", spec.mood);
  if (spec.provider) qs.set("provider", spec.provider);
  if (spec.max_duration_ms) {
    qs.set("max_duration_ms", String(spec.max_duration_ms));
  }
  return apiRequest<SearchResultPayload>(`/search?${qs.toString()}`);
}

export function lazyCacheTrack(track: Track): Promise<Track> {
  const { id: _unused, ...payload } = track;
  void _unused;
  return apiRequest<Track>("/tracks/lazy-cache", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchSearchHistory(limit = 15): Promise<SearchHistoryItem[]> {
  return apiRequest<SearchHistoryItem[]>(`/search/history?limit=${limit}`);
}

export function deleteSearchHistoryItem(entryId: string): Promise<void> {
  return apiRequest<void>(`/search/history/${entryId}`, { method: "DELETE" });
}

export function clearSearchHistory(): Promise<void> {
  return apiRequest<void>("/search/history", { method: "DELETE" });
}

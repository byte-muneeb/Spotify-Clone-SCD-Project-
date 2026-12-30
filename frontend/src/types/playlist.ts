import type { MusicProviderName, Track, TrackMetrics } from "./track";

export interface PlaylistTrackRow {
  track_id: string;
  position: number;
  tracks?: Track;
}

export interface Playlist {
  id: string;
  owner_id: string;
  name: string;
  description: string;
  is_public: boolean;
  cover_url: string | null;
  tracks: PlaylistTrackRow[];
}

export interface PlaylistCreateInput {
  name: string;
  description?: string;
  is_public?: boolean;
}

export interface LikedTrackRow {
  track_id: string;
  created_at: string;
  tracks?: Track;
}

export interface FollowedArtistRow {
  artist_name: string;
  artist_id: string;
  provider: MusicProviderName;
  created_at: string;
}

export interface PlayHistoryRow {
  id: string;
  track_id: string;
  duration_played_ms: number;
  played_at: string;
  tracks?: Track;
}

export interface SearchHistoryItem {
  id: string;
  query: string;
  created_at: string;
}

export type ListeningStats = TrackMetrics;

export type MusicProviderName = "audius" | "jamendo";

export interface Track {
  id?: string;
  provider: MusicProviderName;
  provider_track_id: string;
  title: string;
  artist_name: string;
  artist_id: string;
  album_title: string;
  album_id: string;
  genre: string;
  mood: string;
  duration_ms: number;
  stream_url: string;
  artwork_url: string | null;
  play_count: number;
}

export interface TrackFilterSpec {
  q: string;
  genre?: string;
  mood?: string;
  provider?: MusicProviderName | "";
  max_duration_ms?: number;
}

export interface TrackMetrics {
  total_plays: number;
  total_minutes: number;
  top_genres: [string, number][];
  top_artists: [string, number][];
}

export interface HomeShelves {
  trending: Track[];
  genres: string[];
  recently_played: Track[];
  recommended: Track[];
}

export interface SearchResultPayload {
  tracks: Track[];
  provider_used: string;
  degraded: boolean;
}

export interface ArtistPagePayload {
  artist_name: string;
  tracks: Track[];
  metrics: TrackMetrics;
}

export interface AlbumPagePayload {
  album_id: string;
  tracks: Track[];
  metrics: TrackMetrics;
}

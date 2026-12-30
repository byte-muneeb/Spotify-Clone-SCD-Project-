import type { ProfileUpdateInput, UserProfile } from "../types/auth";
import type {
  FollowedArtistRow,
  LikedTrackRow,
  ListeningStats,
  PlayHistoryRow,
} from "../types/playlist";
import type { MusicProviderName } from "../types/track";
import { apiRequest } from "./apiClient";

export function precheckLogin(email: string): Promise<{ allowed: boolean }> {
  return apiRequest<{ allowed: boolean }>(
    "/auth/precheck",
    { method: "POST", body: JSON.stringify({ email }) },
    false,
  );
}

export function recordLoginFailure(
  email: string,
): Promise<{ recorded: boolean }> {
  return apiRequest<{ recorded: boolean }>(
    "/auth/login-failure",
    { method: "POST", body: JSON.stringify({ email }) },
    false,
  );
}

export function fetchProfile(): Promise<UserProfile> {
  return apiRequest<UserProfile>("/profile");
}

export function updateProfile(data: ProfileUpdateInput): Promise<UserProfile> {
  return apiRequest<UserProfile>("/profile", {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export function fetchLikedTracks(): Promise<LikedTrackRow[]> {
  return apiRequest<LikedTrackRow[]>("/library/likes");
}

export function toggleLikeTrack(trackId: string): Promise<{ liked: boolean }> {
  return apiRequest<{ liked: boolean }>("/library/likes", {
    method: "POST",
    body: JSON.stringify({ track_id: trackId }),
  });
}

export function fetchFollowedArtists(): Promise<FollowedArtistRow[]> {
  return apiRequest<FollowedArtistRow[]>("/library/follows");
}

export function toggleFollowArtist(
  artistName: string,
  provider: MusicProviderName = "audius",
  artistId = "",
): Promise<{ following: boolean }> {
  return apiRequest<{ following: boolean }>("/library/follows", {
    method: "POST",
    body: JSON.stringify({
      artist_name: artistName,
      provider,
      artist_id: artistId,
    }),
  });
}

export function postPlayEvent(
  trackId: string,
  durationPlayedMs: number,
): Promise<{ queued: boolean }> {
  return apiRequest<{ queued: boolean }>("/history/play", {
    method: "POST",
    body: JSON.stringify({
      track_id: trackId,
      duration_played_ms: Math.max(0, Math.round(durationPlayedMs)),
    }),
  });
}

export function fetchRecentPlays(limit = 20): Promise<PlayHistoryRow[]> {
  return apiRequest<PlayHistoryRow[]>(`/history/recent?limit=${limit}`);
}

export function fetchStats(): Promise<ListeningStats> {
  return apiRequest<ListeningStats>("/stats");
}

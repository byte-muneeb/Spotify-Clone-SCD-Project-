import type { Playlist, PlaylistCreateInput } from "../types/playlist";
import { apiRequest } from "./apiClient";

export function fetchPlaylists(): Promise<Playlist[]> {
  return apiRequest<Playlist[]>("/playlists");
}

export function fetchPlaylist(playlistId: string): Promise<Playlist> {
  return apiRequest<Playlist>(`/playlists/${playlistId}`);
}

export function createPlaylist(input: PlaylistCreateInput): Promise<Playlist> {
  return apiRequest<Playlist>("/playlists", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function updatePlaylist(
  playlistId: string,
  updates: Partial<PlaylistCreateInput>,
): Promise<Playlist> {
  return apiRequest<Playlist>(`/playlists/${playlistId}`, {
    method: "PATCH",
    body: JSON.stringify(updates),
  });
}

export function deletePlaylist(playlistId: string): Promise<void> {
  return apiRequest<void>(`/playlists/${playlistId}`, { method: "DELETE" });
}

export function addTrackToPlaylist(
  playlistId: string,
  trackId: string,
): Promise<Playlist> {
  return apiRequest<Playlist>(`/playlists/${playlistId}/tracks`, {
    method: "POST",
    body: JSON.stringify({ track_id: trackId }),
  });
}

export function removeTrackFromPlaylist(
  playlistId: string,
  trackId: string,
): Promise<Playlist> {
  return apiRequest<Playlist>(`/playlists/${playlistId}/tracks/${trackId}`, {
    method: "DELETE",
  });
}

export function reorderPlaylist(
  playlistId: string,
  fromIndex: number,
  toIndex: number,
): Promise<Playlist> {
  return apiRequest<Playlist>(`/playlists/${playlistId}/reorder`, {
    method: "PUT",
    body: JSON.stringify({ from_index: fromIndex, to_index: toIndex }),
  });
}

export function undoPlaylist(playlistId: string): Promise<Playlist> {
  return apiRequest<Playlist>(`/playlists/${playlistId}/undo`, {
    method: "POST",
  });
}

export function redoPlaylist(playlistId: string): Promise<Playlist> {
  return apiRequest<Playlist>(`/playlists/${playlistId}/redo`, {
    method: "POST",
  });
}

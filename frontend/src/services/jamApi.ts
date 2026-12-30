import type { JamEmoji, JamQueueItem, JamSyncSnapshot } from "../types/jam";
import { apiRequest } from "./apiClient";

export function createJamRoom(name: string, allowGuestQueue: boolean): Promise<JamSyncSnapshot> {
  return apiRequest<JamSyncSnapshot>("/jam/rooms", {
    method: "POST",
    body: JSON.stringify({ name, allow_guest_queue: allowGuestQueue }),
  });
}

export function joinJamRoom(code: string): Promise<JamSyncSnapshot> {
  return apiRequest<JamSyncSnapshot>(`/jam/rooms/${encodeURIComponent(code)}/join`, {
    method: "POST",
  });
}

export function fetchJamSnapshot(code: string): Promise<JamSyncSnapshot> {
  return apiRequest<JamSyncSnapshot>(`/jam/rooms/${encodeURIComponent(code)}`);
}

export function sendJamPlayback(
  code: string,
  payload: { current_track_id?: string | null; is_playing: boolean; position_sec: number },
): Promise<JamSyncSnapshot> {
  return apiRequest<JamSyncSnapshot>(`/jam/rooms/${encodeURIComponent(code)}/playback`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateJamRole(code: string, targetId: string, role: "co_host" | "listener"): Promise<void> {
  return apiRequest<void>(`/jam/rooms/${encodeURIComponent(code)}/roles/${encodeURIComponent(targetId)}`, {
    method: "PATCH",
    body: JSON.stringify({ role }),
  });
}

export function kickJamMember(code: string, targetId: string): Promise<void> {
  return apiRequest<void>(`/jam/rooms/${encodeURIComponent(code)}/participants/${encodeURIComponent(targetId)}`, {
    method: "DELETE",
  });
}

export function leaveJamRoom(code: string): Promise<JamSyncSnapshot> {
  return apiRequest<JamSyncSnapshot>(`/jam/rooms/${encodeURIComponent(code)}/leave`, {
    method: "POST",
  });
}

export function fetchJamQueue(code: string): Promise<JamQueueItem[]> {
  return apiRequest<JamQueueItem[]>(`/jam/rooms/${encodeURIComponent(code)}/queue`);
}

export function addJamQueueTrack(code: string, trackId: string): Promise<JamQueueItem> {
  return apiRequest<JamQueueItem>(`/jam/rooms/${encodeURIComponent(code)}/queue`, {
    method: "POST",
    body: JSON.stringify({ track_id: trackId }),
  });
}

export function voteJamTrack(code: string, itemId: string): Promise<JamQueueItem> {
  return apiRequest<JamQueueItem>(
    `/jam/rooms/${encodeURIComponent(code)}/queue/${encodeURIComponent(itemId)}/vote`,
    { method: "POST" },
  );
}

export function removeJamQueueItem(code: string, itemId: string): Promise<void> {
  return apiRequest<void>(
    `/jam/rooms/${encodeURIComponent(code)}/queue/${encodeURIComponent(itemId)}`,
    { method: "DELETE" },
  );
}

export function sendJamReaction(code: string, emoji: JamEmoji): Promise<void> {
  return apiRequest<void>(`/jam/rooms/${encodeURIComponent(code)}/reactions`, {
    method: "POST",
    body: JSON.stringify({ emoji }),
  });
}

export function setJamGuestQueue(code: string, allowGuestQueue: boolean): Promise<JamSyncSnapshot> {
  return apiRequest<JamSyncSnapshot>(`/jam/rooms/${encodeURIComponent(code)}/guest-queue`, {
    method: "PATCH",
    body: JSON.stringify({ allow_guest_queue: allowGuestQueue }),
  });
}

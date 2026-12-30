import type { Track } from "./track";

export type JamRole = "host" | "co_host" | "listener";
export type JamEmoji = "🔥" | "❤️" | "🎧" | "🙌" | "✨" | "🎵";

export const JAM_EMOJIS: readonly JamEmoji[] = ["🔥", "❤️", "🎧", "🙌", "✨", "🎵"];

export interface JamParticipant {
  room_id: string;
  user_id: string;
  role: JamRole;
  joined_at: string;
  last_seen_at?: string;
  display_name?: string | null;
  avatar_url?: string | null;
}

export interface JamSyncSnapshot {
  id: string;
  room_code: string;
  name: string;
  host_id: string;
  current_track_id: string | null;
  is_playing: boolean;
  position_sec: number;
  playback_updated_at?: string;
  allow_guest_queue: boolean;
  is_active: boolean;
  participants: JamParticipant[];
  server_timestamp: number;
}

export interface JamQueueItem {
  id: string;
  room_id: string;
  track_id: string;
  added_by: string;
  vote_count: number;
  voter_ids: string[];
  position: number;
  tracks?: Track | null;
}

export interface JamReaction {
  id: string;
  user_id: string;
  emoji: JamEmoji;
  created_at: number;
}

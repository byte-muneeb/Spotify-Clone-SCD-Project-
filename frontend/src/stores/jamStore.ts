import { create } from "zustand";
import type { JamEmoji, JamQueueItem, JamReaction, JamSyncSnapshot } from "../types/jam";

interface JamState {
  room: JamSyncSnapshot | null;
  queue: JamQueueItem[];
  onlineUserIds: string[];
  reactions: JamReaction[];
  syncStatus: "synced" | "resyncing";
  setRoom: (room: JamSyncSnapshot | null) => void;
  patchPlayback: (isPlaying: boolean, positionSec: number, serverTs: number, trackId?: string | null) => void;
  setQueue: (queue: JamQueueItem[]) => void;
  setOnlineUserIds: (ids: string[]) => void;
  pushReaction: (userId: string, emoji: JamEmoji) => void;
  setSyncStatus: (status: "synced" | "resyncing") => void;
  reset: () => void;
}

export const useJamStore = create<JamState>((set) => ({
  room: null,
  queue: [],
  onlineUserIds: [],
  reactions: [],
  syncStatus: "synced",
  setRoom: (room) => set({ room }),
  patchPlayback: (isPlaying, positionSec, serverTs, trackId) =>
    set((s) =>
      s.room
        ? {
            room: {
              ...s.room,
              is_playing: isPlaying,
              position_sec: positionSec,
              server_timestamp: serverTs,
              current_track_id: trackId !== undefined ? trackId : s.room.current_track_id,
            },
          }
        : s,
    ),
  setQueue: (queue) => set({ queue }),
  setOnlineUserIds: (onlineUserIds) => set({ onlineUserIds }),
  pushReaction: (userId, emoji) => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
    set((s) => ({
      reactions: [...s.reactions.slice(-11), { id, user_id: userId, emoji, created_at: Date.now() }],
    }));
    window.setTimeout(() => {
      set((s) => ({ reactions: s.reactions.filter((r) => r.id !== id) }));
    }, 2800);
  },
  setSyncStatus: (syncStatus) => set({ syncStatus }),
  reset: () => set({ room: null, queue: [], onlineUserIds: [], reactions: [], syncStatus: "synced" }),
}));

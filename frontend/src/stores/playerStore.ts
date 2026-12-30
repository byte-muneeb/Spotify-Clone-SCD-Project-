import { create } from "zustand";
import { lazyCacheTrack } from "../services/discoveryApi";
import { postPlayEvent } from "../services/libraryApi";
import type { PlayerState } from "../types/player";
import type { Track } from "../types/track";

interface PlayerActions {
  playTrack: (track: Track) => void;
  togglePlay: () => void;
  setPlaying: (playing: boolean) => void;
  setPosition: (sec: number) => void;
  setDuration: (sec: number) => void;
  setVolume: (vol: number) => void;
  toggleMute: () => void;
  toggleQueueDrawer: () => void;
  toggleNowPlaying: () => void;
}

export const usePlayerStore = create<PlayerState & PlayerActions>((set) => ({
  currentTrack: null,
  isPlaying: false,
  positionSec: 0,
  durationSec: 0,
  volume: 0.85,
  muted: false,
  queueDrawerOpen: false,
  nowPlayingOpen: true,

  playTrack: (track) => {
    set({
      currentTrack: track,
      isPlaying: true,
      positionSec: 0,
      durationSec: Math.round(track.duration_ms / 1000),
    });
    void (async () => {
      try {
        const ready = track.id ? track : await lazyCacheTrack(track);
        if (ready.id && !track.id) set({ currentTrack: ready });
        if (ready.id) await postPlayEvent(ready.id, Math.min(track.duration_ms, 60000));
      } catch {
        /* non-blocking telemetry */
      }
    })();
  },

  togglePlay: () => set((s) => (s.currentTrack ? { isPlaying: !s.isPlaying } : s)),
  setPlaying: (isPlaying) => set({ isPlaying }),
  setPosition: (positionSec) => set({ positionSec }),
  setDuration: (durationSec) => set({ durationSec }),
  setVolume: (vol) => set({ volume: Math.max(0, Math.min(1, vol)), muted: vol === 0 }),
  toggleMute: () => set((s) => ({ muted: !s.muted })),
  toggleQueueDrawer: () => set((s) => ({ queueDrawerOpen: !s.queueDrawerOpen })),
  toggleNowPlaying: () => set((s) => ({ nowPlayingOpen: !s.nowPlayingOpen })),
}));

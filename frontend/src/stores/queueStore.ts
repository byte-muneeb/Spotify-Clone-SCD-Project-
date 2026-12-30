import { create } from "zustand";
import type { QueueItem, RepeatMode } from "../types/player";
import type { Track } from "../types/track";

interface QueueState {
  queue: QueueItem[];
  history: Track[];
  shuffle: boolean;
  repeat: RepeatMode;
  enqueue: (track: Track) => void;
  enqueueMany: (tracks: Track[]) => void;
  playNext: (track: Track) => void;
  dequeueNext: (current: Track | null) => Track | null;
  popPrevious: () => Track | null;
  removeAt: (index: number) => void;
  clearQueue: () => void;
  toggleShuffle: () => void;
  cycleRepeat: () => void;
}

const trackKey = (t: Track): string => `${t.provider}:${t.provider_track_id}`;

const makeItem = (track: Track): QueueItem => ({
  key: `${trackKey(track)}:${Date.now()}-${Math.random()}`,
  track,
});

export const useQueueStore = create<QueueState>((set, get) => ({
  queue: [],
  history: [],
  shuffle: false,
  repeat: "off",

  enqueue: (track) =>
    set((s) => {
      const k = trackKey(track);
      if (s.queue.some((i) => trackKey(i.track) === k)) return s;
      return { queue: [...s.queue, makeItem(track)] };
    }),

  enqueueMany: (tracks) =>
    set((s) => {
      const seen = new Set(s.queue.map((i) => trackKey(i.track)));
      const fresh: QueueItem[] = [];
      for (const t of tracks) {
        const k = trackKey(t);
        if (!seen.has(k)) {
          seen.add(k);
          fresh.push(makeItem(t));
        }
      }
      return fresh.length > 0 ? { queue: [...s.queue, ...fresh] } : s;
    }),

  playNext: (track) =>
    set((s) => {
      const k = trackKey(track);
      const filtered = s.queue.filter((i) => trackKey(i.track) !== k);
      return { queue: [makeItem(track), ...filtered] };
    }),

  dequeueNext: (current) => {
    const { queue, shuffle, repeat, history } = get();
    if (repeat === "one" && current) return current;
    if (queue.length === 0) return null;
    const idx = shuffle ? Math.floor(Math.random() * queue.length) : 0;
    const picked = queue[idx].track;
    const rest = queue.filter((_, i) => i !== idx);
    const curKey = current ? trackKey(current) : "";
    const shouldRequeue =
      repeat === "all" && current && !rest.some((i) => trackKey(i.track) === curKey);
    const nextQueue = shouldRequeue ? [...rest, makeItem(current)] : rest;
    const nextHistory = current ? [current, ...history.slice(0, 29)] : history;
    set({ queue: nextQueue, history: nextHistory });
    return picked;
  },

  popPrevious: () => {
    const { history } = get();
    if (history.length === 0) return null;
    const [prev, ...rest] = history;
    set({ history: rest });
    return prev;
  },

  removeAt: (index) =>
    set((s) => ({ queue: s.queue.filter((_, i) => i !== index) })),

  clearQueue: () => set({ queue: [] }),

  toggleShuffle: () => set((s) => ({ shuffle: !s.shuffle })),

  cycleRepeat: () =>
    set((s) => ({
      repeat: s.repeat === "off" ? "all" : s.repeat === "all" ? "one" : "off",
    })),
}));

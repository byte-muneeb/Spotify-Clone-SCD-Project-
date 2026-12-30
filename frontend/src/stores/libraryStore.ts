import { create } from "zustand";
import { fetchLikedTracks } from "../services/libraryApi";
import { fetchPlaylists } from "../services/playlistApi";
import type { Playlist } from "../types/playlist";

interface QuickLibraryStore {
  playlists: Playlist[];
  likedIds: Set<string>;
  loadedAt: number;
  loading: boolean;
  ensureLoaded: (force?: boolean) => Promise<void>;
  setTrackLiked: (trackId: string, liked: boolean) => void;
}

export const useQuickLibraryStore = create<QuickLibraryStore>((set, get) => ({
  playlists: [],
  likedIds: new Set<string>(),
  loadedAt: 0,
  loading: false,

  ensureLoaded: async (force = false) => {
    const { loadedAt, loading } = get();
    if (loading) return;
    if (!force && loadedAt > 0 && Date.now() - loadedAt < 25_000) return;
    set({ loading: true });
    try {
      const [playlists, likes] = await Promise.all([fetchPlaylists(), fetchLikedTracks()]);
      set({
        playlists,
        likedIds: new Set(likes.map((r) => r.track_id)),
        loadedAt: Date.now(),
      });
    } catch {
      // Keep prior cached state on transient failure.
    } finally {
      set({ loading: false });
    }
  },

  setTrackLiked: (trackId, liked) =>
    set((s) => {
      const next = new Set(s.likedIds);
      if (liked) next.add(trackId);
      else next.delete(trackId);
      return { likedIds: next };
    }),
}));

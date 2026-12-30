import { useEffect } from "react";
import { useQuickLibraryStore } from "../stores/libraryStore";

export function useQuickLibraryState() {
  const playlists = useQuickLibraryStore((s) => s.playlists);
  const likedIds = useQuickLibraryStore((s) => s.likedIds);
  const setTrackLiked = useQuickLibraryStore((s) => s.setTrackLiked);
  const ensureLoaded = useQuickLibraryStore((s) => s.ensureLoaded);

  useEffect(() => {
    void ensureLoaded();
  }, [ensureLoaded]);

  return { playlists, likedIds, setTrackLiked };
}

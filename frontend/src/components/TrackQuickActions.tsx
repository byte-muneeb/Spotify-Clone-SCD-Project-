import { Heart, ListPlus, MoreHorizontal, Plus, User } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { lazyCacheTrack } from "../services/discoveryApi";
import { toggleLikeTrack } from "../services/libraryApi";
import { addTrackToPlaylist } from "../services/playlistApi";
import { useQueueStore } from "../stores/queueStore";
import type { Playlist } from "../types/playlist";
import type { Track } from "../types/track";

interface TrackQuickActionsProps {
  track: Track;
  playlists: Playlist[];
  likedIds: Set<string>;
  onLikedChange: (trackId: string, liked: boolean) => void;
}

async function resolveTrackId(track: Track): Promise<string | undefined> {
  if (track.id) return track.id;
  return (await lazyCacheTrack(track)).id;
}

export function TrackQuickActions({
  track, playlists, likedIds, onLikedChange,
}: TrackQuickActionsProps) {
  const navigate = useNavigate();
  const enqueue = useQueueStore((s) => s.enqueue);
  const [resolvedId, setResolvedId] = useState<string | undefined>(track.id);
  const [open, setOpen] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const wrapRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const onDoc = (e: MouseEvent) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("mousedown", onDoc); document.removeEventListener("keydown", onKey); };
  }, [open]);

  const effectiveId = track.id ?? resolvedId;
  const isLiked = Boolean(effectiveId && likedIds.has(effectiveId));

  const handleLike = async () => {
    const id = await resolveTrackId(track);
    if (!id) return;
    setResolvedId(id);
    const res = await toggleLikeTrack(id);
    onLikedChange(id, res.liked);
    setOpen(false);
  };

  const handleAdd = async (playlistId: string) => {
    const id = await resolveTrackId(track);
    if (!id) return;
    setResolvedId(id);
    await addTrackToPlaylist(playlistId, id);
    setNotice("Added");
    setOpen(false);
    window.setTimeout(() => setNotice(null), 1500);
  };

  return (
    <div ref={wrapRef} style={{ position: "relative", display: "inline-flex", alignItems: "center" }}>
      <button type="button" className="btn-icon" aria-label={isLiked ? "Unlike track" : "Like track"} onClick={() => void handleLike()}>
        <Heart size={16} color={isLiked ? "#1db954" : "#b3b3b3"} fill={isLiked ? "#1db954" : "none"} />
      </button>
      <button type="button" className="btn-icon" aria-label={`More options for ${track.title}`} onClick={() => setOpen((o) => !o)}>
        <MoreHorizontal size={17} />
      </button>
      {notice && <span className="muted" style={{ fontSize: "0.72rem", marginLeft: 4 }}>{notice}</span>}
      {open && (
        <div className="context-menu" role="menu">
          <button type="button" className="context-menu-item" role="menuitem" onClick={() => { enqueue(track); setOpen(false); }}>
            <ListPlus size={15} /> Add to queue
          </button>
          <button type="button" className="context-menu-item" role="menuitem" onClick={() => void handleLike()}>
            <Heart size={15} /> {isLiked ? "Remove from Liked Songs" : "Save to Liked Songs"}
          </button>
          <button type="button" className="context-menu-item" role="menuitem" onClick={() => { setOpen(false); navigate(`/artist/${encodeURIComponent(track.artist_name)}`); }}>
            <User size={15} /> Go to artist
          </button>
          {playlists.length > 0 && <div className="context-menu-sep" />}
          {playlists.map((pl) => (
            <button key={pl.id} type="button" className="context-menu-item" role="menuitem" onClick={() => void handleAdd(pl.id)}>
              <Plus size={14} /> <span className="truncate">{pl.name}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

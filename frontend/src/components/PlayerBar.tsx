import { CheckCircle2, Music, PlusCircle } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useDualAudioEngine } from "../hooks/useDualAudioEngine";
import { usePlayerShortcuts } from "../hooks/usePlayerShortcuts";
import { useQuickLibraryState } from "../hooks/useQuickLibraryState";
import { fetchAutoqueueTrack } from "../services/autoqueue";
import { toggleLikeTrack } from "../services/libraryApi";
import { usePlayerStore } from "../stores/playerStore";
import { useQueueStore } from "../stores/queueStore";
import { PlaybackControls } from "./PlaybackControls";
import { VolumeBar } from "./VolumeBar";

export function PlayerBar() {
  const { seekTo, audioError } = useDualAudioEngine();
  const currentTrack = usePlayerStore((s) => s.currentTrack);
  const positionSec = usePlayerStore((s) => s.positionSec);
  const { likedIds, setTrackLiked } = useQuickLibraryState();
  const [imgErr, setImgErr] = useState(false);

  useEffect(() => { setImgErr(false); }, [currentTrack?.artwork_url]);

  const seekBy = useCallback(
    (delta: number) => seekTo(usePlayerStore.getState().positionSec + delta),
    [seekTo],
  );
  usePlayerShortcuts(seekBy);

  const handleNext = () => {
    const next = useQueueStore.getState().dequeueNext(currentTrack);
    if (next) { usePlayerStore.getState().playTrack(next); return; }
    if (!currentTrack) return;
    void fetchAutoqueueTrack(currentTrack).then((autoTrack) => {
      if (autoTrack) usePlayerStore.getState().playTrack(autoTrack);
    });
  };
  const handlePrev = () => {
    if (positionSec > 3) { seekTo(0); return; }
    const prev = useQueueStore.getState().popPrevious();
    if (prev) usePlayerStore.getState().playTrack(prev);
  };
  const handleLike = async () => {
    if (!currentTrack?.id) return;
    const res = await toggleLikeTrack(currentTrack.id);
    setTrackLiked(currentTrack.id, res.liked);
  };
  const isLiked = Boolean(currentTrack?.id && likedIds.has(currentTrack.id));

  return (
    <footer className="player-bar" aria-label="Audio player">
      <div style={{ display: "flex", alignItems: "center", gap: 12, minWidth: 0 }}>
        {currentTrack?.artwork_url && !imgErr ? (
          <img
            src={currentTrack.artwork_url}
            alt={currentTrack.title}
            onError={() => setImgErr(true)}
            style={{ width: 56, height: 56, borderRadius: 4, objectFit: "cover", flexShrink: 0 }}
          />
        ) : (
          <div style={{ width: 56, height: 56, borderRadius: 4, background: "#282828", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
            <Music size={20} color="#b3b3b3" />
          </div>
        )}
        <div style={{ minWidth: 0 }}>
          <div className="truncate" style={{ fontWeight: 600, fontSize: "0.9rem" }}>
            {currentTrack?.title ?? "Nothing playing"}
          </div>
          {currentTrack ? (
            <Link to={`/artist/${encodeURIComponent(currentTrack.artist_name)}`} className="muted truncate" style={{ display: "block", fontSize: "0.78rem" }}>
              {audioError ?? currentTrack.artist_name}
            </Link>
          ) : (
            <div className="muted truncate" style={{ fontSize: "0.78rem" }}>Pick a track to start</div>
          )}
        </div>
        {currentTrack?.id && (
          <button type="button" className="btn-icon" aria-label={isLiked ? "Remove from Liked Songs" : "Save to Liked Songs"} onClick={() => void handleLike()}>
            {isLiked ? <CheckCircle2 size={18} color="#1ed760" /> : <PlusCircle size={18} color="#b3b3b3" />}
          </button>
        )}
      </div>
      <PlaybackControls onSeek={seekTo} onNext={handleNext} onPrev={handlePrev} />
      <VolumeBar />
    </footer>
  );
}

import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ConfirmModal } from "../components/ConfirmModal";
import { EditPlaylistModal } from "../components/EditPlaylistModal";
import { PlaylistAddSection } from "../components/PlaylistAddSection";
import { PlaylistHeader } from "../components/PlaylistHeader";
import { PlaylistTrackActions } from "../components/PlaylistTrackActions";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StateViews";
import { TrackRow } from "../components/TrackRow";
import { useAsyncResource } from "../hooks/useAsyncResource";
import {
  deletePlaylist, fetchPlaylist, redoPlaylist,
  removeTrackFromPlaylist, reorderPlaylist, undoPlaylist, updatePlaylist,
} from "../services/playlistApi";
import { usePlayerStore } from "../stores/playerStore";
import { useQueueStore } from "../stores/queueStore";

export function PlaylistPage() {
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [actionErr, setActionErr] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const playTrack = usePlayerStore((s) => s.playTrack);
  const enqueue = useQueueStore((s) => s.enqueue);
  const enqueueMany = useQueueStore((s) => s.enqueueMany);
  const { data, status, error, reload } = useAsyncResource(() => fetchPlaylist(id), [id]);

  const runAction = async (fn: () => Promise<unknown>) => {
    setBusy(true);
    setActionErr(null);
    try { await fn(); reload(); }
    catch (ex: unknown) { setActionErr(ex instanceof Error ? ex.message : "Playlist update failed."); }
    finally { setBusy(false); }
  };

  if (status === "loading") return <LoadingSkeleton count={4} />;
  if (status === "error" || !data) {
    return <ErrorBanner message={error ?? "Playlist not found."} onRetry={reload} />;
  }

  const tracks = data.tracks.filter((r) => Boolean(r.tracks));
  const playAll = () => {
    const list = tracks.map((r) => r.tracks!).filter(Boolean);
    if (list.length === 0) return;
    playTrack(list[0]);
    if (list.length > 1) enqueueMany(list.slice(1));
  };

  return (
    <div>
      {actionErr && <ErrorBanner message={actionErr} />}
      <PlaylistHeader
        playlist={data} busy={busy} onPlayAll={playAll} onEdit={() => setEditOpen(true)}
        onUndo={() => void runAction(() => undoPlaylist(id))}
        onRedo={() => void runAction(() => redoPlaylist(id))}
        onDelete={() => setConfirmDelete(true)}
      />
      {tracks.length > 0 && (
        <div className="track-table-head">
          <span>#</span><span /><span>Title</span><span>Genre</span><span>Time</span><span />
        </div>
      )}
      {tracks.length === 0 ? (
        <EmptyState title="Empty playlist" subtitle="Search below to add songs right away." />
      ) : (
        tracks.map((row, idx) => (
          <TrackRow
            key={row.track_id} track={row.tracks!} index={idx} onPlay={playTrack} onEnqueue={enqueue}
            extraActions={
              <PlaylistTrackActions
                busy={busy} isFirst={idx === 0} isLast={idx === tracks.length - 1}
                onMoveUp={() => void runAction(() => reorderPlaylist(id, idx, idx - 1))}
                onMoveDown={() => void runAction(() => reorderPlaylist(id, idx, idx + 1))}
                onRemove={() => void runAction(() => removeTrackFromPlaylist(id, row.track_id))}
              />
            }
          />
        ))
      )}
      <PlaylistAddSection playlistId={id} onAdded={reload} />
      <EditPlaylistModal
        isOpen={editOpen} playlist={data} onClose={() => setEditOpen(false)}
        onSave={async (updates) => { await runAction(() => updatePlaylist(id, updates)); }}
      />
      <ConfirmModal
        isOpen={confirmDelete} title="Delete playlist?" confirmLabel="Delete"
        message={`Permanently delete "${data.name}"? This cannot be undone.`}
        onConfirm={() => { setConfirmDelete(false); void deletePlaylist(id).then(() => navigate("/library")); }}
        onCancel={() => setConfirmDelete(false)}
      />
    </div>
  );
}

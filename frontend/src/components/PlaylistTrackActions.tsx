import { ArrowDown, ArrowUp, Trash2 } from "lucide-react";

interface PlaylistTrackActionsProps {
  busy: boolean;
  isFirst: boolean;
  isLast: boolean;
  onMoveUp: () => void;
  onMoveDown: () => void;
  onRemove: () => void;
}

export function PlaylistTrackActions({
  busy, isFirst, isLast, onMoveUp, onMoveDown, onRemove,
}: PlaylistTrackActionsProps) {
  return (
    <>
      <button
        type="button"
        className="btn-icon"
        disabled={busy || isFirst}
        aria-label="Move track up"
        onClick={onMoveUp}
      >
        <ArrowUp size={15} />
      </button>
      <button
        type="button"
        className="btn-icon"
        disabled={busy || isLast}
        aria-label="Move track down"
        onClick={onMoveDown}
      >
        <ArrowDown size={15} />
      </button>
      <button
        type="button"
        className="btn-icon"
        disabled={busy}
        aria-label="Remove track from playlist"
        onClick={onRemove}
      >
        <Trash2 size={15} />
      </button>
    </>
  );
}

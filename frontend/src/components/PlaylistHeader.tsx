import { Globe, ListMusic, Lock, Pencil, Play, Redo2, Trash2, Undo2 } from "lucide-react";
import type { Playlist } from "../types/playlist";

interface PlaylistHeaderProps {
  playlist: Playlist;
  onPlayAll: () => void;
  onEdit: () => void;
  onUndo: () => void;
  onRedo: () => void;
  onDelete: () => void;
  busy?: boolean;
}

export function PlaylistHeader({
  playlist, onPlayAll, onEdit, onUndo, onRedo, onDelete, busy = false,
}: PlaylistHeaderProps) {
  const firstArt = playlist.tracks.find((r) => r.tracks?.artwork_url)?.tracks?.artwork_url;

  return (
    <>
      <section className="hero-banner">
        {firstArt ? (
          <img src={firstArt} alt={playlist.name} className="hero-art" />
        ) : (
          <div className="hero-art" style={{ background: "#282828", display: "flex", alignItems: "center", justifyContent: "center" }}>
            <ListMusic size={64} color="#b3b3b3" />
          </div>
        )}
        <div style={{ minWidth: 0, flex: 1 }}>
          <span style={{ fontSize: "0.78rem", fontWeight: 700, textTransform: "uppercase", display: "inline-flex", alignItems: "center", gap: 6 }}>
            {playlist.is_public ? <Globe size={13} /> : <Lock size={13} />}
            {playlist.is_public ? "Public Playlist" : "Private Playlist"}
          </span>
          <h1
            className="hero-title"
            style={{ margin: "6px 0 10px", cursor: "pointer" }}
            title="Click to edit playlist details"
            onClick={onEdit}
          >
            {playlist.name}
          </h1>
          {playlist.description && <p className="muted">{playlist.description}</p>}
          <p className="muted" style={{ marginTop: 6, fontWeight: 600 }}>
            {playlist.tracks.length} {playlist.tracks.length === 1 ? "song" : "songs"}
          </p>
        </div>
      </section>
      <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 20, flexWrap: "wrap" }}>
        <button
          type="button"
          className="play-fab-green play-fab-lg"
          aria-label="Play playlist"
          onClick={onPlayAll}
          disabled={playlist.tracks.length === 0}
        >
          <Play size={24} fill="#000" />
        </button>
        <button type="button" className="btn-secondary" disabled={busy} onClick={onEdit} aria-label="Edit playlist details" title="Edit details">
          <Pencil size={16} />
        </button>
        <button type="button" className="btn-secondary" disabled={busy} onClick={onUndo} aria-label="Undo playlist edit" title="Undo">
          <Undo2 size={17} />
        </button>
        <button type="button" className="btn-secondary" disabled={busy} onClick={onRedo} aria-label="Redo playlist edit" title="Redo">
          <Redo2 size={17} />
        </button>
        <button type="button" className="btn-danger" disabled={busy} onClick={onDelete} aria-label="Delete playlist" title="Delete playlist">
          <Trash2 size={17} />
        </button>
      </div>
      <div className="track-table-head">
        <span>#</span><span /><span>Title</span><span>Genre</span><span>Time</span><span />
      </div>
    </>
  );
}

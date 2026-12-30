import { useEffect, useState } from "react";
import type { Playlist, PlaylistCreateInput } from "../types/playlist";

interface EditPlaylistModalProps {
  isOpen: boolean;
  playlist: Playlist;
  onClose: () => void;
  onSave: (updates: Partial<PlaylistCreateInput>) => Promise<void>;
}

export function EditPlaylistModal({
  isOpen, playlist, onClose, onSave,
}: EditPlaylistModalProps) {
  const [name, setName] = useState(playlist.name);
  const [description, setDescription] = useState(playlist.description ?? "");
  const [isPublic, setIsPublic] = useState(playlist.is_public);
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (isOpen) {
      setName(playlist.name);
      setDescription(playlist.description ?? "");
      setIsPublic(playlist.is_public);
      setErr(null);
    }
  }, [isOpen, playlist]);

  if (!isOpen) return null;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) { setErr("Playlist name is required."); return; }
    setSaving(true);
    setErr(null);
    try {
      await onSave({ name: name.trim(), description: description.trim(), is_public: isPublic });
      onClose();
    } catch (ex: unknown) {
      setErr(ex instanceof Error ? ex.message : "Failed to update playlist.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Edit playlist details">
      <form className="modal-card" onSubmit={(e) => void submit(e)}>
        <h3>Edit details</h3>
        {err && <p style={{ color: "var(--danger)" }}>{err}</p>}
        <input
          placeholder="Playlist name"
          maxLength={100}
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
        />
        <textarea
          placeholder="Add an optional description"
          maxLength={500}
          rows={3}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />
        <label style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <input
            type="checkbox"
            checked={isPublic}
            onChange={(e) => setIsPublic(e.target.checked)}
          />
          <span>Make playlist public</span>
        </label>
        <div style={{ display: "flex", justifyContent: "flex-end", gap: 10 }}>
          <button type="button" className="btn-secondary" onClick={onClose}>Cancel</button>
          <button type="submit" className="btn-primary" disabled={saving}>
            {saving ? "Saving..." : "Save"}
          </button>
        </div>
      </form>
    </div>
  );
}

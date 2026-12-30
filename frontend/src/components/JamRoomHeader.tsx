import { Copy, LogOut } from "lucide-react";

interface JamRoomHeaderProps {
  name: string;
  roomCode: string;
  onCopyInvite: () => void;
  onLeave: () => void;
}

export function JamRoomHeader({
  name, roomCode, onCopyInvite, onLeave,
}: JamRoomHeaderProps) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
      <div>
        <h1 style={{ fontSize: "1.65rem" }}>{name}</h1>
        <span className="muted">Code: <strong>{roomCode}</strong></span>
      </div>
      <div style={{ display: "flex", gap: 8 }}>
        <button type="button" className="btn-secondary" onClick={onCopyInvite}>
          <Copy size={14} style={{ marginRight: 6 }} /> Copy Invite
        </button>
        <button type="button" className="btn-secondary" onClick={onLeave}>
          <LogOut size={14} style={{ marginRight: 6 }} /> Leave
        </button>
      </div>
    </div>
  );
}

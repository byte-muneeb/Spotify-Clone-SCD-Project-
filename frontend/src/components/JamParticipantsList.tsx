import { Crown, Shield, UserMinus } from "lucide-react";
import { useState } from "react";
import { useAuthStore } from "../stores/authStore";
import type { JamParticipant, JamRole } from "../types/jam";
import { ConfirmModal } from "./ConfirmModal";

interface JamParticipantsListProps {
  participants: JamParticipant[];
  onlineUserIds: string[];
  currentUserId: string;
  myRole: JamRole;
  onChangeRole: (userId: string, role: "co_host" | "listener") => void;
  onKick: (userId: string) => void;
}

export function JamParticipantsList({
  participants, onlineUserIds, currentUserId, myRole, onChangeRole, onKick,
}: JamParticipantsListProps) {
  const [kickTarget, setKickTarget] = useState<string | null>(null);
  const myProfileName = useAuthStore((s) => s.profile?.display_name ?? null);
  const isHost = myRole === "host";

  return (
    <section className="card" style={{ padding: 16 }}>
      <h2 style={{ fontSize: "1.05rem", marginBottom: 12 }}>
        Listeners ({participants.length})
      </h2>
      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        {participants.map((p) => {
          const online = onlineUserIds.includes(p.user_id);
          const isMe = p.user_id === currentUserId;
          const label = p.display_name || (isMe && myProfileName) || p.user_id.slice(0, 8);
          return (
            <div
              key={p.user_id}
              style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0 }}>
                <span
                  title={online ? "Online" : "Offline"}
                  style={{
                    width: 8, height: 8, borderRadius: "50%",
                    background: online ? "var(--accent)" : "#666", flexShrink: 0,
                  }}
                />
                <span className="truncate" style={{ fontWeight: isMe ? 700 : 500 }}>
                  {label}{isMe ? " (You)" : ""}
                </span>
                <span className="chip" style={{ fontSize: "0.72rem", padding: "2px 8px" }}>
                  {p.role === "host" && <Crown size={11} style={{ marginRight: 4 }} />}
                  {p.role === "co_host" && <Shield size={11} style={{ marginRight: 4 }} />}
                  {p.role}
                </span>
              </div>
              {isHost && !isMe && p.role !== "host" && (
                <div style={{ display: "flex", gap: 6 }}>
                  <button
                    type="button"
                    className="btn-secondary"
                    style={{ fontSize: "0.75rem", padding: "4px 8px" }}
                    onClick={() => onChangeRole(p.user_id, p.role === "co_host" ? "listener" : "co_host")}
                  >
                    {p.role === "co_host" ? "Demote" : "Co-Host"}
                  </button>
                  <button
                    type="button"
                    className="btn-icon"
                    aria-label="Kick participant"
                    onClick={() => setKickTarget(p.user_id)}
                  >
                    <UserMinus size={15} />
                  </button>
                </div>
              )}
            </div>
          );
        })}
      </div>
      <ConfirmModal
        isOpen={kickTarget !== null}
        title="Remove participant?"
        message="This listener will be removed from the Jam Room."
        confirmLabel="Kick"
        onConfirm={() => { if (kickTarget) onKick(kickTarget); setKickTarget(null); }}
        onCancel={() => setKickTarget(null)}
      />
    </section>
  );
}

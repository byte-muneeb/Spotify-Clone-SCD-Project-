import { useRef } from "react";
import { JAM_EMOJIS, type JamEmoji, type JamReaction } from "../types/jam";

interface JamReactionOverlayProps {
  reactions: JamReaction[];
  onReact: (emoji: JamEmoji) => void;
}

export function JamReactionOverlay({ reactions, onReact }: JamReactionOverlayProps) {
  const lastClickRef = useRef<number>(0);

  const handleClick = (emoji: JamEmoji) => {
    const now = Date.now();
    if (now - lastClickRef.current < 400) return;
    lastClickRef.current = now;
    onReact(emoji);
  };

  return (
    <section className="card" style={{ padding: 14, position: "relative" }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 10 }}>
        <span className="muted" style={{ fontSize: "0.85rem" }}>Live Reactions</span>
        <div style={{ display: "flex", gap: 8 }}>
          {JAM_EMOJIS.map((emoji) => (
            <button
              key={emoji}
              type="button"
              className="btn-secondary"
              aria-label={`React with ${emoji}`}
              style={{ fontSize: "1.15rem", padding: "6px 10px" }}
              onClick={() => handleClick(emoji)}
            >
              {emoji}
            </button>
          ))}
        </div>
      </div>
      {reactions.length > 0 && (
        <div
          aria-live="polite"
          style={{
            display: "flex", gap: 10, marginTop: 10, flexWrap: "wrap",
            fontSize: "1.4rem", minHeight: 28,
          }}
        >
          {reactions.map((r) => (
            <span key={r.id} title={`Reaction from ${r.user_id.slice(0, 8)}`}>
              {r.emoji}
            </span>
          ))}
        </div>
      )}
    </section>
  );
}

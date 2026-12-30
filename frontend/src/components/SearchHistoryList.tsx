import { Clock, X } from "lucide-react";
import { useState } from "react";
import type { SearchHistoryItem } from "../types/playlist";
import { ConfirmModal } from "./ConfirmModal";

interface SearchHistoryListProps {
  items: SearchHistoryItem[];
  onSelectQuery: (query: string) => void;
  onDeleteItem: (id: string) => void;
  onClearAll: () => void;
}

export function SearchHistoryList({
  items,
  onSelectQuery,
  onDeleteItem,
  onClearAll,
}: SearchHistoryListProps) {
  const [confirmOpen, setConfirmOpen] = useState(false);

  if (items.length === 0) return null;

  return (
    <section style={{ marginTop: 18 }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 10,
        }}
      >
        <h3 style={{ fontSize: "0.95rem", color: "var(--text-secondary)" }}>
          Recent Searches
        </h3>
        <button
          type="button"
          className="muted"
          onClick={() => setConfirmOpen(true)}
        >
          Clear all
        </button>
      </div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
        {items.map((item) => (
          <span key={item.id} className="chip">
            <Clock size={13} color="#b3b3b3" />
            <button type="button" onClick={() => onSelectQuery(item.query)}>
              {item.query}
            </button>
            <button
              type="button"
              aria-label={`Remove ${item.query}`}
              onClick={() => onDeleteItem(item.id)}
            >
              <X size={13} />
            </button>
          </span>
        ))}
      </div>
      <ConfirmModal
        isOpen={confirmOpen}
        title="Clear search history?"
        message="This permanently removes all of your recent search queries."
        confirmLabel="Clear history"
        onConfirm={() => {
          setConfirmOpen(false);
          onClearAll();
        }}
        onCancel={() => setConfirmOpen(false)}
      />
    </section>
  );
}

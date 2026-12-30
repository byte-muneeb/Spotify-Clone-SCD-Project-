import { Radio } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ErrorBanner } from "../components/StateViews";
import { createJamRoom, joinJamRoom } from "../services/jamApi";

const CODE_RE = /^[A-Z2-9]{8}$/;

export function JamLobbyPage() {
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [allowGuestQueue, setAllowGuestQueue] = useState(true);
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const room = await createJamRoom(name.trim(), allowGuestQueue);
      navigate(`/jam/${room.room_code}`);
    } catch (ex: unknown) {
      setError(ex instanceof Error ? ex.message : "Could not create Jam Room.");
    } finally {
      setBusy(false);
    }
  };

  const handleJoin = async (e: React.FormEvent) => {
    e.preventDefault();
    const norm = code.trim().toUpperCase();
    if (!CODE_RE.test(norm)) {
      setError("Enter a valid 8-character room code (A-Z, 2-9).");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await joinJamRoom(norm);
      navigate(`/jam/${norm}`);
    } catch (ex: unknown) {
      setError(ex instanceof Error ? ex.message : "Unable to join Jam Room.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ maxWidth: 680 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 16 }}>
        <Radio size={28} color="#1db954" />
        <h1 style={{ fontSize: "1.85rem" }}>Live Jam Room</h1>
      </div>
      {error && <ErrorBanner message={error} />}
      <div style={{ display: "grid", gap: 20, marginTop: 16 }}>
        <form className="card" style={{ padding: 20, display: "grid", gap: 12 }} onSubmit={(e) => void handleCreate(e)}>
          <h2>Start a Jam Room</h2>
          <input
            placeholder="Room name (e.g. Late Night Lo-Fi)"
            minLength={2}
            maxLength={80}
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
          <label style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <input
              type="checkbox"
              checked={allowGuestQueue}
              onChange={(e) => setAllowGuestQueue(e.target.checked)}
            />
            Allow listeners to add tracks to the collaborative queue
          </label>
          <button type="submit" className="btn-primary" disabled={busy}>Create Jam Room</button>
        </form>
        <form className="card" style={{ padding: 20, display: "grid", gap: 12 }} onSubmit={(e) => void handleJoin(e)}>
          <h2>Join with 8-Character Code</h2>
          <input
            placeholder="e.g. ABCD2345"
            maxLength={8}
            value={code}
            onChange={(e) => setCode(e.target.value.toUpperCase())}
            required
          />
          <button type="submit" className="btn-secondary" disabled={busy}>Join Room</button>
        </form>
      </div>
    </div>
  );
}

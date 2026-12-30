import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ConfirmModal } from "../components/ConfirmModal";
import { JamParticipantsList } from "../components/JamParticipantsList";
import { JamQueuePanel } from "../components/JamQueuePanel";
import { JamReactionOverlay } from "../components/JamReactionOverlay";
import { JamRoomHeader } from "../components/JamRoomHeader";
import { JamSyncPlayer } from "../components/JamSyncPlayer";
import { ErrorBanner, LoadingSkeleton } from "../components/StateViews";
import { useJamDriftSync } from "../hooks/useJamDriftSync";
import { useJamRealtime } from "../hooks/useJamRealtime";
import {
  addJamQueueTrack, fetchJamQueue, fetchJamSnapshot, joinJamRoom, kickJamMember,
  leaveJamRoom, removeJamQueueItem, sendJamPlayback, sendJamReaction,
  updateJamRole, voteJamTrack,
} from "../services/jamApi";
import { useAuthStore } from "../stores/authStore";
import { useJamStore } from "../stores/jamStore";
import { usePlayerStore } from "../stores/playerStore";
import type { JamEmoji, JamRole } from "../types/jam";

export function JamRoomPage() {
  const { code = "" } = useParams();
  const navigate = useNavigate();
  const userId = useAuthStore((s) => s.userId ?? "");
  const { room, queue, onlineUserIds, reactions, syncStatus, setRoom, setQueue, pushReaction, reset } = useJamStore();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [confirmLeave, setConfirmLeave] = useState(false);

  const loadRoom = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    setError(null);
    try {
      const [snap, items] = await Promise.all([silent ? fetchJamSnapshot(code) : joinJamRoom(code), fetchJamQueue(code)]);
      setRoom(snap); setQueue(items);
    } catch (ex: unknown) {
      if (!silent) setError(ex instanceof Error ? ex.message : "Jam Room unavailable.");
    } finally { if (!silent) setLoading(false); }
  }, [code, setRoom, setQueue]);

  useEffect(() => { void loadRoom(false); return () => reset(); }, [loadRoom, reset]);
  const { broadcastSync, broadcastReaction, broadcastQueueUpdate } = useJamRealtime(room?.id, code, userId);
  const onSeek = useCallback((sec: number) => usePlayerStore.getState().setPosition(sec), []);
  const { forceResync } = useJamDriftSync(onSeek);
  if (loading) return <LoadingSkeleton count={4} />;
  if (error || !room) return <ErrorBanner message={error ?? "Room ended."} onRetry={() => void loadRoom(false)} />;

  const myRole: JamRole = room.participants.find((p) => p.user_id === userId)?.role ?? "listener";
  const applyPlayback = async (isPlaying: boolean, pos: number, trackId?: string | null) => {
    const ts = Date.now() / 1000;
    setRoom({ ...room, is_playing: isPlaying, position_sec: pos, current_track_id: trackId ?? room.current_track_id, server_timestamp: ts });
    broadcastSync({ is_playing: isPlaying, position_sec: pos, server_timestamp: ts, current_track_id: trackId });
    void sendJamPlayback(code, { is_playing: isPlaying, position_sec: pos, current_track_id: trackId }).catch(() => {});
  };
  const handleTogglePlay = () => applyPlayback(!room.is_playing, usePlayerStore.getState().positionSec, room.current_track_id);
  const handleSkip = async () => {
    const next = queue[0];
    if (!next) return;
    if (next.tracks) usePlayerStore.getState().playTrack(next.tracks);
    setQueue(queue.slice(1));
    await applyPlayback(true, 0, next.track_id);
    await removeJamQueueItem(code, next.id);
    broadcastQueueUpdate();
  };
  const handleReact = (emoji: JamEmoji) => {
    pushReaction(userId, emoji); broadcastReaction(emoji);
    void sendJamReaction(code, emoji).catch(() => {});
  };
  const refreshQueue = () => { broadcastQueueUpdate(); return fetchJamQueue(code).then(setQueue); };

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <JamRoomHeader name={room.name} roomCode={room.room_code} onCopyInvite={() => void navigator.clipboard.writeText(window.location.href)} onLeave={() => setConfirmLeave(true)} />
      <JamSyncPlayer room={room} myRole={myRole} syncStatus={syncStatus} onTogglePlay={() => void handleTogglePlay()} onSkipNext={() => void handleSkip()} onResync={forceResync} />
      <JamReactionOverlay reactions={reactions} onReact={handleReact} />
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 16 }}>
        <JamQueuePanel
          queue={queue} currentUserId={userId} myRole={myRole} allowGuestQueue={room.allow_guest_queue}
          onAddTrack={(tid) => void addJamQueueTrack(code, tid).then(refreshQueue)}
          onToggleVote={(iid) => void voteJamTrack(code, iid).then(refreshQueue)}
          onRemoveItem={(iid) => void removeJamQueueItem(code, iid).then(refreshQueue)}
        />
        <JamParticipantsList
          participants={room.participants} onlineUserIds={onlineUserIds} currentUserId={userId} myRole={myRole}
          onChangeRole={(uid, r) => void updateJamRole(code, uid, r).then(() => void loadRoom(true))}
          onKick={(uid) => void kickJamMember(code, uid).then(() => void loadRoom(true))}
        />
      </div>
      <ConfirmModal
        isOpen={confirmLeave} title="Leave Jam Room?" confirmLabel="Leave"
        message={myRole === "host" ? "Leaving hands off host control to the next co-host or listener." : "You can rejoin anytime."}
        onConfirm={() => { setConfirmLeave(false); void leaveJamRoom(code).finally(() => navigate("/jam")); }}
        onCancel={() => setConfirmLeave(false)}
      />
    </div>
  );
}

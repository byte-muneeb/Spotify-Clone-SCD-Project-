import type { RealtimeChannel } from "@supabase/supabase-js";
import { useCallback, useEffect, useRef } from "react";
import { fetchJamQueue, fetchJamSnapshot } from "../services/jamApi";
import { supabase } from "../services/supabaseClient";
import { useJamStore } from "../stores/jamStore";
import type { JamEmoji } from "../types/jam";

interface SyncPayload {
  is_playing: boolean;
  position_sec: number;
  server_timestamp: number;
  current_track_id?: string | null;
}

export function useJamRealtime(roomId: string | undefined, roomCode: string, userId: string) {
  const channelRef = useRef<RealtimeChannel | null>(null);
  const lastSnapAt = useRef<number>(Date.now());

  useEffect(() => {
    if (!roomId || !userId) return;
    const channel = supabase.channel(`jam-room:${roomId}`, {
      config: { presence: { key: userId } },
    });
    channelRef.current = channel;

    const refreshSnapshotThrottled = () => {
      const now = Date.now();
      if (now - lastSnapAt.current < 1200) return;
      lastSnapAt.current = now;
      void fetchJamSnapshot(roomCode).then((snap) => useJamStore.getState().setRoom(snap)).catch(() => {});
    };

    channel.on("broadcast", { event: "sync_state" }, ({ payload }) => {
      const data = payload as SyncPayload;
      useJamStore.getState().patchPlayback(
        data.is_playing, data.position_sec, data.server_timestamp, data.current_track_id,
      );
    });

    channel.on("broadcast", { event: "reaction" }, ({ payload }) => {
      const data = payload as { user_id: string; emoji: JamEmoji };
      useJamStore.getState().pushReaction(data.user_id, data.emoji);
    });

    channel.on("broadcast", { event: "queue_updated" }, () => {
      void fetchJamQueue(roomCode).then((q) => useJamStore.getState().setQueue(q)).catch(() => {});
    });

    channel.on("presence", { event: "sync" }, () => {
      const state = channel.presenceState();
      useJamStore.getState().setOnlineUserIds(Object.keys(state));
      refreshSnapshotThrottled();
    });

    channel.subscribe((status) => {
      if (status === "SUBSCRIBED") {
        void channel.track({ user_id: userId, online_at: new Date().toISOString() });
      }
    });

    return () => {
      void supabase.removeChannel(channel);
      channelRef.current = null;
    };
  }, [roomId, roomCode, userId]);

  const broadcastSync = useCallback((payload: SyncPayload) => {
    void channelRef.current?.send({ type: "broadcast", event: "sync_state", payload });
  }, []);

  const broadcastReaction = useCallback((emoji: JamEmoji) => {
    void channelRef.current?.send({
      type: "broadcast", event: "reaction", payload: { user_id: userId, emoji },
    });
  }, [userId]);

  const broadcastQueueUpdate = useCallback(() => {
    void channelRef.current?.send({ type: "broadcast", event: "queue_updated", payload: {} });
  }, []);

  return { broadcastSync, broadcastReaction, broadcastQueueUpdate };
}

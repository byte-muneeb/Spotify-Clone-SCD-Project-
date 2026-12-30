import { useCallback, useEffect } from "react";
import { useJamStore } from "../stores/jamStore";
import { usePlayerStore } from "../stores/playerStore";

export const DRIFT_THRESHOLD_SEC = 0.4;

export function computeExpectedPosition(
  positionSec: number,
  serverTimestamp: number,
  isPlaying: boolean,
  nowSec: number = Date.now() / 1000,
): number {
  if (!isPlaying) return Math.max(0, positionSec);
  return Math.max(0, positionSec + Math.max(0, nowSec - serverTimestamp));
}

export function useJamDriftSync(onSeek: (sec: number) => void) {
  const room = useJamStore((s) => s.room);
  const setSyncStatus = useJamStore((s) => s.setSyncStatus);

  const applySync = useCallback(
    (force: boolean) => {
      if (!room) return;
      const expected = computeExpectedPosition(
        room.position_sec, room.server_timestamp, room.is_playing,
      );
      const localPos = usePlayerStore.getState().positionSec;
      const drift = Math.abs(expected - localPos);
      if (force || drift > DRIFT_THRESHOLD_SEC) {
        setSyncStatus("resyncing");
        onSeek(expected);
        usePlayerStore.getState().setPlaying(room.is_playing);
        window.setTimeout(() => setSyncStatus("synced"), 300);
      } else {
        setSyncStatus("synced");
      }
    },
    [room, onSeek, setSyncStatus],
  );

  useEffect(() => {
    if (!room) return;
    applySync(false);
    const timer = window.setInterval(() => applySync(false), 2000);
    return () => window.clearInterval(timer);
  }, [room, applySync]);

  return { forceResync: () => applySync(true) };
}

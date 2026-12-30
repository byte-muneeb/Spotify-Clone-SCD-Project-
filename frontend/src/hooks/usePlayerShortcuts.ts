import { useEffect } from "react";
import { usePlayerStore } from "../stores/playerStore";

export function usePlayerShortcuts(seekBy: (deltaSec: number) => void): void {
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null;
      const tag = target?.tagName ?? "";
      if (
        tag === "INPUT" ||
        tag === "TEXTAREA" ||
        tag === "SELECT" ||
        target?.isContentEditable
      ) {
        return;
      }
      const player = usePlayerStore.getState();
      if (event.code === "Space") {
        event.preventDefault();
        player.togglePlay();
      } else if (event.key === "ArrowRight") {
        event.preventDefault();
        seekBy(10);
      } else if (event.key === "ArrowLeft") {
        event.preventDefault();
        seekBy(-10);
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        player.setVolume(player.volume + 0.08);
      } else if (event.key === "ArrowDown") {
        event.preventDefault();
        player.setVolume(player.volume - 0.08);
      } else if (event.key.toLowerCase() === "m") {
        player.toggleMute();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [seekBy]);
}

import type { Track } from "./track";

export type RepeatMode = "off" | "all" | "one";

export interface QueueItem {
  key: string;
  track: Track;
}

export interface PlayerState {
  currentTrack: Track | null;
  isPlaying: boolean;
  positionSec: number;
  durationSec: number;
  volume: number;
  muted: boolean;
  queueDrawerOpen: boolean;
  nowPlayingOpen: boolean;
}

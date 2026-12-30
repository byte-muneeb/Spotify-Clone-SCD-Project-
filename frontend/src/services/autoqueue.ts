import { fetchHomeShelves } from "./discoveryApi";
import type { Track } from "../types/track";

const RECENT_AUTOQUEUE = new Set<string>();
const MAX_RECENT = 25;

export async function fetchAutoqueueTrack(
  currentTrack: Track,
): Promise<Track | null> {
  try {
    const shelves = await fetchHomeShelves();
    const pool = [...shelves.recommended, ...shelves.trending];
    const currentKey = `${currentTrack.provider}:${currentTrack.provider_track_id}`;
    RECENT_AUTOQUEUE.add(currentKey);
    if (RECENT_AUTOQUEUE.size > MAX_RECENT) {
      const oldest = RECENT_AUTOQUEUE.values().next().value;
      if (oldest) RECENT_AUTOQUEUE.delete(oldest);
    }
    const candidate =
      pool.find((t) => !RECENT_AUTOQUEUE.has(`${t.provider}:${t.provider_track_id}`)) ??
      pool.find((t) => `${t.provider}:${t.provider_track_id}` !== currentKey);
    return candidate ?? null;
  } catch {
    return null;
  }
}

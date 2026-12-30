import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAutoqueueTrack } from "../services/autoqueue";
import { postPlayEvent } from "../services/libraryApi";
import { usePlayerStore } from "../stores/playerStore";
import { useQueueStore } from "../stores/queueStore";

export function useDualAudioEngine() {
  const slotA = useRef<HTMLAudioElement | null>(null);
  const slotB = useRef<HTMLAudioElement | null>(null);
  const activeIdx = useRef<0 | 1>(0);
  const preloadedUrl = useRef<string>("");
  const lastTickRef = useRef<number>(0);
  const [audioError, setAudioError] = useState<string | null>(null);
  const currentTrack = usePlayerStore((s) => s.currentTrack);
  const isPlaying = usePlayerStore((s) => s.isPlaying);
  const volume = usePlayerStore((s) => s.volume);
  const muted = usePlayerStore((s) => s.muted);
  const nextTrackRef = useRef(useQueueStore.getState().queue[0]?.track ?? null);

  useEffect(() => useQueueStore.subscribe((s) => { nextTrackRef.current = s.queue[0]?.track ?? null; }), []);
  const activeEl = () => (activeIdx.current === 0 ? slotA.current : slotB.current);
  const idleEl = () => (activeIdx.current === 0 ? slotB.current : slotA.current);

  useEffect(() => {
    slotA.current = new Audio(); slotB.current = new Audio();
    slotA.current.preload = "auto"; slotB.current.preload = "auto";
    return () => { slotA.current?.pause(); slotB.current?.pause(); };
  }, []);

  useEffect(() => {
    const el = activeEl();
    if (el) el.volume = muted ? 0 : volume;
  }, [volume, muted]);

  useEffect(() => {
    if (!currentTrack) return;
    setAudioError(null);
    const prev = activeEl(); const idle = idleEl();
    if (idle && preloadedUrl.current === currentTrack.stream_url) {
      prev?.pause(); activeIdx.current = activeIdx.current === 0 ? 1 : 0; preloadedUrl.current = "";
    }
    const el = activeEl();
    if (!el) return;
    if (el.src !== currentTrack.stream_url) { el.src = currentTrack.stream_url; el.load(); }
    else { el.currentTime = 0; }
    const st = usePlayerStore.getState();
    el.volume = st.muted ? 0 : st.volume;
    if (st.isPlaying) void el.play().catch(() => setAudioError("Playback blocked or stream unavailable."));
    const onTime = () => {
      const now = performance.now();
      if (now - lastTickRef.current < 250) return;
      lastTickRef.current = now;
      const store = usePlayerStore.getState();
      store.setPosition(el.currentTime);
      if (el.duration && Number.isFinite(el.duration)) {
        store.setDuration(el.duration);
        const upcoming = nextTrackRef.current;
        if (upcoming && el.duration - el.currentTime < 12 && idle && preloadedUrl.current !== upcoming.stream_url) {
          idle.src = upcoming.stream_url; idle.load(); preloadedUrl.current = upcoming.stream_url;
        }
      }
    };
    const onEnded = () => {
      if (currentTrack.id) void postPlayEvent(currentTrack.id, el.currentTime * 1000).catch(() => {});
      const q = useQueueStore.getState();
      if (q.repeat === "one" || (q.repeat === "all" && q.queue.length === 0)) {
        el.currentTime = 0; usePlayerStore.getState().setPosition(0); usePlayerStore.getState().setPlaying(true);
        void el.play().catch(() => setAudioError("Unable to loop track."));
        return;
      }
      const next = q.dequeueNext(currentTrack);
      if (next) { usePlayerStore.getState().playTrack(next); return; }
      void fetchAutoqueueTrack(currentTrack).then((a) => {
        if (a) usePlayerStore.getState().playTrack(a); else usePlayerStore.getState().setPlaying(false);
      });
    };
    const onErr = () => setAudioError("Unable to load audio stream.");
    el.addEventListener("timeupdate", onTime); el.addEventListener("ended", onEnded); el.addEventListener("error", onErr);
    return () => { el.removeEventListener("timeupdate", onTime); el.removeEventListener("ended", onEnded); el.removeEventListener("error", onErr); };
  }, [currentTrack]);

  useEffect(() => {
    const el = activeEl();
    if (!el || !currentTrack) return;
    if (isPlaying) void el.play().catch(() => setAudioError("Playback paused by browser."));
    else el.pause();
  }, [isPlaying, currentTrack]);

  const seekTo = useCallback((sec: number) => {
    const el = activeEl();
    if (el && Number.isFinite(sec)) { el.currentTime = Math.max(0, sec); usePlayerStore.getState().setPosition(el.currentTime); }
  }, []);
  return { seekTo, audioError };
}

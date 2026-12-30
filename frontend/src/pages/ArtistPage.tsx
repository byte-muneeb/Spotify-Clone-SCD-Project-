import { BadgeCheck, Play, User, UserCheck, UserPlus } from "lucide-react";
import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StateViews";
import { TrackQuickActions } from "../components/TrackQuickActions";
import { TrackRow } from "../components/TrackRow";
import { useAsyncResource } from "../hooks/useAsyncResource";
import { useQuickLibraryState } from "../hooks/useQuickLibraryState";
import { fetchArtistPage } from "../services/discoveryApi";
import { fetchFollowedArtists, toggleFollowArtist } from "../services/libraryApi";
import { usePlayerStore } from "../stores/playerStore";
import { useQueueStore } from "../stores/queueStore";

export function ArtistPage() {
  const { name = "" } = useParams();
  const decoded = decodeURIComponent(name);
  const [following, setFollowing] = useState(false);
  const playTrack = usePlayerStore((s) => s.playTrack);
  const enqueue = useQueueStore((s) => s.enqueue);
  const enqueueMany = useQueueStore((s) => s.enqueueMany);
  const { playlists, likedIds, setTrackLiked } = useQuickLibraryState();
  const { data, status, error, reload } = useAsyncResource(() => fetchArtistPage(decoded), [decoded]);

  useEffect(() => {
    void fetchFollowedArtists()
      .then((rows) => setFollowing(rows.some((r) => r.artist_name.toLowerCase() === decoded.toLowerCase())))
      .catch(() => {});
  }, [decoded]);

  if (status === "loading") return <LoadingSkeleton count={4} />;
  if (status === "error" || !data) return <ErrorBanner message={error ?? "Artist not found."} onRetry={reload} />;

  const art = data.tracks.find((t) => t.artwork_url)?.artwork_url;
  const playAll = () => {
    if (data.tracks.length === 0) return;
    playTrack(data.tracks[0]);
    if (data.tracks.length > 1) enqueueMany(data.tracks.slice(1));
  };
  const handleFollow = async () => {
    const first = data.tracks[0];
    const res = await toggleFollowArtist(data.artist_name, first?.provider ?? "audius", first?.artist_id ?? "");
    setFollowing(res.following);
  };

  return (
    <div>
      <section className="hero-banner" style={{ background: "linear-gradient(180deg, #1d4d3e 0%, rgba(18,18,18,0.92) 100%)" }}>
        {art ? (
          <img src={art} alt={data.artist_name} className="hero-art" style={{ borderRadius: "50%" }} />
        ) : (
          <div className="hero-art" style={{ borderRadius: "50%", background: "#282828", display: "flex", alignItems: "center", justifyContent: "center" }}>
            <User size={64} color="#b3b3b3" />
          </div>
        )}
        <div>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: "0.85rem", fontWeight: 600 }}>
            <BadgeCheck size={18} color="#3d91f4" /> Verified Artist
          </span>
          <h1 className="hero-title" style={{ margin: "6px 0 8px" }}>{data.artist_name}</h1>
          <p className="muted">
            {data.metrics.total_plays.toLocaleString()} plays · {data.tracks.length} tracks · {data.metrics.total_minutes} min
          </p>
        </div>
      </section>
      <div style={{ display: "flex", alignItems: "center", gap: 16, marginBottom: 22 }}>
        <button type="button" className="play-fab-green play-fab-lg" aria-label="Play artist" onClick={playAll}>
          <Play size={24} fill="#000" />
        </button>
        <button type="button" className="btn-secondary" onClick={() => void handleFollow()}>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
            {following ? <UserCheck size={16} /> : <UserPlus size={16} />}
            {following ? "Following" : "Follow"}
          </span>
        </button>
      </div>
      <h2 style={{ fontSize: "1.35rem", fontWeight: 800, marginBottom: 10 }}>Popular</h2>
      <div className="track-table-head">
        <span>#</span><span /><span>Title</span><span>Genre</span><span>Time</span><span />
      </div>
      {data.tracks.length === 0 ? (
        <EmptyState title="No tracks" subtitle="This artist has no cached tracks." />
      ) : (
        data.tracks.map((track, idx) => (
          <TrackRow
            key={`${track.provider}:${track.provider_track_id}`} track={track} index={idx}
            onPlay={playTrack} onEnqueue={enqueue}
            extraActions={<TrackQuickActions track={track} playlists={playlists} likedIds={likedIds} onLikedChange={setTrackLiked} />}
          />
        ))
      )}
      <section className="artist-about-card">
        <h2 style={{ fontSize: "1.2rem", fontWeight: 800, marginBottom: 8 }}>About</h2>
        <p style={{ fontWeight: 700, marginBottom: 4 }}>{data.metrics.total_plays.toLocaleString()} total plays</p>
        <p className="muted">Verified catalog artist with {data.tracks.length} streamable tracks ({data.metrics.total_minutes} min).</p>
      </section>
    </div>
  );
}

import { Heart, Play, User } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { ShelfCarousel } from "../components/ShelfCarousel";
import { SpotifyFooter } from "../components/SpotifyFooter";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StateViews";
import { useAsyncResource } from "../hooks/useAsyncResource";
import { fetchHomeShelves } from "../services/discoveryApi";
import { usePlayerStore } from "../stores/playerStore";

function greeting(): string {
  const hr = new Date().getHours();
  if (hr < 12) return "Good morning";
  if (hr < 18) return "Good afternoon";
  return "Good evening";
}

export function HomePage() {
  const [pill, setPill] = useState<"all" | "music">("all");
  const playTrack = usePlayerStore((s) => s.playTrack);
  const { data, status, error, reload } = useAsyncResource(fetchHomeShelves, []);

  if (status === "loading") return <LoadingSkeleton count={8} />;
  if (status === "error" || !data) {
    return <ErrorBanner message={error ?? "Unable to load Home shelves."} onRetry={reload} />;
  }

  const quickTracks = (data.recently_played.length > 0 ? data.recently_played : data.trending).slice(0, 5);
  const popularArtists = Array.from(
    new Map([...data.recommended, ...data.trending].map((t) => [t.artist_name, t.artwork_url])).entries(),
  ).slice(0, 6);
  const isEmpty = data.trending.length === 0 && data.recently_played.length === 0 && data.recommended.length === 0;

  return (
    <div>
      <div style={{ display: "flex", gap: 8, marginBottom: 20 }}>
        <button type="button" className={`chip${pill === "all" ? " active" : ""}`} onClick={() => setPill("all")}>All</button>
        <button type="button" className={`chip${pill === "music" ? " active" : ""}`} onClick={() => setPill("music")}>Music</button>
        {pill === "all" && <Link to="/jam" className="chip">Live Jam</Link>}
      </div>
      <h1 style={{ fontSize: "1.9rem", fontWeight: 800, marginBottom: 16 }}>{greeting()}</h1>
      <div className="quick-grid">
        <Link to="/liked" className="quick-card">
          <div className="liked-badge" style={{ width: 56, height: 56, borderRadius: 0 }}>
            <Heart size={22} fill="#fff" color="#fff" />
          </div>
          <span className="truncate" style={{ fontWeight: 700 }}>Liked Songs</span>
        </Link>
        {quickTracks.map((t) => (
          <div key={`${t.provider}:${t.provider_track_id}`} className="quick-card" onClick={() => playTrack(t)}>
            {t.artwork_url ? (
              <img src={t.artwork_url} alt={t.title} style={{ width: 56, height: 56, objectFit: "cover", flexShrink: 0 }} />
            ) : (
              <div style={{ width: 56, height: 56, background: "#282828", flexShrink: 0 }} />
            )}
            <span className="truncate" style={{ fontWeight: 700, fontSize: "0.9rem" }}>{t.title}</span>
            <button type="button" className="play-fab-green card-fab" style={{ width: 38, height: 38 }} aria-label={`Play ${t.title}`}>
              <Play size={16} fill="#000" />
            </button>
          </div>
        ))}
      </div>
      {isEmpty ? (
        <EmptyState title="No tracks cached yet" subtitle="Search Audius or Jamendo from the top bar." />
      ) : (
        <>
          <ShelfCarousel title="Trending songs" tracks={data.trending} onPlayTrack={playTrack} />
          {popularArtists.length > 0 && (
            <section style={{ marginBottom: 28 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 14 }}>
                <h2 style={{ fontSize: "1.35rem", fontWeight: 800 }}>Popular artists</h2>
                <Link to="/browse" className="muted" style={{ fontWeight: 700 }}>Show all</Link>
              </div>
              <div className="card-grid">
                {popularArtists.map(([artist, art]) => (
                  <Link key={artist} to={`/artist/${encodeURIComponent(artist)}`} className="track-card">
                    <div style={{ width: "100%", aspectRatio: "1/1", borderRadius: "50%", overflow: "hidden", background: "#282828", display: "flex", alignItems: "center", justifyContent: "center" }}>
                      {art ? <img src={art} alt={artist} style={{ width: "100%", height: "100%", objectFit: "cover" }} /> : <User size={40} color="#b3b3b3" />}
                    </div>
                    <div className="truncate" style={{ fontWeight: 700, fontSize: "0.92rem" }}>{artist}</div>
                    <div className="muted" style={{ fontSize: "0.8rem" }}>Artist</div>
                  </Link>
                ))}
              </div>
            </section>
          )}
          <ShelfCarousel title="Made For You" tracks={data.recommended} onPlayTrack={playTrack} />
          {pill === "all" && <ShelfCarousel title="Recently Played" tracks={data.recently_played} onPlayTrack={playTrack} />}
        </>
      )}
      <SpotifyFooter />
    </div>
  );
}

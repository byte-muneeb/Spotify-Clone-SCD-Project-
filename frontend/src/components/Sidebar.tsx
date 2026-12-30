import { ArrowUpDown, Heart, Library, ListMusic, Plus, User } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { NavLink, useLocation } from "react-router-dom";
import { fetchFollowedArtists, fetchLikedTracks } from "../services/libraryApi";
import { createPlaylist, fetchPlaylists } from "../services/playlistApi";
import type { FollowedArtistRow, Playlist } from "../types/playlist";
import { CreatePlaylistModal } from "./CreatePlaylistModal";

export function Sidebar() {
  const { pathname } = useLocation();
  const [filter, setFilter] = useState<"all" | "playlists" | "artists">("all");
  const [sortAsc, setSortAsc] = useState(false);
  const [playlists, setPlaylists] = useState<Playlist[]>([]);
  const [artists, setArtists] = useState<FollowedArtistRow[]>([]);
  const [likedCount, setLikedCount] = useState(0);
  const [modalOpen, setModalOpen] = useState(false);

  const loadLibrary = useCallback(async () => {
    try {
      const [pls, likes, follows] = await Promise.all([
        fetchPlaylists(), fetchLikedTracks(), fetchFollowedArtists(),
      ]);
      setPlaylists(pls);
      setLikedCount(likes.length);
      setArtists(follows);
    } catch { /* non-blocking */ }
  }, []);

  useEffect(() => { void loadLibrary(); }, [loadLibrary, pathname]);

  const orderedPlaylists = sortAsc
    ? [...playlists].sort((a, b) => a.name.localeCompare(b.name))
    : playlists;

  return (
    <aside className="sidebar" aria-label="Your Library">
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "4px 4px" }}>
        <NavLink to="/library" style={{ display: "flex", alignItems: "center", gap: 10, fontWeight: 700, color: "#b3b3b3" }}>
          <Library size={22} />
          <span className="lib-text">Your Library</span>
        </NavLink>
        <button type="button" className="btn-secondary" style={{ padding: "5px 12px", fontSize: "0.82rem", display: "inline-flex", alignItems: "center", gap: 5 }} aria-label="Create playlist" title="Create playlist" onClick={() => setModalOpen(true)}>
          <Plus size={16} />
          <span>Create</span>
        </button>
      </div>
      <div className="lib-text" style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center", justifyContent: "space-between" }}>
        <div style={{ display: "flex", gap: 6 }}>
          {(["all", "playlists", "artists"] as const).map((f) => (
            <button key={f} type="button" className={`chip${filter === f ? " active" : ""}`} style={{ padding: "4px 10px", fontSize: "0.78rem" }} onClick={() => setFilter(f)}>
              {f === "all" ? "All" : f === "playlists" ? "Playlists" : "Artists"}
            </button>
          ))}
        </div>
        <button type="button" className="muted" style={{ display: "inline-flex", alignItems: "center", gap: 4, fontSize: "0.76rem", padding: "2px 4px" }} onClick={() => setSortAsc((v) => !v)} title="Sort library">
          <span>{sortAsc ? "A–Z" : "Recents"}</span>
          <ArrowUpDown size={13} />
        </button>
      </div>
      <div className="lib-scroll">
        {filter !== "artists" && (
          <NavLink to="/liked" className={({ isActive }) => `lib-row${isActive ? " active" : ""}`}>
            <div className="liked-badge"><Heart size={20} fill="#fff" color="#fff" /></div>
            <div className="lib-text truncate">
              <div className="truncate" style={{ fontWeight: 600 }}>Liked Songs</div>
              <div className="muted">Playlist · {likedCount} songs</div>
            </div>
          </NavLink>
        )}
        {filter !== "artists" && orderedPlaylists.map((pl) => (
          <NavLink key={pl.id} to={`/playlist/${pl.id}`} className={({ isActive }) => `lib-row${isActive ? " active" : ""}`}>
            <div style={{ width: 48, height: 48, borderRadius: 6, background: "#282828", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
              <ListMusic size={20} color="#b3b3b3" />
            </div>
            <div className="lib-text truncate">
              <div className="truncate" style={{ fontWeight: 600 }}>{pl.name}</div>
              <div className="muted truncate">Playlist · {pl.tracks.length} tracks</div>
            </div>
          </NavLink>
        ))}
        {filter !== "playlists" && artists.map((a) => (
          <NavLink key={a.artist_name} to={`/artist/${encodeURIComponent(a.artist_name)}`} className={({ isActive }) => `lib-row${isActive ? " active" : ""}`}>
            <div style={{ width: 48, height: 48, borderRadius: "50%", background: "#282828", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
              <User size={20} color="#b3b3b3" />
            </div>
            <div className="lib-text truncate">
              <div className="truncate" style={{ fontWeight: 600 }}>{a.artist_name}</div>
              <div className="muted">Artist</div>
            </div>
          </NavLink>
        ))}
      </div>
      <CreatePlaylistModal isOpen={modalOpen} onClose={() => setModalOpen(false)} onCreate={async (input) => { await createPlaylist(input); void loadLibrary(); }} />
    </aside>
  );
}

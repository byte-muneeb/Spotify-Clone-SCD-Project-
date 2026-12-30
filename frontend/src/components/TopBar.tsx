import { ChevronLeft, ChevronRight, Compass, Home, LogOut, Radio, Search } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { useAuthStore } from "../stores/authStore";
import { SpotifyLogo } from "./SpotifyLogo";

export function TopBar() {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [params] = useSearchParams();
  const profile = useAuthStore((s) => s.profile);
  const email = useAuthStore((s) => s.email);
  const signOut = useAuthStore((s) => s.signOut);
  const [query, setQuery] = useState(params.get("q") ?? "");

  useEffect(() => {
    if (pathname === "/search") setQuery(params.get("q") ?? "");
  }, [pathname, params]);

  const label = profile?.display_name || email?.split("@")[0] || "Listener";
  const initial = label.charAt(0).toUpperCase();

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = query.trim();
    navigate(trimmed ? `/search?q=${encodeURIComponent(trimmed)}` : "/search");
  };

  return (
    <header className="topbar">
      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <Link to="/" aria-label="Spotify Home" style={{ display: "inline-flex", marginRight: 6 }}>
          <SpotifyLogo size={32} color="#ffffff" />
        </Link>
        <button type="button" className="btn-icon" aria-label="Go back" onClick={() => navigate(-1)}>
          <ChevronLeft size={20} />
        </button>
        <button type="button" className="btn-icon" aria-label="Go forward" onClick={() => navigate(1)}>
          <ChevronRight size={20} />
        </button>
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <Link to="/" className="circle-btn" aria-label="Home" title="Home" style={pathname === "/" ? { background: "#2a2a2a", color: "#fff" } : { color: "#b3b3b3" }}>
          <Home size={19} />
        </Link>
        <form className="topbar-search" onSubmit={handleSearch}>
          <Search size={18} color="#b3b3b3" />
          <input
            type="search"
            aria-label="What do you want to play?"
            placeholder="What do you want to play?"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <Link to="/browse" className="btn-icon" aria-label="Browse" title="Browse" style={pathname === "/browse" ? { color: "#fff" } : undefined}>
            <Compass size={18} />
          </Link>
        </form>
      </div>

      <div style={{ display: "flex", alignItems: "center", justifyContent: "flex-end", gap: 8 }}>
        <Link to="/jam" className={`chip${pathname.startsWith("/jam") ? " active" : ""}`} title="Live Synchronized Jam Room">
          <Radio size={15} color={pathname.startsWith("/jam") ? "#000" : "#1ed760"} />
          <span>Jam Room</span>
        </Link>
        <Link to="/profile" className="circle-btn" title={label} aria-label={`Profile: ${label}`} style={{ background: "#1ed760", color: "#000", fontWeight: 800, fontSize: "0.9rem" }}>
          {initial}
        </Link>
        <button type="button" className="btn-icon" title="Sign out" aria-label="Sign out" onClick={() => void signOut().then(() => navigate("/auth"))}>
          <LogOut size={17} />
        </button>
      </div>
    </header>
  );
}

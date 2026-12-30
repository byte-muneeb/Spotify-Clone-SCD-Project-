import { User } from "lucide-react";
import { useState } from "react";
import { ErrorBanner, LoadingSkeleton } from "../components/StateViews";
import { useAsyncResource } from "../hooks/useAsyncResource";
import { fetchProfile, fetchStats, updateProfile } from "../services/libraryApi";
import { useAuthStore } from "../stores/authStore";

export function ProfilePage() {
  const setProfile = useAuthStore((s) => s.setProfile);
  const [name, setName] = useState("");
  const [avatar, setAvatar] = useState("");
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const { data, status, error, reload } = useAsyncResource(async () => {
    const [profile, stats] = await Promise.all([fetchProfile(), fetchStats()]);
    setName(profile.display_name);
    setAvatar(profile.avatar_url ?? "");
    setProfile(profile);
    return { profile, stats };
  }, []);

  if (status === "loading") return <LoadingSkeleton count={3} />;
  if (status === "error" || !data) {
    return <ErrorBanner message={error ?? "Unable to load profile."} onRetry={reload} />;
  }

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    setMsg(null);
    try {
      const updated = await updateProfile({
        display_name: name.trim(),
        avatar_url: avatar.trim() || null,
      });
      setProfile(updated);
      setMsg("Profile updated.");
    } catch (ex: unknown) {
      setErr(ex instanceof Error ? ex.message : "Update failed.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <section className="hero-banner profile-hero">
        {avatar ? (
          <img src={avatar} alt={name} className="hero-art" style={{ borderRadius: "50%" }} />
        ) : (
          <div className="hero-art" style={{ borderRadius: "50%", background: "#282828", display: "flex", alignItems: "center", justifyContent: "center" }}>
            <User size={68} color="#b3b3b3" />
          </div>
        )}
        <div>
          <span style={{ fontSize: "0.82rem", fontWeight: 700, textTransform: "uppercase" }}>Profile</span>
          <h1 className="hero-title" style={{ margin: "6px 0 8px" }}>{name || data.profile.display_name}</h1>
          <p className="muted">
            {data.stats.total_plays} plays · {data.stats.total_minutes} minutes · Top genre: {data.stats.top_genres[0]?.[0] ?? "—"}
          </p>
        </div>
      </section>
      <div className="card-grid" style={{ marginBottom: 24, maxWidth: 720 }}>
        <div className="track-card">
          <span className="muted">Total Plays</span>
          <strong style={{ fontSize: "1.6rem" }}>{data.stats.total_plays}</strong>
        </div>
        <div className="track-card">
          <span className="muted">Minutes Listened</span>
          <strong style={{ fontSize: "1.6rem" }}>{data.stats.total_minutes}</strong>
        </div>
        <div className="track-card">
          <span className="muted">Top Genre</span>
          <strong style={{ fontSize: "1.3rem" }}>{data.stats.top_genres[0]?.[0] ?? "—"}</strong>
        </div>
      </div>
      <form onSubmit={(e) => void save(e)} className="track-card" style={{ padding: 20, gap: 12, maxWidth: 520 }}>
        <h2>Profile details</h2>
        {err && <ErrorBanner message={err} />}
        {msg && <p style={{ color: "var(--accent)" }}>{msg}</p>}
        <input placeholder="Display name" minLength={2} maxLength={50} value={name} onChange={(e) => setName(e.target.value)} required />
        <input type="url" placeholder="HTTPS Avatar URL (optional)" value={avatar} onChange={(e) => setAvatar(e.target.value)} />
        <button type="submit" className="btn-primary" disabled={saving}>
          {saving ? "Saving..." : "Save"}
        </button>
      </form>
    </div>
  );
}

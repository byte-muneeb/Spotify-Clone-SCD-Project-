import { Eye, EyeOff, MailCheck } from "lucide-react";
import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { SpotifyLogo } from "../components/SpotifyLogo";
import { ErrorBanner } from "../components/StateViews";
import { precheckLogin, recordLoginFailure } from "../services/libraryApi";
import { supabase } from "../services/supabaseClient";
import { useAuthStore } from "../stores/authStore";
import { ApiError } from "../types/common";

export function AuthPage() {
  const navigate = useNavigate();
  const accessToken = useAuthStore((s) => s.accessToken);
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [remember, setRemember] = useState(true);
  const [displayName, setDisplayName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [confirmEmail, setConfirmEmail] = useState<string | null>(null);
  if (accessToken) return <Navigate to="/" replace />;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true); setError(null); setConfirmEmail(null);
    const trimmed = email.trim();
    try {
      if (mode === "signin") {
        await precheckLogin(trimmed);
        const { error: authErr } = await supabase.auth.signInWithPassword({ email: trimmed, password });
        if (authErr) { await recordLoginFailure(trimmed).catch(() => {}); setError(authErr.message); return; }
        navigate("/");
      } else {
        const { data: signData, error: signErr } = await supabase.auth.signUp({
          email: trimmed, password, options: { data: { display_name: displayName.trim() } },
        });
        if (signErr) { setError(signErr.message); return; }
        if (signData.session) { navigate("/"); return; }
        setConfirmEmail(trimmed); setMode("signin");
      }
    } catch (ex: unknown) {
      setError(ex instanceof ApiError && ex.status === 429
        ? `Account locked. Try again in ${ex.retryAfterSec ?? 900}s.`
        : ex instanceof Error ? ex.message : "Authentication failed.");
    } finally { setBusy(false); }
  };

  return (
    <div className="auth-shell">
      <form className="auth-card" onSubmit={(e) => void handleSubmit(e)}>
        <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 10 }}>
          <SpotifyLogo size={42} color="#ffffff" />
          <h1 style={{ fontSize: "1.9rem", fontWeight: 800, letterSpacing: "-0.03em", textAlign: "center" }}>
            {mode === "signin" ? "Log in to Spotify" : "Sign up to start listening"}
          </h1>
        </div>
        {error && <ErrorBanner message={error} />}
        {confirmEmail && (
          <div style={{ background: "rgba(30,215,96,0.14)", border: "1px solid #1ed760", borderRadius: 8, padding: 12, display: "flex", gap: 10, fontSize: "0.85rem" }}>
            <MailCheck size={20} color="#1ed760" style={{ flexShrink: 0, marginTop: 2 }} />
            <div><strong style={{ color: "#1ed760", display: "block" }}>Confirm your email first</strong>Check <strong>{confirmEmail}</strong> and confirm your email, then log in below.</div>
          </div>
        )}
        {mode === "signup" && (
          <label className="auth-field"><span>Display name</span><input placeholder="What should we call you?" minLength={2} maxLength={50} value={displayName} onChange={(e) => setDisplayName(e.target.value)} required /></label>
        )}
        <label className="auth-field"><span>Email address</span><input type="email" placeholder="name@domain.com" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
        <label className="auth-field">
          <span>Password</span>
          <div className="auth-pw-wrap">
            <input type={showPw ? "text" : "password"} placeholder="Password" minLength={6} value={password} onChange={(e) => setPassword(e.target.value)} required />
            <button type="button" className="btn-icon" aria-label={showPw ? "Hide password" : "Show password"} onClick={() => setShowPw((v) => !v)}>{showPw ? <EyeOff size={17} /> : <Eye size={17} />}</button>
          </div>
        </label>
        {mode === "signin" && (
          <label style={{ display: "flex", alignItems: "center", gap: 10, fontSize: "0.86rem", cursor: "pointer" }}>
            <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} style={{ accentColor: "#1ed760", width: 16, height: 16 }} /><span>Remember me</span>
          </label>
        )}
        <button type="submit" className="btn-primary" style={{ padding: "13px 20px", fontSize: "0.98rem", marginTop: 4 }} disabled={busy}>{busy ? "Please wait..." : mode === "signin" ? "Log In" : "Sign Up"}</button>
        <div className="auth-divider" />
        <p className="muted" style={{ textAlign: "center", fontSize: "0.9rem" }}>
          {mode === "signin" ? "Don't have an account? " : "Already have an account? "}
          <button type="button" style={{ color: "#fff", fontWeight: 700, textDecoration: "underline" }} onClick={() => { setMode((m) => (m === "signin" ? "signup" : "signin")); setError(null); setConfirmEmail(null); }}>
            {mode === "signin" ? "Sign up for Spotify" : "Log in here"}
          </button>
        </p>
      </form>
    </div>
  );
}

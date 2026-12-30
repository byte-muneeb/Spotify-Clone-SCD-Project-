import { useEffect } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { LoadingSkeleton } from "./components/StateViews";
import { AlbumPage } from "./pages/AlbumPage";
import { ArtistPage } from "./pages/ArtistPage";
import { AuthPage } from "./pages/AuthPage";
import { BrowsePage } from "./pages/BrowsePage";
import { HomePage } from "./pages/HomePage";
import { JamLobbyPage } from "./pages/JamLobbyPage";
import { JamRoomPage } from "./pages/JamRoomPage";
import { LibraryPage } from "./pages/LibraryPage";
import { LikedSongsPage } from "./pages/LikedSongsPage";
import { PlaylistPage } from "./pages/PlaylistPage";
import { ProfilePage } from "./pages/ProfilePage";
import { SearchPage } from "./pages/SearchPage";
import { useAuthStore } from "./stores/authStore";

function ProtectedLayout() {
  const accessToken = useAuthStore((s) => s.accessToken);
  const initialized = useAuthStore((s) => s.initialized);
  if (!initialized) {
    return (
      <div style={{ padding: 32 }}>
        <LoadingSkeleton count={4} />
      </div>
    );
  }
  return accessToken ? <AppShell /> : <Navigate to="/auth" replace />;
}

export function App() {
  const initSession = useAuthStore((s) => s.initSession);

  useEffect(() => {
    void initSession();
  }, [initSession]);

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/auth" element={<AuthPage />} />
        <Route element={<ProtectedLayout />}>
          <Route path="/" element={<HomePage />} />
          <Route path="/browse" element={<BrowsePage />} />
          <Route path="/search" element={<SearchPage />} />
          <Route path="/library" element={<LibraryPage />} />
          <Route path="/liked" element={<LikedSongsPage />} />
          <Route path="/playlist/:id" element={<PlaylistPage />} />
          <Route path="/artist/:name" element={<ArtistPage />} />
          <Route path="/album/:id" element={<AlbumPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/jam" element={<JamLobbyPage />} />
          <Route path="/jam/:code" element={<JamRoomPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

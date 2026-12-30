import { Outlet } from "react-router-dom";
import { usePlayerStore } from "../stores/playerStore";
import { NowPlayingPanel } from "./NowPlayingPanel";
import { PlayerBar } from "./PlayerBar";
import { QueueDrawer } from "./QueueDrawer";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";

export function AppShell() {
  const nowPlayingOpen = usePlayerStore((s) => s.nowPlayingOpen);

  return (
    <div className={`app-grid${nowPlayingOpen ? " with-npv" : ""}`}>
      <TopBar />
      <Sidebar />
      <div className="main-area">
        <main className="page-scroll">
          <Outlet />
        </main>
      </div>
      {nowPlayingOpen && <NowPlayingPanel />}
      <PlayerBar />
      <QueueDrawer />
    </div>
  );
}

import { Link } from "react-router-dom";
import type { FollowedArtistRow, LikedTrackRow, PlayHistoryRow, Playlist } from "../types/playlist";
import type { Track } from "../types/track";
import { EmptyState } from "./StateViews";
import { TrackRow } from "./TrackRow";

export type LibraryTab = "playlists" | "likes" | "follows" | "history";

interface LibraryTabContentProps {
  tab: LibraryTab;
  playlists: Playlist[];
  likes: LikedTrackRow[];
  follows: FollowedArtistRow[];
  history: PlayHistoryRow[];
  onPlay: (track: Track) => void;
  onEnqueue: (track: Track) => void;
}

export function LibraryTabContent({
  tab, playlists, likes, follows, history, onPlay, onEnqueue,
}: LibraryTabContentProps) {
  if (tab === "playlists") {
    return playlists.length === 0 ? (
      <EmptyState title="No playlists yet" subtitle="Create your first playlist above." />
    ) : (
      <div className="card-grid">
        {playlists.map((pl) => (
          <Link key={pl.id} to={`/playlist/${pl.id}`} className="track-card">
            <div style={{ fontWeight: 700 }}>{pl.name}</div>
            <div className="muted truncate">{pl.description || "Playlist"}</div>
          </Link>
        ))}
      </div>
    );
  }
  if (tab === "likes") {
    return likes.length === 0 ? (
      <EmptyState title="No liked songs" subtitle="Tap the heart icon on any track." />
    ) : (
      <>
        {likes.map((row, idx) =>
          row.tracks ? (
            <TrackRow key={row.track_id} track={row.tracks} index={idx} isLiked onPlay={onPlay} onEnqueue={onEnqueue} />
          ) : null,
        )}
      </>
    );
  }
  if (tab === "follows") {
    return follows.length === 0 ? (
      <EmptyState title="No followed artists" subtitle="Visit an artist page to follow." />
    ) : (
      <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
        {follows.map((a) => (
          <Link key={a.artist_name} to={`/artist/${encodeURIComponent(a.artist_name)}`} className="chip">
            {a.artist_name}
          </Link>
        ))}
      </div>
    );
  }
  return history.length === 0 ? (
    <EmptyState title="No play history" subtitle="Played tracks appear here." />
  ) : (
    <>
      {history.map((row, idx) =>
        row.tracks ? (
          <TrackRow key={row.id} track={row.tracks} index={idx} onPlay={onPlay} onEnqueue={onEnqueue} />
        ) : null,
      )}
    </>
  );
}

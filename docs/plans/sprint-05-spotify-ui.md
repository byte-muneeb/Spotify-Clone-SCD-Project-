# Sprint 5 Blueprint — Full Spotify Web React + TypeScript UI (46 Files)

- **Linked Use Cases:** `UC-01`–`UC-12` (`FR-01`, `FR-04`, `FR-06`, `FR-07`, `FR-12`–`FR-22`, `NFR-01`, `NFR-05`, `NFR-06`)
- **CSE-301 Labs Satisfied:** Lab 5 (`<= 100` lines/file, strict TypeScript `no any`), Lab 8 (Client FIFO Queue UI & Playlist Undo/Redo UI), Lab 10 (Spotify Web fidelity, loading/empty/error states, destructive confirmation modals, WCAG AA contrast, keyboard shortcuts).
- **Verification Gate:** `npm run typecheck` (`tsc --noEmit`), `npm run lint` (`eslint src` with `max-lines: 100`, `no-explicit-any: error`), `check_limits.py`, and manual/Playwright smoke check.

---

## 1. Entry, Shell & Types (9 Files — All `<= 85` Lines)

| # | File Path | Single Responsibility | Exports / Key Elements | Line Budget | Verification |
| :-: | :--- | :--- | :--- | :---: | :--- |
| 1 | `frontend/index.html` | Root HTML shell mounting React `#root` with Spotify dark background. | `<div id="root">`, Vite module entry `/src/main.tsx` | `20` | `vite build` |
| 2 | `frontend/src/index.css` | Tailwind/CSS custom variables for WCAG AA Spotify palette and scrollbars. | `--bg-base: #121212`, `--bg-elevated: #181818`, `--accent: #1DB954`, focus rings | `75` | `vite build` |
| 3 | `frontend/src/main.tsx` | Mounts React `StrictMode` root into DOM. | `createRoot(...).render(<App />)` | `15` | `tsc`, `eslint` |
| 4 | `frontend/src/App.tsx` | Configures React Router routes, Auth guard, and persistent AppShell. | `App()` routing `/auth`, `/`, `/browse`, `/search`, `/library`, `/playlist/:id`, `/artist/:name`, `/album/:id`, `/profile` | `85` | `tsc`, `eslint` |
| 5 | `frontend/src/types/common.ts` | Shared API error, pagination, and async view state types. | `ApiError`, `AsyncStatus`, `PageResult<T>` | `45` | `tsc`, `eslint` |
| 6 | `frontend/src/types/auth.ts` | User profile and auth form DTO interfaces. | `UserProfile`, `ProfileUpdateInput`, `AuthSessionState` | `45` | `tsc`, `eslint` |
| 7 | `frontend/src/types/track.ts` | Canonical `Track`, `ArtistSummary`, `AlbumSummary`, `HomeShelves` types. | `Track`, `TrackFilterSpec`, `HomeShelves`, `SearchResultPayload` | `65` | `tsc`, `eslint` |
| 8 | `frontend/src/types/playlist.ts` | Playlist, track ordering, Undo/Redo flags, and ListeningStats types. | `Playlist`, `PlaylistDetail`, `ListeningStats`, `SearchHistoryItem` | `65` | `tsc`, `eslint` |
| 9 | `frontend/src/types/player.ts` | Player playback modes and FIFO queue state contracts. | `RepeatMode`, `PlayerState`, `QueueItem` | `45` | `tsc`, `eslint` |

---

## 2. Services, Stores & Hooks (12 Files — All `<= 85` Lines)

| # | File Path | Single Responsibility | Exports / Key Signatures | Line Budget | Verification |
| :-: | :--- | :--- | :--- | :---: | :--- |
| 10 | `frontend/src/services/supabaseClient.ts` | Initializes Supabase JS SDK with PKCE auth flow from `VITE_*` env vars. | `export const supabase` | `30` | `tsc`, `eslint` |
| 11 | `frontend/src/services/apiClient.ts` | Wraps `fetch` with Bearer JWT attachment, timeout, and typed `ApiError` parsing. | `apiRequest<T>(path: string, options?: RequestInit): Promise<T>` | `80` | `tsc`, `eslint` |
| 12 | `frontend/src/services/discoveryApi.ts` | Calls Home, Browse, Artist, Album, Search, Lazy-Cache, and Search History APIs. | `fetchHomeShelves()`, `browseTracks(...)`, `searchCatalog(...)`, `lazyCacheTrack(...)`, `fetchSearchHistory()`, `clearSearchHistory()` | `85` | `tsc`, `eslint` |
| 13 | `frontend/src/services/libraryApi.ts` | Calls Likes, Follows, Play History, and Listening Stats endpoints. | `toggleLikeTrack(...)`, `fetchLikedTracks()`, `toggleFollowArtist(...)`, `postPlayEvent(...)`, `fetchStats()` | `80` | `tsc`, `eslint` |
| 14 | `frontend/src/services/playlistApi.ts` | Calls Playlist CRUD, track add/remove/reorder, and Undo/Redo endpoints. | `fetchPlaylists()`, `createPlaylist(...)`, `reorderPlaylist(...)`, `undoPlaylist(...)`, `redoPlaylist(...)`, `deletePlaylist(...)` | `85` | `tsc`, `eslint` |
| 15 | `frontend/src/stores/authStore.ts` | Zustand store managing Supabase session, profile, and sign-out cleanup. | `useAuthStore` (`session`, `profile`, `initSession`, `signOut`) | `75` | `tsc`, `eslint` |
| 16 | `frontend/src/stores/queueStore.ts` | Zustand FIFO queue + shuffle/repeat + current track index state. | `useQueueStore` (`queue`, `enqueue`, `playNext`, `dequeueNext`, `removeAt`, `clearQueue`) | `85` | `tsc`, `eslint` |
| 17 | `frontend/src/stores/playerStore.ts` | Zustand playback status (`isPlaying`, `positionSec`, `durationSec`, `volume`, `muted`). | `usePlayerStore` (`playTrack`, `togglePlay`, `setPosition`, `setVolume`, `toggleMute`) | `75` | `tsc`, `eslint` |
| 18 | `frontend/src/hooks/useDualAudioEngine.ts` | Manages dual `<audio>` slots A/B, preloading next queued track near end. | `useDualAudioEngine()` returning `seekTo`, `audioError` | `85` | `tsc`, `eslint` |
| 19 | `frontend/src/hooks/usePlayerShortcuts.ts` | Binds global `Space`, arrow seek/volume, and `M` shortcuts outside inputs. | `usePlayerShortcuts(seekBy: (sec: number) => void)` | `55` | `tsc`, `eslint` |
| 20 | `frontend/src/hooks/useDebouncedValue.ts` | Generic `300ms` debounce hook for live multi-provider search input. | `useDebouncedValue<T>(value: T, delayMs: number): T` | `30` | `tsc`, `eslint` |
| 21 | `frontend/src/hooks/useAsyncResource.ts` | Reusable loading/empty/error + retry fetcher hook for pages. | `useAsyncResource<T>(loader: () => Promise<T>, deps: unknown[])` | `65` | `tsc`, `eslint` |

---

## 3. UI Components (16 Files — All `<= 85` Lines)

| # | File Path | Single Responsibility | Props / Features | Line Budget | Verification |
| :-: | :--- | :--- | :--- | :---: | :--- |
| 22 | `frontend/src/components/AppShell.tsx` | Spotify 3-zone grid: Sidebar, TopBar + Main Outlet, Persistent PlayerBar. | Renders `<Sidebar />`, `<TopBar />`, `<PlayerBar />`, `<QueueDrawer />` | `65` | `tsc`, `eslint` |
| 23 | `frontend/src/components/Sidebar.tsx` | Left navigation links (`Home`, `Search`, `Browse`, `Library`, `Jam Room`) + playlists. | Active link styling, responsive collapse | `75` | `tsc`, `eslint` |
| 24 | `frontend/src/components/TopBar.tsx` | History back/forward, quick search shortcut, and user profile menu. | Displays avatar/display name, Sign Out trigger | `65` | `tsc`, `eslint` |
| 25 | `frontend/src/components/StateViews.tsx` | Standard accessible `LoadingSkeleton`, `EmptyState`, and `ErrorBanner` components. | Consistent Lab 10 loading/empty/error + Retry UI | `75` | `tsc`, `eslint` |
| 26 | `frontend/src/components/ConfirmModal.tsx` | Accessible confirmation dialog for all destructive actions (delete/clear/kick). | `isOpen`, `title`, `message`, `confirmLabel`, `onConfirm`, `onCancel` | `65` | `tsc`, `eslint` |
| 27 | `frontend/src/components/TrackCard.tsx` | Square album-art card for Home/Browse shelves with hover Play CTA. | `track`, `onPlay`, `onOpenArtist` | `65` | `tsc`, `eslint` |
| 28 | `frontend/src/components/TrackRow.tsx` | Compact row with play, like heart, add-to-queue, and add-to-playlist menu. | `track`, `index`, `isLiked`, `onPlay`, `onToggleLike`, `onEnqueue` | `85` | `tsc`, `eslint` |
| 29 | `frontend/src/components/ShelfCarousel.tsx` | Horizontal shelf section rendering title and `TrackCard` grid/row. | `title`, `tracks`, `onPlayTrack` | `55` | `tsc`, `eslint` |
| 30 | `frontend/src/components/SearchFilters.tsx` | Genre, Mood, Provider (`all`/`audius`/`jamendo`), and max-duration filter bar. | `filters`, `onChange`, `onReset` | `80` | `tsc`, `eslint` |
| 31 | `frontend/src/components/SearchHistoryList.tsx` | Displays recent search chips with click-to-run, single delete, and Clear All modal. | `items`, `onSelectQuery`, `onDeleteItem`, `onClearAll` | `75` | `tsc`, `eslint` |
| 32 | `frontend/src/components/PlayerBar.tsx` | Bottom sticky bar composing `TrackInfo`, `PlaybackControls`, and `VolumeBar`. | Connects `useDualAudioEngine` & `usePlayerShortcuts` | `80` | `tsc`, `eslint` |
| 33 | `frontend/src/components/PlaybackControls.tsx` | Play/Pause, Prev/Next, Shuffle, Repeat, and scrubbable seek slider. | ARIA labels, formatted `mm:ss` elapsed/duration | `85` | `tsc`, `eslint` |
| 34 | `frontend/src/components/VolumeBar.tsx` | Mute toggle, volume slider, and Queue Drawer toggle button. | `volume`, `muted`, `onToggleMute`, `onToggleQueue` | `65` | `tsc`, `eslint` |
| 35 | `frontend/src/components/QueueDrawer.tsx` | Slide-over FIFO queue drawer showing Now Playing, Next Up, Remove, Clear. | Renders `useQueueStore` items cleanly | `80` | `tsc`, `eslint` |
| 36 | `frontend/src/components/PlaylistHeader.tsx` | Displays playlist cover, title, public/private badge, Undo/Redo, and Delete trigger. | `playlist`, `canUndo`, `canRedo`, `onUndo`, `onRedo`, `onDelete` | `85` | `tsc`, `eslint` |
| 37 | `frontend/src/components/CreatePlaylistModal.tsx` | Controlled modal form creating a new playlist with name, description, visibility. | Client validation + loading submit state | `80` | `tsc`, `eslint` |

---

## 4. Route Pages (9 Files — All `<= 85` Lines)

| # | File Path | Single Responsibility | Composed Hooks & Components | Line Budget | Verification |
| :-: | :--- | :--- | :--- | :---: | :--- |
| 38 | `frontend/src/pages/AuthPage.tsx` | Sign In / Sign Up form calling precheck lockout + Supabase PKCE auth. | Displays lockout `429` countdown & inline errors | `85` | `tsc`, `eslint` |
| 39 | `frontend/src/pages/HomePage.tsx` | Renders Trending, Genres, Recently Played, and Recommended shelves. | `useAsyncResource`, `ShelfCarousel`, `StateViews` | `75` | `tsc`, `eslint` |
| 40 | `frontend/src/pages/BrowsePage.tsx` | Displays genre category tiles and paginated genre track list. | `useAsyncResource`, `TrackRow`, `StateViews` | `80` | `tsc`, `eslint` |
| 41 | `frontend/src/pages/ArtistPage.tsx` | Renders artist header, Follow/Unfollow button, Play All, and tracks. | `useAsyncResource`, `TrackRow`, `libraryApi` | `80` | `tsc`, `eslint` |
| 42 | `frontend/src/pages/AlbumPage.tsx` | Renders album artwork, tracklist, total duration, and Play All button. | `useAsyncResource`, `TrackRow`, `StateViews` | `75` | `tsc`, `eslint` |
| 43 | `frontend/src/pages/SearchPage.tsx` | Debounced search across Supabase + Audius/Jamendo with filters & history. | `useDebouncedValue`, `SearchFilters`, `SearchHistoryList`, `TrackRow` | `85` | `tsc`, `eslint` |
| 44 | `frontend/src/pages/LibraryPage.tsx` | Tabbed view for Playlists, Liked Songs, Followed Artists, and Recent History. | `CreatePlaylistModal`, `ConfirmModal`, `TrackRow`, `StateViews` | `85` | `tsc`, `eslint` |
| 45 | `frontend/src/pages/PlaylistPage.tsx` | Playlist detail with track up/down reorder, remove, Undo/Redo, and delete confirm. | `PlaylistHeader`, `TrackRow`, `ConfirmModal`, `playlistApi` | `85` | `tsc`, `eslint` |
| 46 | `frontend/src/pages/ProfilePage.tsx` | Displays/edits profile name & avatar plus Personal Listening Stats cards. | `useAsyncResource`, `libraryApi`, `StateViews` | `85` | `tsc`, `eslint` |

*(Total Sprint 5 files: `4` shell/entry + `5` types + `5` services + `3` stores + `4` hooks + `16` components + `9` pages = **46 frontend files**, every single `.ts`/`.tsx` budgeted `<= 85` lines.)*

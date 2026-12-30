-- =============================================================================
-- Migration 001: Initial Spotify Web Clone & Live Synchronized Jam Room Schema
-- Audited against supabase-postgres-best-practices:
--   * No extensions installed in public schema (pg_catalog.gen_random_uuid())
--   * Explicit SET search_path = '' on all functions and triggers
--   * SECURITY DEFINER RLS helpers isolated in non-exposed private schema
--   * (SELECT auth.uid()) initPlan optimization & TO role clauses on all RLS
--   * Covering leading-column indexes on all 19 foreign keys
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. Non-Exposed Private Schema for Internal RLS Helper Functions
-- -----------------------------------------------------------------------------
CREATE SCHEMA IF NOT EXISTS private;
REVOKE ALL ON SCHEMA private FROM PUBLIC;
GRANT USAGE ON SCHEMA private TO authenticated, service_role;

-- -----------------------------------------------------------------------------
-- 2. Core Tables (12 Tables)
-- -----------------------------------------------------------------------------

-- 1. User Profiles (1:1 with auth.users)
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT NOT NULL,
    display_name TEXT NOT NULL CHECK (char_length(display_name) BETWEEN 2 AND 50),
    avatar_url TEXT NULL CHECK (avatar_url IS NULL OR avatar_url ~ '^https://'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Cached & Seeded Audio Tracks (Audius + Jamendo)
CREATE TABLE IF NOT EXISTS public.tracks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider TEXT NOT NULL CHECK (provider IN ('audius', 'jamendo')),
    provider_track_id TEXT NOT NULL,
    title TEXT NOT NULL CHECK (char_length(title) BETWEEN 1 AND 200),
    artist_name TEXT NOT NULL CHECK (char_length(artist_name) BETWEEN 1 AND 150),
    artist_id TEXT NOT NULL DEFAULT '',
    album_title TEXT NOT NULL DEFAULT 'Single',
    album_id TEXT NOT NULL DEFAULT '',
    genre TEXT NOT NULL DEFAULT 'Electronic',
    mood TEXT NOT NULL DEFAULT 'Chill',
    duration_ms INTEGER NOT NULL CHECK (duration_ms > 0 AND duration_ms <= 3600000),
    stream_url TEXT NOT NULL CHECK (stream_url ~ '^https://'),
    artwork_url TEXT NULL CHECK (artwork_url IS NULL OR artwork_url ~ '^https://'),
    play_count BIGINT NOT NULL DEFAULT 0 CHECK (play_count >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_tracks_provider_external UNIQUE (provider, provider_track_id)
);

-- 3. User Playlists
CREATE TABLE IF NOT EXISTS public.playlists (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    name TEXT NOT NULL CHECK (char_length(name) BETWEEN 1 AND 100),
    description TEXT NOT NULL DEFAULT '' CHECK (char_length(description) <= 500),
    is_public BOOLEAN NOT NULL DEFAULT FALSE,
    cover_url TEXT NULL CHECK (cover_url IS NULL OR cover_url ~ '^https://'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Playlist Track Join Table (Ordered 0..N-1)
CREATE TABLE IF NOT EXISTS public.playlist_tracks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    playlist_id UUID NOT NULL REFERENCES public.playlists(id) ON DELETE CASCADE,
    track_id UUID NOT NULL REFERENCES public.tracks(id) ON DELETE CASCADE,
    position INTEGER NOT NULL CHECK (position >= 0),
    added_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_playlist_track_unique UNIQUE (playlist_id, track_id),
    CONSTRAINT uq_playlist_position_unique UNIQUE (playlist_id, position)
);

-- 5. Liked Songs
CREATE TABLE IF NOT EXISTS public.liked_tracks (
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    track_id UUID NOT NULL REFERENCES public.tracks(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, track_id)
);

-- 6. Followed Artists
CREATE TABLE IF NOT EXISTS public.followed_artists (
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    artist_name TEXT NOT NULL CHECK (char_length(artist_name) BETWEEN 1 AND 150),
    artist_id TEXT NOT NULL DEFAULT '',
    provider TEXT NOT NULL DEFAULT 'audius' CHECK (provider IN ('audius', 'jamendo')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, artist_name)
);

-- 7. Listening Play History
CREATE TABLE IF NOT EXISTS public.play_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    track_id UUID NOT NULL REFERENCES public.tracks(id) ON DELETE CASCADE,
    duration_played_ms INTEGER NOT NULL CHECK (duration_played_ms >= 0),
    played_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 8. User Search History
CREATE TABLE IF NOT EXISTS public.search_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    query TEXT NOT NULL CHECK (char_length(query) BETWEEN 1 AND 120),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 9. Live Synchronized Jam Rooms (Bonus Feature)
CREATE TABLE IF NOT EXISTS public.jam_rooms (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    room_code CHAR(8) NOT NULL UNIQUE CHECK (room_code ~ '^[A-Z2-9]{8}$'),
    name TEXT NOT NULL CHECK (char_length(name) BETWEEN 2 AND 80),
    host_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    current_track_id UUID NULL REFERENCES public.tracks(id) ON DELETE SET NULL,
    is_playing BOOLEAN NOT NULL DEFAULT FALSE,
    position_sec DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (position_sec >= 0),
    playback_updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    allow_guest_queue BOOLEAN NOT NULL DEFAULT TRUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 10. Jam Room Participants (RBAC)
CREATE TABLE IF NOT EXISTS public.jam_participants (
    room_id UUID NOT NULL REFERENCES public.jam_rooms(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    role TEXT NOT NULL DEFAULT 'listener' CHECK (role IN ('host', 'co_host', 'listener')),
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (room_id, user_id)
);

-- 11. Jam Room Collaborative Queue & Voting
CREATE TABLE IF NOT EXISTS public.jam_queue (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    room_id UUID NOT NULL REFERENCES public.jam_rooms(id) ON DELETE CASCADE,
    track_id UUID NOT NULL REFERENCES public.tracks(id) ON DELETE CASCADE,
    added_by UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    vote_count INTEGER NOT NULL DEFAULT 0 CHECK (vote_count >= 0),
    voter_ids UUID[] NOT NULL DEFAULT '{}'::UUID[],
    position INTEGER NOT NULL CHECK (position >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 12. Jam Room Live Emoji Reactions
CREATE TABLE IF NOT EXISTS public.jam_reactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    room_id UUID NOT NULL REFERENCES public.jam_rooms(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    emoji TEXT NOT NULL CHECK (emoji IN ('🔥', '❤️', '🎧', '🙌', '✨', '🎵')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- -----------------------------------------------------------------------------
-- 3. Security-Hardened Helper & Trigger Functions (SET search_path = '')
-- -----------------------------------------------------------------------------

-- 3a. Automatic updated_at timestamp trigger function
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
    NEW.updated_at = pg_catalog.now();
    RETURN NEW;
END;
$$;

-- 3b. Auto-create profile row upon Supabase Auth signup
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_raw_name TEXT;
    v_display_name TEXT;
BEGIN
    v_raw_name := COALESCE(
        NULLIF(pg_catalog.btrim(NEW.raw_user_meta_data ->> 'display_name'), ''),
        pg_catalog.split_part(COALESCE(NEW.email, 'listener'), '@', 1)
    );
    v_display_name := pg_catalog.left(
        CASE
            WHEN pg_catalog.char_length(v_raw_name) < 2 THEN v_raw_name || '_user'
            ELSE v_raw_name
        END,
        50
    );
    INSERT INTO public.profiles (id, email, display_name)
    VALUES (NEW.id, COALESCE(NEW.email, ''), v_display_name)
    ON CONFLICT (id) DO NOTHING;
    RETURN NEW;
END;
$$;

-- 3c. Non-recursive Jam Room membership helper (bound to auth.uid() internally)
CREATE OR REPLACE FUNCTION private.is_jam_room_member(p_room_id UUID)
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = ''
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.jam_participants jp
        WHERE jp.room_id = p_room_id
          AND jp.user_id = (SELECT auth.uid())
    );
$$;

-- 3d. Non-recursive Jam Room role helper (bound to auth.uid() internally)
CREATE OR REPLACE FUNCTION private.get_jam_member_role(p_room_id UUID)
RETURNS TEXT
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = ''
AS $$
    SELECT jp.role
    FROM public.jam_participants jp
    WHERE jp.room_id = p_room_id
      AND jp.user_id = (SELECT auth.uid())
    LIMIT 1;
$$;

REVOKE ALL ON FUNCTION private.is_jam_room_member(UUID) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION private.is_jam_room_member(UUID) TO authenticated, service_role;

REVOKE ALL ON FUNCTION private.get_jam_member_role(UUID) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION private.get_jam_member_role(UUID) TO authenticated, service_role;

-- 3e. Prevent non-host users from escalating Jam Room roles directly
CREATE OR REPLACE FUNCTION public.prevent_jam_role_escalation()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_caller_role TEXT;
BEGIN
    IF CURRENT_USER IN ('service_role', 'postgres', 'supabase_admin') THEN
        RETURN NEW;
    END IF;
    IF NEW.role IS DISTINCT FROM OLD.role THEN
        v_caller_role := private.get_jam_member_role(OLD.room_id);
        IF v_caller_role IS DISTINCT FROM 'host' THEN
            RAISE EXCEPTION 'Only the Jam Room host may change member roles.';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

-- -----------------------------------------------------------------------------
-- 4. Triggers
-- -----------------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_profiles_updated_at ON public.profiles;
CREATE TRIGGER trg_profiles_updated_at
    BEFORE UPDATE ON public.profiles
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_tracks_updated_at ON public.tracks;
CREATE TRIGGER trg_tracks_updated_at
    BEFORE UPDATE ON public.tracks
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_playlists_updated_at ON public.playlists;
CREATE TRIGGER trg_playlists_updated_at
    BEFORE UPDATE ON public.playlists
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_jam_rooms_updated_at ON public.jam_rooms;
CREATE TRIGGER trg_jam_rooms_updated_at
    BEFORE UPDATE ON public.jam_rooms
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_on_auth_user_created ON auth.users;
CREATE TRIGGER trg_on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

DROP TRIGGER IF EXISTS trg_prevent_jam_role_escalation ON public.jam_participants;
CREATE TRIGGER trg_prevent_jam_role_escalation
    BEFORE UPDATE ON public.jam_participants
    FOR EACH ROW EXECUTE FUNCTION public.prevent_jam_role_escalation();

-- -----------------------------------------------------------------------------
-- 5. Performance & Covering Foreign-Key Indexes (All 19 FKs Covered)
-- -----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_tracks_genre ON public.tracks (genre);
CREATE INDEX IF NOT EXISTS idx_tracks_play_count ON public.tracks (play_count DESC);
CREATE INDEX IF NOT EXISTS idx_tracks_artist_name ON public.tracks (artist_name);
CREATE INDEX IF NOT EXISTS idx_tracks_album_id ON public.tracks (album_id);
CREATE INDEX IF NOT EXISTS idx_playlists_owner ON public.playlists (owner_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_playlist_tracks_order ON public.playlist_tracks (playlist_id, position);
CREATE INDEX IF NOT EXISTS idx_playlist_tracks_track_id ON public.playlist_tracks (track_id);
CREATE INDEX IF NOT EXISTS idx_liked_tracks_track_id ON public.liked_tracks (track_id);
CREATE INDEX IF NOT EXISTS idx_play_history_user_time ON public.play_history (user_id, played_at DESC);
CREATE INDEX IF NOT EXISTS idx_play_history_track_id ON public.play_history (track_id);
CREATE INDEX IF NOT EXISTS idx_search_history_user_time ON public.search_history (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_jam_rooms_active_code ON public.jam_rooms (room_code) WHERE is_active = TRUE;
CREATE INDEX IF NOT EXISTS idx_jam_rooms_host_id ON public.jam_rooms (host_id);
CREATE INDEX IF NOT EXISTS idx_jam_rooms_current_track_id ON public.jam_rooms (current_track_id);
CREATE INDEX IF NOT EXISTS idx_jam_participants_user_id ON public.jam_participants (user_id);
CREATE INDEX IF NOT EXISTS idx_jam_queue_room_order ON public.jam_queue (room_id, vote_count DESC, position ASC);
CREATE INDEX IF NOT EXISTS idx_jam_queue_track_id ON public.jam_queue (track_id);
CREATE INDEX IF NOT EXISTS idx_jam_queue_added_by ON public.jam_queue (added_by);
CREATE INDEX IF NOT EXISTS idx_jam_reactions_room_time ON public.jam_reactions (room_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_jam_reactions_user_id ON public.jam_reactions (user_id);

-- -----------------------------------------------------------------------------
-- 6. Row Level Security (100% of Public Tables — InitPlan Optimized)
-- -----------------------------------------------------------------------------
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tracks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.playlists ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.playlist_tracks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.liked_tracks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.followed_artists ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.play_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.search_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.jam_rooms ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.jam_participants ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.jam_queue ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.jam_reactions ENABLE ROW LEVEL SECURITY;

-- 1. profiles: authenticated members can view display profiles; self write/delete
CREATE POLICY profiles_select ON public.profiles
    FOR SELECT TO authenticated
    USING ((SELECT auth.uid()) IS NOT NULL);
CREATE POLICY profiles_insert ON public.profiles
    FOR INSERT TO authenticated
    WITH CHECK (id = (SELECT auth.uid()));
CREATE POLICY profiles_update ON public.profiles
    FOR UPDATE TO authenticated
    USING (id = (SELECT auth.uid()))
    WITH CHECK (id = (SELECT auth.uid()));
CREATE POLICY profiles_delete ON public.profiles
    FOR DELETE TO authenticated
    USING (id = (SELECT auth.uid()));

-- 2. tracks: public read-only music catalog; writes strictly via service_role
CREATE POLICY tracks_select ON public.tracks
    FOR SELECT TO anon, authenticated
    USING (TRUE);

-- 3. playlists: public playlists readable; owner has full CRUD
CREATE POLICY playlists_select ON public.playlists
    FOR SELECT TO anon, authenticated
    USING (is_public = TRUE OR owner_id = (SELECT auth.uid()));
CREATE POLICY playlists_insert ON public.playlists
    FOR INSERT TO authenticated
    WITH CHECK (owner_id = (SELECT auth.uid()));
CREATE POLICY playlists_update ON public.playlists
    FOR UPDATE TO authenticated
    USING (owner_id = (SELECT auth.uid()))
    WITH CHECK (owner_id = (SELECT auth.uid()));
CREATE POLICY playlists_delete ON public.playlists
    FOR DELETE TO authenticated
    USING (owner_id = (SELECT auth.uid()));

-- 4. playlist_tracks: inherits visibility/ownership from parent playlist
CREATE POLICY playlist_tracks_select ON public.playlist_tracks
    FOR SELECT TO anon, authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.playlists p
            WHERE p.id = playlist_id
              AND (p.is_public = TRUE OR p.owner_id = (SELECT auth.uid()))
        )
    );
CREATE POLICY playlist_tracks_insert ON public.playlist_tracks
    FOR INSERT TO authenticated
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.playlists p
            WHERE p.id = playlist_id AND p.owner_id = (SELECT auth.uid())
        )
    );
CREATE POLICY playlist_tracks_update ON public.playlist_tracks
    FOR UPDATE TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.playlists p
            WHERE p.id = playlist_id AND p.owner_id = (SELECT auth.uid())
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.playlists p
            WHERE p.id = playlist_id AND p.owner_id = (SELECT auth.uid())
        )
    );
CREATE POLICY playlist_tracks_delete ON public.playlist_tracks
    FOR DELETE TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.playlists p
            WHERE p.id = playlist_id AND p.owner_id = (SELECT auth.uid())
        )
    );

-- 5. liked_tracks: strict owner isolation
CREATE POLICY liked_tracks_select ON public.liked_tracks
    FOR SELECT TO authenticated
    USING (user_id = (SELECT auth.uid()));
CREATE POLICY liked_tracks_insert ON public.liked_tracks
    FOR INSERT TO authenticated
    WITH CHECK (user_id = (SELECT auth.uid()));
CREATE POLICY liked_tracks_delete ON public.liked_tracks
    FOR DELETE TO authenticated
    USING (user_id = (SELECT auth.uid()));

-- 6. followed_artists: strict owner isolation
CREATE POLICY followed_artists_select ON public.followed_artists
    FOR SELECT TO authenticated
    USING (user_id = (SELECT auth.uid()));
CREATE POLICY followed_artists_insert ON public.followed_artists
    FOR INSERT TO authenticated
    WITH CHECK (user_id = (SELECT auth.uid()));
CREATE POLICY followed_artists_delete ON public.followed_artists
    FOR DELETE TO authenticated
    USING (user_id = (SELECT auth.uid()));

-- 7. play_history: strict owner isolation
CREATE POLICY play_history_select ON public.play_history
    FOR SELECT TO authenticated
    USING (user_id = (SELECT auth.uid()));
CREATE POLICY play_history_insert ON public.play_history
    FOR INSERT TO authenticated
    WITH CHECK (user_id = (SELECT auth.uid()));
CREATE POLICY play_history_delete ON public.play_history
    FOR DELETE TO authenticated
    USING (user_id = (SELECT auth.uid()));

-- 8. search_history: strict owner isolation
CREATE POLICY search_history_select ON public.search_history
    FOR SELECT TO authenticated
    USING (user_id = (SELECT auth.uid()));
CREATE POLICY search_history_insert ON public.search_history
    FOR INSERT TO authenticated
    WITH CHECK (user_id = (SELECT auth.uid()));
CREATE POLICY search_history_delete ON public.search_history
    FOR DELETE TO authenticated
    USING (user_id = (SELECT auth.uid()));

-- 9. jam_rooms: active rooms discoverable by authenticated; host/co_host update
CREATE POLICY jam_rooms_select ON public.jam_rooms
    FOR SELECT TO authenticated
    USING (is_active = TRUE OR host_id = (SELECT auth.uid()));
CREATE POLICY jam_rooms_insert ON public.jam_rooms
    FOR INSERT TO authenticated
    WITH CHECK (host_id = (SELECT auth.uid()));
CREATE POLICY jam_rooms_update ON public.jam_rooms
    FOR UPDATE TO authenticated
    USING (
        host_id = (SELECT auth.uid())
        OR (SELECT private.get_jam_member_role(id)) IN ('host', 'co_host')
    )
    WITH CHECK (
        host_id = (SELECT auth.uid())
        OR (SELECT private.get_jam_member_role(id)) IN ('host', 'co_host')
    );
CREATE POLICY jam_rooms_delete ON public.jam_rooms
    FOR DELETE TO authenticated
    USING (host_id = (SELECT auth.uid()));

-- 10. jam_participants: room members view roster; self joins only as listener
CREATE POLICY jam_participants_select ON public.jam_participants
    FOR SELECT TO authenticated
    USING ((SELECT private.is_jam_room_member(room_id)));
CREATE POLICY jam_participants_insert ON public.jam_participants
    FOR INSERT TO authenticated
    WITH CHECK (
        user_id = (SELECT auth.uid())
        AND (
            role = 'listener'
            OR EXISTS (
                SELECT 1 FROM public.jam_rooms r
                WHERE r.id = room_id AND r.host_id = (SELECT auth.uid())
            )
        )
    );
CREATE POLICY jam_participants_update ON public.jam_participants
    FOR UPDATE TO authenticated
    USING (
        user_id = (SELECT auth.uid())
        OR (SELECT private.get_jam_member_role(room_id)) = 'host'
    )
    WITH CHECK (
        user_id = (SELECT auth.uid())
        OR (SELECT private.get_jam_member_role(room_id)) = 'host'
    );
CREATE POLICY jam_participants_delete ON public.jam_participants
    FOR DELETE TO authenticated
    USING (
        user_id = (SELECT auth.uid())
        OR (SELECT private.get_jam_member_role(room_id)) = 'host'
    );

-- 11. jam_queue: members read/vote; insert respects allow_guest_queue
CREATE POLICY jam_queue_select ON public.jam_queue
    FOR SELECT TO authenticated
    USING ((SELECT private.is_jam_room_member(room_id)));
CREATE POLICY jam_queue_insert ON public.jam_queue
    FOR INSERT TO authenticated
    WITH CHECK (
        added_by = (SELECT auth.uid())
        AND (SELECT private.is_jam_room_member(room_id))
        AND (
            (SELECT private.get_jam_member_role(room_id)) IN ('host', 'co_host')
            OR EXISTS (
                SELECT 1 FROM public.jam_rooms r
                WHERE r.id = room_id AND r.allow_guest_queue = TRUE
            )
        )
    );
CREATE POLICY jam_queue_update ON public.jam_queue
    FOR UPDATE TO authenticated
    USING ((SELECT private.is_jam_room_member(room_id)))
    WITH CHECK ((SELECT private.is_jam_room_member(room_id)));
CREATE POLICY jam_queue_delete ON public.jam_queue
    FOR DELETE TO authenticated
    USING (
        added_by = (SELECT auth.uid())
        OR (SELECT private.get_jam_member_role(room_id)) IN ('host', 'co_host')
    );

-- 12. jam_reactions: room members read, send own reactions, and delete own/host
CREATE POLICY jam_reactions_select ON public.jam_reactions
    FOR SELECT TO authenticated
    USING ((SELECT private.is_jam_room_member(room_id)));
CREATE POLICY jam_reactions_insert ON public.jam_reactions
    FOR INSERT TO authenticated
    WITH CHECK (
        user_id = (SELECT auth.uid())
        AND (SELECT private.is_jam_room_member(room_id))
    );
CREATE POLICY jam_reactions_delete ON public.jam_reactions
    FOR DELETE TO authenticated
    USING (
        user_id = (SELECT auth.uid())
        OR (SELECT private.get_jam_member_role(room_id)) = 'host'
    );

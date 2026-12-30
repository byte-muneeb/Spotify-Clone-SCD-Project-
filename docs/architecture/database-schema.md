# Database Schema & Row Level Security Design (Supabase PostgreSQL)

> **DESIGN SPECIFICATION ONLY (PHASE 1):** Do **NOT** execute this SQL or create migration files outside `docs/` until Phase 1 Architecture is approved and Sprint 1 begins via Supabase MCP.

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    profiles ||--o{ playlists : "owns"
    profiles ||--o{ liked_tracks : "likes"
    profiles ||--o{ followed_artists : "follows"
    profiles ||--o{ play_history : "listens"
    profiles ||--o{ search_history : "searches"
    profiles ||--o{ jam_rooms : "hosts"
    profiles ||--o{ jam_participants : "joins"
    profiles ||--o{ jam_queue : "queues"
    profiles ||--o{ jam_reactions : "reacts"

    tracks ||--o{ playlist_tracks : "included_in"
    tracks ||--o{ liked_tracks : "liked_by"
    tracks ||--o{ play_history : "played_in"
    tracks ||--o{ jam_rooms : "current_track"
    tracks ||--o{ jam_queue : "queued_in"

    playlists ||--o{ playlist_tracks : "contains"

    jam_rooms ||--o{ jam_participants : "has_members"
    jam_rooms ||--o{ jam_queue : "has_queue"
    jam_rooms ||--o{ jam_reactions : "has_reactions"
```

---

## 2. Helper Functions & Triggers

```sql
-- 1. Automatic updated_at timestamp maintenance
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

-- 2. Auto-create profile row upon Supabase Auth signup
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    INSERT INTO public.profiles (id, email, display_name)
    VALUES (
        NEW.id,
        COALESCE(NEW.email, ''),
        COALESCE(
            NULLIF(TRIM(NEW.raw_user_meta_data ->> 'display_name'), ''),
            SPLIT_PART(COALESCE(NEW.email, 'listener'), '@', 1)
        )
    )
    ON CONFLICT (id) DO NOTHING;
    RETURN NEW;
END;
$$;

-- 3. Non-recursive Jam Room membership helpers for RLS policies
CREATE OR REPLACE FUNCTION public.is_jam_room_member(
    p_room_id UUID,
    p_user_id UUID
)
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.jam_participants jp
        WHERE jp.room_id = p_room_id
          AND jp.user_id = p_user_id
    );
$$;

CREATE OR REPLACE FUNCTION public.get_jam_member_role(
    p_room_id UUID,
    p_user_id UUID
)
RETURNS TEXT
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT jp.role
    FROM public.jam_participants jp
    WHERE jp.room_id = p_room_id
      AND jp.user_id = p_user_id
    LIMIT 1;
$$;

-- 4. Prevent non-host users from escalating Jam Room roles directly
CREATE OR REPLACE FUNCTION public.prevent_jam_role_escalation()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_caller_role TEXT;
BEGIN
    IF auth.role() = 'service_role' THEN
        RETURN NEW;
    END IF;
    IF NEW.role IS DISTINCT FROM OLD.role THEN
        v_caller_role := public.get_jam_member_role(OLD.room_id, auth.uid());
        IF v_caller_role IS DISTINCT FROM 'host' THEN
            RAISE EXCEPTION 'Only the Jam Room host may change member roles.';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;
```

---

## 3. Core Tables DDL (12 Tables)

```sql
CREATE EXTENSION IF NOT EXISTS pgcrypto;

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
```

---

## 4. Triggers & Performance Indexes

```sql
-- Triggers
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

-- Performance Indexes
CREATE INDEX IF NOT EXISTS idx_tracks_genre ON public.tracks (genre);
CREATE INDEX IF NOT EXISTS idx_tracks_play_count ON public.tracks (play_count DESC);
CREATE INDEX IF NOT EXISTS idx_tracks_artist_name ON public.tracks (artist_name);
CREATE INDEX IF NOT EXISTS idx_tracks_album_id ON public.tracks (album_id);
CREATE INDEX IF NOT EXISTS idx_playlists_owner ON public.playlists (owner_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_playlist_tracks_order ON public.playlist_tracks (playlist_id, position);
CREATE INDEX IF NOT EXISTS idx_play_history_user_time ON public.play_history (user_id, played_at DESC);
CREATE INDEX IF NOT EXISTS idx_search_history_user_time ON public.search_history (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_jam_rooms_active_code ON public.jam_rooms (room_code) WHERE is_active = TRUE;
CREATE INDEX IF NOT EXISTS idx_jam_queue_room_order ON public.jam_queue (room_id, vote_count DESC, position ASC);
CREATE INDEX IF NOT EXISTS idx_jam_reactions_room_time ON public.jam_reactions (room_id, created_at DESC);
```

---

## 5. Complete Row Level Security (RLS) Policies (All 12 Tables)

```sql
-- Enable RLS on 100% of public tables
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

-- 1. profiles: self read/write; Jam co-participants can view display names
CREATE POLICY profiles_select ON public.profiles FOR SELECT
    USING (auth.uid() = id OR auth.role() = 'authenticated');
CREATE POLICY profiles_insert ON public.profiles FOR INSERT
    WITH CHECK (auth.uid() = id);
CREATE POLICY profiles_update ON public.profiles FOR UPDATE
    USING (auth.uid() = id) WITH CHECK (auth.uid() = id);
CREATE POLICY profiles_delete ON public.profiles FOR DELETE
    USING (auth.uid() = id);

-- 2. tracks: public/authenticated read-only; writes strictly via service_role
CREATE POLICY tracks_select ON public.tracks FOR SELECT
    USING (TRUE);

-- 3. playlists: owner full CRUD; authenticated/anon read public playlists
CREATE POLICY playlists_select ON public.playlists FOR SELECT
    USING (is_public = TRUE OR owner_id = auth.uid());
CREATE POLICY playlists_insert ON public.playlists FOR INSERT
    WITH CHECK (owner_id = auth.uid());
CREATE POLICY playlists_update ON public.playlists FOR UPDATE
    USING (owner_id = auth.uid()) WITH CHECK (owner_id = auth.uid());
CREATE POLICY playlists_delete ON public.playlists FOR DELETE
    USING (owner_id = auth.uid());

-- 4. playlist_tracks: inherits visibility/ownership from parent playlist
CREATE POLICY playlist_tracks_select ON public.playlist_tracks FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.playlists p
            WHERE p.id = playlist_id
              AND (p.is_public = TRUE OR p.owner_id = auth.uid())
        )
    );
CREATE POLICY playlist_tracks_insert ON public.playlist_tracks FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.playlists p
            WHERE p.id = playlist_id AND p.owner_id = auth.uid()
        )
    );
CREATE POLICY playlist_tracks_update ON public.playlist_tracks FOR UPDATE
    USING (
        EXISTS (
            SELECT 1 FROM public.playlists p
            WHERE p.id = playlist_id AND p.owner_id = auth.uid()
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.playlists p
            WHERE p.id = playlist_id AND p.owner_id = auth.uid()
        )
    );
CREATE POLICY playlist_tracks_delete ON public.playlist_tracks FOR DELETE
    USING (
        EXISTS (
            SELECT 1 FROM public.playlists p
            WHERE p.id = playlist_id AND p.owner_id = auth.uid()
        )
    );

-- 5. liked_tracks: strict owner isolation
CREATE POLICY liked_tracks_select ON public.liked_tracks FOR SELECT
    USING (user_id = auth.uid());
CREATE POLICY liked_tracks_insert ON public.liked_tracks FOR INSERT
    WITH CHECK (user_id = auth.uid());
CREATE POLICY liked_tracks_delete ON public.liked_tracks FOR DELETE
    USING (user_id = auth.uid());

-- 6. followed_artists: strict owner isolation
CREATE POLICY followed_artists_select ON public.followed_artists FOR SELECT
    USING (user_id = auth.uid());
CREATE POLICY followed_artists_insert ON public.followed_artists FOR INSERT
    WITH CHECK (user_id = auth.uid());
CREATE POLICY followed_artists_delete ON public.followed_artists FOR DELETE
    USING (user_id = auth.uid());

-- 7. play_history: strict owner isolation
CREATE POLICY play_history_select ON public.play_history FOR SELECT
    USING (user_id = auth.uid());
CREATE POLICY play_history_insert ON public.play_history FOR INSERT
    WITH CHECK (user_id = auth.uid());
CREATE POLICY play_history_delete ON public.play_history FOR DELETE
    USING (user_id = auth.uid());

-- 8. search_history: strict owner isolation
CREATE POLICY search_history_select ON public.search_history FOR SELECT
    USING (user_id = auth.uid());
CREATE POLICY search_history_insert ON public.search_history FOR INSERT
    WITH CHECK (user_id = auth.uid());
CREATE POLICY search_history_delete ON public.search_history FOR DELETE
    USING (user_id = auth.uid());

-- 9. jam_rooms: active rooms readable by authenticated users; host/co_host updates
CREATE POLICY jam_rooms_select ON public.jam_rooms FOR SELECT
    USING (auth.role() = 'authenticated' AND (is_active = TRUE OR host_id = auth.uid()));
CREATE POLICY jam_rooms_insert ON public.jam_rooms FOR INSERT
    WITH CHECK (host_id = auth.uid());
CREATE POLICY jam_rooms_update ON public.jam_rooms FOR UPDATE
    USING (
        host_id = auth.uid()
        OR public.get_jam_member_role(id, auth.uid()) IN ('host', 'co_host')
    )
    WITH CHECK (
        host_id = auth.uid()
        OR public.get_jam_member_role(id, auth.uid()) IN ('host', 'co_host')
    );
CREATE POLICY jam_rooms_delete ON public.jam_rooms FOR DELETE
    USING (host_id = auth.uid());

-- 10. jam_participants: members see roster; self joins ONLY as 'listener' (or host creates)
CREATE POLICY jam_participants_select ON public.jam_participants FOR SELECT
    USING (public.is_jam_room_member(room_id, auth.uid()));
CREATE POLICY jam_participants_insert ON public.jam_participants FOR INSERT
    WITH CHECK (
        user_id = auth.uid()
        AND (
            role = 'listener'
            OR EXISTS (
                SELECT 1 FROM public.jam_rooms r
                WHERE r.id = room_id AND r.host_id = auth.uid()
            )
        )
    );
CREATE POLICY jam_participants_update ON public.jam_participants FOR UPDATE
    USING (
        user_id = auth.uid()
        OR public.get_jam_member_role(room_id, auth.uid()) = 'host'
    )
    WITH CHECK (
        user_id = auth.uid()
        OR public.get_jam_member_role(room_id, auth.uid()) = 'host'
    );
CREATE POLICY jam_participants_delete ON public.jam_participants FOR DELETE
    USING (
        user_id = auth.uid()
        OR public.get_jam_member_role(room_id, auth.uid()) = 'host'
    );

-- 11. jam_queue: members read/vote; insert respects allow_guest_queue; host/co_host or owner deletes
CREATE POLICY jam_queue_select ON public.jam_queue FOR SELECT
    USING (public.is_jam_room_member(room_id, auth.uid()));
CREATE POLICY jam_queue_insert ON public.jam_queue FOR INSERT
    WITH CHECK (
        added_by = auth.uid()
        AND public.is_jam_room_member(room_id, auth.uid())
        AND (
            public.get_jam_member_role(room_id, auth.uid()) IN ('host', 'co_host')
            OR EXISTS (
                SELECT 1 FROM public.jam_rooms r
                WHERE r.id = room_id AND r.allow_guest_queue = TRUE
            )
        )
    );
CREATE POLICY jam_queue_update ON public.jam_queue FOR UPDATE
    USING (public.is_jam_room_member(room_id, auth.uid()))
    WITH CHECK (public.is_jam_room_member(room_id, auth.uid()));
CREATE POLICY jam_queue_delete ON public.jam_queue FOR DELETE
    USING (
        added_by = auth.uid()
        OR public.get_jam_member_role(room_id, auth.uid()) IN ('host', 'co_host')
    );

-- 12. jam_reactions: room members read & insert own reactions
CREATE POLICY jam_reactions_select ON public.jam_reactions FOR SELECT
    USING (public.is_jam_room_member(room_id, auth.uid()));
CREATE POLICY jam_reactions_insert ON public.jam_reactions FOR INSERT
    WITH CHECK (
        user_id = auth.uid()
        AND public.is_jam_room_member(room_id, auth.uid())
    );
```

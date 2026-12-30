-- =============================================================================
-- Migration 004: Allow self-row SELECT on jam_participants for INSERT/UPSERT
-- =============================================================================
ALTER POLICY jam_participants_select ON public.jam_participants
    USING (
        user_id = (SELECT auth.uid())
        OR (SELECT private.is_jam_room_member(room_id))
    );

-- =============================================================================
-- Migration 002: Revoke Direct RPC Execute on Trigger Functions
-- Remediates Supabase Security Advisor lints 0028 & 0029 by revoking PUBLIC,
-- anon, and authenticated EXECUTE grants on trigger functions in public schema.
-- PostgreSQL triggers still invoke these functions directly on DML events.
-- =============================================================================

REVOKE ALL ON FUNCTION public.handle_new_user()
    FROM PUBLIC, anon, authenticated;

REVOKE ALL ON FUNCTION public.prevent_jam_role_escalation()
    FROM PUBLIC, anon, authenticated;

REVOKE ALL ON FUNCTION public.set_updated_at()
    FROM PUBLIC, anon, authenticated;

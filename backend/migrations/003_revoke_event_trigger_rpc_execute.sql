-- =============================================================================
-- Migration 003: Revoke Direct RPC Execute on Event Trigger Function
-- Remediates Supabase Security Advisor lints 0028 & 0029 on the default
-- public.rls_auto_enable() event trigger function so anon/authenticated cannot
-- invoke it over /rest/v1/rpc while preserving DDL event trigger execution.
-- =============================================================================

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM pg_proc p
        JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public'
          AND p.proname = 'rls_auto_enable'
    ) THEN
        REVOKE ALL ON FUNCTION public.rls_auto_enable()
            FROM PUBLIC, anon, authenticated;
    END IF;
END;
$$;

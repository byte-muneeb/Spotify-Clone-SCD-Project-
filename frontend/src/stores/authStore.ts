import { create } from "zustand";
import { fetchProfile } from "../services/libraryApi";
import { supabase } from "../services/supabaseClient";
import type { AuthSessionState, UserProfile } from "../types/auth";

interface AuthActions {
  initSession: () => Promise<void>;
  refreshProfile: () => Promise<void>;
  setProfile: (profile: UserProfile | null) => void;
  signOut: () => Promise<void>;
}

let listenerBound = false;

export const useAuthStore = create<AuthSessionState & AuthActions>((set) => ({
  accessToken: null,
  userId: null,
  email: null,
  profile: null,
  initialized: false,

  initSession: async () => {
    const { data } = await supabase.auth.getSession();
    const sess = data.session;
    set({
      accessToken: sess?.access_token ?? null,
      userId: sess?.user.id ?? null,
      email: sess?.user.email ?? null,
      initialized: true,
    });
    if (sess) {
      await fetchProfile().then((profile) => set({ profile })).catch(() => set({ profile: null }));
    }
    if (!listenerBound) {
      listenerBound = true;
      supabase.auth.onAuthStateChange((_event, next) => {
        set({
          accessToken: next?.access_token ?? null,
          userId: next?.user.id ?? null,
          email: next?.user.email ?? null,
          profile: next ? undefined : null,
        });
        if (next) {
          void fetchProfile().then((profile) => set({ profile })).catch(() => {});
        }
      });
    }
  },

  refreshProfile: async () => {
    const profile = await fetchProfile();
    set({ profile });
  },

  setProfile: (profile) => set({ profile }),

  signOut: async () => {
    await supabase.auth.signOut();
    set({ accessToken: null, userId: null, email: null, profile: null });
  },
}));

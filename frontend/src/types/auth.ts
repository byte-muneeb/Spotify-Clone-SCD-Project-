export interface UserProfile {
  id: string;
  email: string;
  display_name: string;
  avatar_url: string | null;
}

export interface ProfileUpdateInput {
  display_name?: string;
  avatar_url?: string | null;
}

export interface AuthSessionState {
  accessToken: string | null;
  userId: string | null;
  email: string | null;
  profile: UserProfile | null;
  initialized: boolean;
}

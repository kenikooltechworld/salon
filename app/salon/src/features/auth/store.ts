import { createStore } from "@/lib/store";
import type { AuthState, Tenant, User } from "./types";

interface AuthStore extends AuthState {
  setSession: (user: User | null, tenant: Tenant | null) => void;
  clearSession: () => void;
  setInitialized: (initialized: boolean) => void;
  reset: () => void;
}

const initialState: AuthState = {
  user: null,
  tenant: null,
  isAuthenticated: false,
  initialized: false,
};

export const useAuthStore = createStore<AuthStore>(
  "auth-store",
  (set) => ({
    ...initialState,
    setSession: (user: User | null, tenant: Tenant | null) =>
      set({ user, tenant, isAuthenticated: !!user, initialized: true }),
    clearSession: () => set({ user: null, tenant: null, isAuthenticated: false, initialized: true }),
    setInitialized: (initialized: boolean) => set({ initialized }),
    reset: () => set(initialState),
  }),
  { persist: true }
);
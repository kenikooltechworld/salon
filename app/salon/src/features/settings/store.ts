import { createStore } from "@/lib/store";
import type { TenantSettingsData } from "./types";
import { normalizeTenantSettings } from "./service";

interface SettingsStore {
  settings: TenantSettingsData | null;
  setSettings: (settings: TenantSettingsData | null) => void;
}

export const useSettingsStore = createStore<SettingsStore>(
  "settings-store",
  (set) => ({
    settings: null,
    setSettings: (settings: TenantSettingsData | null) => set({ settings: settings ? normalizeTenantSettings(settings) : null }),
  }),
  { persist: true }
);
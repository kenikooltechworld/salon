import { create as zustandCreate } from "zustand";
import type { StateCreator } from "zustand";
import { persist, subscribeWithSelector } from "zustand/middleware";
import type { PersistOptions } from "zustand/middleware";

/**
 * createStore applies persistence by default. Non-persisted stores use
 * subscribeWithSelector for selector-based subscriptions.
 *
 * Usage:
 *   const useStore = createStore<MyState>("my-store", (set, get) => ({ ... }));
 *   const useTransientStore = createStore<MyState>("transient-store", creator, { persist: false });
 */
export function createStore<T extends object>(
  name: string,
  creator: StateCreator<T>,
  options: Omit<PersistOptions<T, Partial<T>>, "name"> & { persist?: boolean } = {}
) {
  const { persist: shouldPersist = true, ...persistOptions } = options;

  if (!shouldPersist) {
    return zustandCreate<T>()(subscribeWithSelector(creator));
  }

  const configuredPersistOptions: PersistOptions<T, Partial<T>> = {
    name,
    ...persistOptions,
  };

  return zustandCreate<T>()(persist(creator, configuredPersistOptions));
}
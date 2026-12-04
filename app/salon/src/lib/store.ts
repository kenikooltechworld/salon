import { create as zustandCreate, StateCreator } from "zustand";
import { persist, subscribeWithSelector } from "zustand/middleware";

/**
 * createStore: A wrapper around zustand.create that automatically applies:
 *  - subscribeWithSelector for selector memoization
 *  - persist middleware for localStorage persistence (opt-out via `persist: false`)
 *
 * Usage:
 *   const useStore = createStore("my-store", (set, get) => ({ ... }));
 *   // or with persist config:
 *   const useStore = createStore("my-store", { name: "my-store-storage }, (set, get) => ({ ... }));
 */
export function createStore<T extends object>(
  name: string,
  creator: StateCreator<T>,
  options: {
    persist?: boolean;
    storage?: Storage;
    partialize?: (state: T) => Partial<T>;
    [key: string]: any;
  } = {}
) {
  // Apply subscribeWithSelector for better selector performance
  const enhancedCreator = subscribeWithSelector(creator);

  // Apply persist middleware if requested (default: true for backward compat)
  if (options.persist === false) {
    return zustandCreate<T>(enhancedCreator);
  }

  const persistOptions: ConstructorParameters<typeof persist>[1] = {
    name,
    ...options,
  };

  return zustandCreate<T>()(
    persist(enhancedCreator, persistOptions)
  );
}
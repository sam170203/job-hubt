"use client";

import { useSyncExternalStore } from "react";

interface PaletteState {
  isOpen: boolean;
}

let state: PaletteState = { isOpen: false };
const listeners = new Set<() => void>();

function emit() {
  for (const l of listeners) l();
}

const store = {
  get: () => state,
  subscribe: (l: () => void) => {
    listeners.add(l);
    return () => listeners.delete(l);
  },
  open: () => {
    if (state.isOpen) return;
    state = { ...state, isOpen: true };
    emit();
  },
  close: () => {
    if (!state.isOpen) return;
    state = { ...state, isOpen: false };
    emit();
  },
  toggle: () => {
    state = { ...state, isOpen: !state.isOpen };
    emit();
  },
};

export function useCommandPalette<T>(selector: (s: typeof store) => T): T {
  useSyncExternalStore(
    store.subscribe,
    () => state.isOpen,
    () => false,
  );
  return selector(store);
}

export const commandPalette = store;

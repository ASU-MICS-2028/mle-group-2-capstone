import { useCallback, useEffect, useState } from "react";
import type { Bootstrap } from "./types";

const CACHE_KEY = "pw:bootstrap";

/** localStorage that never throws (private mode, blocked storage, quota). */
export function load<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}
export function save(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* storage unavailable: settings just won't persist */
  }
}

/** useState that persists to localStorage. */
export function useStored<T>(key: string, initial: T) {
  const [value, setValue] = useState<T>(() => load(key, initial));
  useEffect(() => save(key, value), [key, value]);
  return [value, setValue] as const;
}

async function fetchBootstrap(): Promise<Bootstrap> {
  if (import.meta.env.VITE_USE_FIXTURE === "1") {
    return (await import("../fixtures/bootstrap.json")).default as unknown as Bootstrap;
  }
  const res = await fetch(`${import.meta.env.VITE_API_URL ?? ""}/v1/bootstrap`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = (await res.json()) as Bootstrap;
  if (!Array.isArray(data?.crops) || !Array.isArray(data?.advice)) throw new Error("Bad payload");
  return data;
}

export type LoadState =
  | { status: "loading" }
  | { status: "ok"; data: Bootstrap; offline: boolean }
  | { status: "error" };

/** One request; on failure fall back to the last saved payload and flag it as offline. */
export function useBootstrap() {
  const [state, setState] = useState<LoadState>(() => {
    const cached = load<Bootstrap | null>(CACHE_KEY, null);
    return cached ? { status: "ok", data: cached, offline: false } : { status: "loading" };
  });

  const refresh = useCallback(() => {
    fetchBootstrap()
      .then((data) => {
        save(CACHE_KEY, data);
        setState({ status: "ok", data, offline: false });
      })
      .catch(() => {
        const cached = load<Bootstrap | null>(CACHE_KEY, null);
        setState(cached ? { status: "ok", data: cached, offline: true } : { status: "error" });
      });
  }, []);

  useEffect(refresh, [refresh]);
  return { state, refresh };
}

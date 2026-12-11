/** Which layout to show: "auto" picks by screen width; the others are forced. */
export type Mode = "auto" | "farmer" | "dashboard";
export type View = "farmer" | "dashboard";

export const MODE_HASH: Record<Mode, string> = { auto: "#/auto", farmer: "#/farmer", dashboard: "#/dashboard" };

/** The mode a hash forces (#/farmer, #/dashboard, #/auto), or null for ordinary routes. */
export function hashMode(hash: string): Mode | null {
  return (Object.keys(MODE_HASH) as Mode[]).find((m) => MODE_HASH[m] === hash) ?? null;
}

/** Stored values come from localStorage, so anything unexpected falls back to auto. */
export function asMode(v: unknown): Mode {
  return v === "farmer" || v === "dashboard" ? v : "auto";
}

/** A mode hash in the URL wins over the stored mode; auto means dashboard on wide screens. */
export function resolveView(mode: Mode, wide: boolean, hash: string): View {
  const m = hashMode(hash) ?? mode;
  return m === "auto" ? (wide ? "dashboard" : "farmer") : m;
}

/** How advice is explained: plain words (default) or the full numbers. */
export type Explain = "simple" | "technical";
export const EXPLAIN_KEY = "pw:explain";

/** Stored values come from localStorage, so anything unexpected falls back to simple. */
export function asExplain(v: unknown): Explain {
  return v === "technical" ? "technical" : "simple";
}

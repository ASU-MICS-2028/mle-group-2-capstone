import type { Advice, Crop, ModelVerdict } from "./types";

export type Verdict = "hold" | "sell" | "depends" | "none";

/** Combine the low- and high-storage-cost verdicts into one display verdict. */
export function verdictOf(low: ModelVerdict, high: ModelVerdict): Verdict {
  if (low === "none" || high === "none") return "none";
  return low === high ? low : "depends";
}

export const VERDICT_TEXT: Record<Verdict, { title: string; reason: string; pill: string }> = {
  hold: { title: "HOLD", reason: "Real chance of a big price jump, if storing is cheap", pill: "Hold" },
  sell: { title: "SELL", reason: "A rise is not likely enough to pay for storage", pill: "Sell" },
  depends: { title: "Depends on your storage costs", reason: "Hold only if your storage is cheap", pill: "Depends" },
  none: { title: "No hold advice", reason: "This crop spoils too fast to store for a month", pill: "None" },
};

/** User's monthly costs, each a fraction of the bag's value. */
export interface Costs {
  storage: number;
  spoilage: number;
  cash: number;
}

export const totalRate = (c: Costs) => c.storage + c.spoilage + c.cash;

/** Default split: the crop's low-scenario rate in three equal parts (the payload only has the total). */
export function defaultCosts(crop: Crop): Costs | null {
  if (!crop.cost_rate) return null;
  const third = Math.round((crop.cost_rate.low / 3) * 1000) / 1000;
  return { storage: third, spoilage: third, cash: third };
}

/**
 * "Your estimate": hold iff the expected rise covers the user's monthly cost.
 * Simpler than the model's tuned threshold. Null when the inputs are missing.
 */
export function customHold(pRise: number | null, riseGivenRise: number | null, userRate: number): boolean | null {
  if (pRise == null || riseGivenRise == null) return null;
  return pRise * riseGivenRise > userRate;
}

const ghs = (n: number) => `GHS ${Math.round(Math.abs(n)).toLocaleString("en-GH")}`;
const span = (a: number, b: number) => {
  const [lo, hi] = [Math.abs(a), Math.abs(b)].sort((x, y) => x - y);
  return lo === hi ? ghs(lo) : `${ghs(lo)}–${Math.round(hi).toLocaleString("en-GH")}`;
};

/** Plain-language net result of holding one bag, never shown as a "+gain" when it is a loss. */
export function netGainText(a: Pick<Advice, "net_gain_low" | "net_gain_high">): string | null {
  const { net_gain_low: lo, net_gain_high: hi } = a;
  if (lo == null || hi == null) return null;
  if (lo < 0 && hi < 0) return `Holding would cost about ${span(lo, hi)} more than selling, per bag`;
  if (lo >= 0 && hi >= 0) return `Holding could earn about ${span(lo, hi)} more per bag, after costs`;
  return `Holding: about ${ghs(Math.max(lo, hi))} gain with low costs, ${ghs(Math.min(lo, hi))} loss with high costs, per bag`;
}

export const money = (n: number | null) => (n == null ? "—" : `GHS ${n.toLocaleString("en-GH")}`);
export const range = (lo: number | null, hi: number | null, mid: number | null = null) =>
  lo == null || hi == null ? money(mid) : `GHS ${lo.toLocaleString("en-GH")}–${hi.toLocaleString("en-GH")}`;
export const pct = (f: number | null, digits = 0) => (f == null ? "—" : `${(f * 100).toFixed(digits)}%`);

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
/** "2023-07" -> "Jul 2023" (or "Jul" when short). */
export function monthLabel(ym: string, short = false): string {
  const [y, m] = ym.split("-");
  const name = MONTHS[Number(m) - 1] ?? ym;
  return short ? name : `${name} ${y}`;
}

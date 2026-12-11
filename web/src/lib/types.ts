// Shape of GET /v1/bootstrap, built by api/payload.py. Money is GHS per bag (bag_kg kg).
export type ModelVerdict = "hold" | "sell" | "none";
export type Scenario = "low" | "high";

export interface Crop {
  id: string;
  label: string;
  hold_advice: boolean;
  markets: string[];
  cost_rate: Record<Scenario, number> | null; // monthly holding cost, fraction of bag value
  rise_given_rise: number | null; // mean rise in months that rose >10%
}

export interface Advice {
  crop: string;
  market: string;
  region: string;
  price_now: number | null;
  forecast: number | null;
  range_low: number | null; // 80% range
  range_high: number | null;
  change: number | null; // fraction
  p_rise: number | null; // chance of a >10% rise
  verdict_low: ModelVerdict;
  verdict_high: ModelVerdict;
  hold_cost_low: number | null;
  hold_cost_high: number | null;
  net_gain_low: number | null; // forecast - price - holding cost, per bag
  net_gain_high: number | null;
  reasons: string[];
  data_warning: string | null; // suspect-data note from configs/config.yaml (D-7)
  suspect_from: string | null; // "YYYY-MM": chart shades from here (D-7)
  reliability_note: string | null; // thin-data note for Northern markets (fairness audit)
  explanation: string; // plain-English "why", checked against these numbers (api/explain.py)
  explanation_source: "llm" | "template";
}

export interface Bootstrap {
  version: number;
  data_as_of: string; // YYYY-MM
  advice_for: string; // YYYY-MM
  bag_kg: number;
  currency: string;
  thresholds: Record<Scenario, number>;
  crops: Crop[];
  advice: Advice[];
  history: Record<string, [string, number | null][]>; // "crop|market" -> [month, price]
}

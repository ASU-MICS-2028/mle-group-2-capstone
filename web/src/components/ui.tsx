import type { ReactNode } from "react";
import { ChevronDown, CropIcon, InfoIcon, WifiOff } from "../assets/icons";
import { monthLabel, VERDICT_TEXT, type Verdict } from "../lib/advice";
import type { Bootstrap, Crop } from "../lib/types";

export const Card = ({ className = "", children }: { className?: string; children: ReactNode }) => (
  <section className={`rounded-2xl border border-stone-200 p-4 shadow-sm ${className.includes("bg-") ? "" : "bg-white"} ${className}`}>{children}</section>
);

export const AsOf = ({ data }: { data: Bootstrap }) => (
  <p className="text-xs text-stone-500">
    Prices as of <strong className="font-semibold text-stone-700">{monthLabel(data.data_as_of)}</strong> · advice for{" "}
    <strong className="font-semibold text-stone-700">{monthLabel(data.advice_for)}</strong>
  </p>
);

const PILL: Record<Verdict, string> = {
  hold: "bg-green-100 text-green-800",
  sell: "bg-orange-100 text-orange-800",
  depends: "bg-amber-100 text-amber-900",
  none: "bg-stone-100 text-stone-600",
};
export const StatusPill = ({ v }: { v: Verdict }) => (
  <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${PILL[v]}`}>{VERDICT_TEXT[v].pill}</span>
);

/** Native select styled as a pill: accessible and tiny. */
export function Select({ label, value, options, onChange, className = "" }: {
  label: string; value: string; options: { value: string; label: string }[]; onChange: (v: string) => void; className?: string;
}) {
  return (
    <label className={`relative inline-flex ${className}`}>
      <span className="sr-only">{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value)}
        className="min-h-11 w-full cursor-pointer appearance-none rounded-full border border-stone-300 bg-white py-2 pl-4 pr-10 text-sm font-semibold text-stone-800 shadow-sm">
        {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
      <ChevronDown className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-stone-500" />
    </label>
  );
}

export const marketOptions = (markets: string[]) => markets.map((m) => ({ value: m, label: m }));

/** Crop chooser: square tiles on mobile, tab cards on desktop. */
export function CropPicker({ crops, value, onChange, variant }: {
  crops: Crop[]; value: string; onChange: (id: string) => void; variant: "tile" | "tab";
}) {
  return (
    <div role="radiogroup" aria-label="Crop" className={variant === "tile" ? "grid grid-cols-4 gap-2" : "flex flex-wrap gap-3"}>
      {crops.map((c) => {
        const on = c.id === value;
        const style = variant === "tile"
          ? `aspect-square flex-col justify-center gap-1 rounded-2xl border text-xs ${on ? "border-brand-900 bg-brand-900 text-white" : "border-stone-200 bg-white text-stone-700"}`
          : `min-w-36 gap-3 rounded-2xl border-2 px-4 py-3 text-sm ${on ? "border-green-600 bg-green-50 text-brand-900" : "border-stone-200 bg-white text-stone-700 hover:border-stone-300"}`;
        return (
          <button key={c.id} type="button" role="radio" aria-checked={on} onClick={() => onChange(c.id)}
            className={`flex min-h-11 items-center font-semibold shadow-sm ${style}`}>
            <CropIcon id={c.id} className={variant === "tile" ? "h-9 w-9" : "h-8 w-8"} />
            {c.label}
          </button>
        );
      })}
    </div>
  );
}

export function OfflineBanner({ data, onRetry }: { data: Bootstrap; onRetry: () => void }) {
  return (
    <div role="status" className="flex items-center gap-2 bg-amber-100 px-4 py-2 text-sm text-amber-950">
      <WifiOff className="h-5 w-5 shrink-0" />
      <span className="flex-1">Offline — showing saved advice from {monthLabel(data.data_as_of)}</span>
      <button type="button" onClick={onRetry} className="min-h-11 rounded-full px-3 font-semibold underline">Retry</button>
    </div>
  );
}

export function DataWarning({ text }: { text: string | null | undefined }) {
  if (!text) return null;
  return (
    <p role="note" className="flex items-start gap-2 rounded-xl bg-amber-50 px-3 py-2 text-sm text-amber-950 ring-1 ring-amber-200">
      <InfoIcon className="mt-0.5 h-4 w-4 shrink-0" /> {text}
    </p>
  );
}

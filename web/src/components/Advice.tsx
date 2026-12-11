import { useRef } from "react";
import { CheckIcon, ChevronRight, CloseIcon, InfoIcon } from "../assets/icons";
import type { Sel } from "../App";
import { customHold, money, monthLabel, pct, totalRate, verdictOf, type Costs, type Verdict } from "../lib/advice";
import type { Advice, Crop } from "../lib/types";

export const verdictFor = (crop: Crop, row: Advice | undefined): Verdict =>
  !crop.hold_advice || !row ? "none" : verdictOf(row.verdict_low, row.verdict_high);

/** Headline colours: HOLD green, SELL blue, depends amber, none grey. */
export const TONE: Record<Verdict, { text: string; tint: string; Icon: typeof CheckIcon }> = {
  hold: { text: "text-green-700", tint: "bg-green-50 text-green-800", Icon: CheckIcon },
  sell: { text: "text-blue-700", tint: "bg-blue-50 text-blue-800", Icon: CheckIcon },
  depends: { text: "text-amber-700", tint: "bg-amber-50 text-amber-900", Icon: InfoIcon },
  none: { text: "text-stone-600", tint: "bg-stone-100 text-stone-700", Icon: InfoIcon },
};

export const noHoldText = (crop: Crop) =>
  `${crop.label} spoils too quickly to store for a month (fresh roots last only days after harvest), so the model gives no hold advice. Sell when the price suits you.`;

export function Reliability() {
  return (
    <div className="space-y-2 text-sm text-stone-700">
      <h3 className="font-semibold text-stone-900">How reliable is this?</h3>
      <p>Tested on past data (walk-forward), the advice beat “always sell” in 5 of 5 test periods.</p>
      <p>On the sealed 2022–23 test year, during the inflation shock, the rise warning was close to random. Treat it with care.</p>
      <p>Prices are wholesale market prices. Farm-gate prices are lower.</p>
    </div>
  );
}

const ShowNumbers = ({ s }: { s: Sel }) => (
  <button type="button" onClick={() => s.setExplain("technical")}
    className="min-h-11 text-sm font-semibold text-brand-800 underline">Show the numbers</button>
);

const AiNote = ({ row }: { row: Advice }) =>
  row.explanation_source === "llm" ? <p className="text-xs text-stone-500">Written with AI, checked against the numbers.</p> : null;

/** Simple mode: the plain-English "why", the two prices that matter, and a way to the numbers. */
export function SimpleExplain({ s }: { s: Sel }) {
  const { data, row } = s;
  if (!row) return null;
  return (
    <div className="space-y-3">
      <p className="text-stone-800">{row.explanation}</p>
      <dl className="grid grid-cols-2 gap-3">
        <div>
          <dt className="text-xs text-stone-500">A {data.bag_kg}kg bag now ({monthLabel(data.data_as_of, true)})</dt>
          <dd className="font-bold text-stone-900">{money(row.price_now)}</dd>
        </div>
        <div>
          <dt className="text-xs text-stone-500">Likely next month ({monthLabel(data.advice_for, true)})</dt>
          <dd className="font-bold text-stone-900">about {money(row.forecast)}</dd>
        </div>
      </dl>
      <AiNote row={row} />
      <ShowNumbers s={s} />
    </div>
  );
}

/** "Why this advice?" row that opens a bottom sheet (native dialog: focus trap and Esc for free). */
export function WhyButton({ s }: { s: Sel }) {
  const { row } = s;
  const simple = s.explain === "simple" && row;
  const ref = useRef<HTMLDialogElement>(null);
  return (
    <>
      <button type="button" onClick={() => ref.current?.showModal()}
        className="flex min-h-12 w-full items-center justify-between rounded-2xl border border-stone-200 bg-white px-4 font-semibold text-stone-800 shadow-sm">
        Why this advice? <ChevronRight className="h-5 w-5 text-stone-500" />
      </button>
      <dialog ref={ref} aria-labelledby="why-title" onClick={(e) => e.target === ref.current && ref.current.close()}
        className="mx-auto mb-0 mt-auto w-full max-w-xl rounded-t-3xl bg-white p-0 backdrop:bg-black/40 lg:mb-auto lg:rounded-3xl">
        <div className="space-y-4 p-5 pb-8">
          <div className="flex items-center justify-between">
            <h2 id="why-title" className="text-lg font-bold">Why this advice?</h2>
            <button type="button" aria-label="Close" onClick={() => ref.current?.close()}
              className="grid h-11 w-11 place-items-center rounded-full hover:bg-stone-100"><CloseIcon className="h-5 w-5" /></button>
          </div>
          {simple ? (
            <>
              <p className="text-stone-800">{simple.explanation}</p>
              <p className="text-sm text-stone-700">This advice is a careful guess from past market prices. Prices can still surprise everyone.</p>
              <AiNote row={simple} />
              <ShowNumbers s={s} />
            </>
          ) : (
            <>
              {row?.reasons.length ? (
                <ul className="list-disc space-y-1 pl-5 text-stone-800">{row.reasons.map((r) => <li key={r}>{r}</li>)}</ul>
              ) : <p className="text-stone-600">No reasons available for this market.</p>}
              <Reliability />
            </>
          )}
        </div>
      </dialog>
    </>
  );
}

const SLIDERS: { key: keyof Costs; label: string }[] = [
  { key: "storage", label: "Storage" },
  { key: "spoilage", label: "Spoilage and pests" },
  { key: "cash", label: "Waiting for cash" },
];

/** Sliders for the user's own monthly costs (% of bag value). */
export function CostSliders({ costs, onChange }: { costs: Costs; onChange: (c: Costs | null) => void }) {
  return (
    <div className="space-y-3">
      {SLIDERS.map(({ key, label }) => (
        <label key={key} className="block">
          <span className="flex justify-between text-sm"><span>{label}</span><strong>{pct(costs[key], 1)} / month</strong></span>
          <input type="range" min={0} max={0.15} step={0.001} value={costs[key]} className="h-11 w-full"
            onChange={(e) => onChange({ ...costs, [key]: Number(e.target.value) })} />
        </label>
      ))}
      <div className="flex items-center justify-between text-sm">
        <span>Total: <strong>{pct(totalRate(costs), 1)} of bag value per month</strong></span>
        <button type="button" onClick={() => onChange(null)} className="min-h-11 px-2 font-semibold text-brand-800 underline">Reset</button>
      </div>
    </div>
  );
}

/** "Your estimate" from the user's costs, with the simpler-rule caveat. */
export function YourEstimate({ s }: { s: Sel }) {
  if (!s.costs) return null;
  const hold = customHold(s.row?.p_rise ?? null, s.crop.rise_given_rise, totalRate(s.costs));
  return (
    <div className="rounded-xl bg-stone-50 p-3">
      <p className="text-sm">Your estimate:{" "}
        <strong className={hold == null ? "" : hold ? "text-green-700" : "text-blue-700"}>
          {hold == null ? "not available" : hold ? "HOLD" : "SELL"}
        </strong>
      </p>
      {s.crop.rise_given_rise != null && (
        <p className="mt-1 text-xs text-stone-500">
          Hold if chance of rise ({pct(s.row?.p_rise ?? null)}) × typical rise when prices jump ({pct(s.crop.rise_given_rise)}) is
          more than your cost ({pct(totalRate(s.costs), 1)}). This is a simpler rule than the model’s official advice.
        </p>
      )}
    </div>
  );
}

export function CostExpander({ s }: { s: Sel }) {
  if (!s.costs) return null;
  return (
    <details className="group rounded-2xl border border-stone-200">
      <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between px-4 font-semibold text-stone-800">
        Use my own costs <ChevronRight className="h-5 w-5 text-stone-500 transition-transform group-open:rotate-90" />
      </summary>
      <div className="space-y-3 px-4 pb-4">
        <CostSliders costs={s.costs} onChange={s.setCosts} />
        <YourEstimate s={s} />
      </div>
    </details>
  );
}

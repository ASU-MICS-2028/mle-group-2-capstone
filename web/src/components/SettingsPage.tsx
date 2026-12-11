import type { Sel } from "../App";
import { monthLabel } from "../lib/advice";
import { MODE_HASH, type Explain, type Mode } from "../lib/view";
import { CostSliders, noHoldText, YourEstimate } from "./Advice";
import { AsOf, Card, CropPicker, marketOptions, Select } from "./ui";

const LAYOUTS: [Mode, string][] = [["auto", "Auto"], ["farmer", "Farmer view"], ["dashboard", "Dashboard"]];
const EXPLAINS: [Explain, string][] = [["simple", "Simple"], ["technical", "Technical"]];

export function SettingsPage({ s }: { s: Sel }) {
  const { data, crop } = s;
  const allMarkets = [...new Set(data.crops.flatMap((c) => c.markets))].sort();

  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-2xl font-extrabold text-stone-900 lg:text-3xl">Settings</h1>
        <AsOf data={data} />
      </header>

      <Card className="space-y-2">
        <h2 className="font-bold">Default market</h2>
        <Select label="Default market" value={s.savedMarket ?? s.market} options={marketOptions(allMarkets)} onChange={s.setMarket} className="w-full max-w-xs" />
        {s.savedMarket && !crop.markets.includes(s.savedMarket) && <p className="text-xs text-stone-500">Not every crop is priced in every market; for crops not priced there, we show the first market alphabetically.</p>}
      </Card>

      <Card className="space-y-3">
        <h2 className="font-bold">My storage costs</h2>
        <p className="text-sm text-stone-600">Monthly costs as a share of the bag’s value. Defaults add up to the model’s low-cost estimate for each crop.</p>
        <CropPicker crops={data.crops} value={crop.id} onChange={s.setCrop} variant="tab" />
        {s.costs ? (
          <>
            <CostSliders costs={s.costs} onChange={s.setCosts} />
            <YourEstimate s={s} />
          </>
        ) : <p className="rounded-xl bg-stone-100 p-3 text-sm text-stone-700">{noHoldText(crop)}</p>}
      </Card>

      <Card>
        <fieldset className="space-y-2">
          <legend className="font-bold">Explanations</legend>
          <p className="text-sm text-stone-600">Simple explains the advice in plain words. Technical shows all the numbers: price ranges, chance of a rise, costs and reasons.</p>
          <div className="flex flex-wrap gap-2">
            {EXPLAINS.map(([e, label]) => (
              <label key={e} className={`inline-flex min-h-11 cursor-pointer items-center rounded-full border px-4 text-sm font-semibold has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-brand-800 ${s.explain === e ? "border-brand-900 bg-brand-900 text-white" : "border-stone-300 bg-white text-stone-700"}`}>
                <input type="radio" name="explain" value={e} checked={s.explain === e} onChange={() => s.setExplain(e)} className="sr-only" />
                {label}
              </label>
            ))}
          </div>
        </fieldset>
      </Card>

      <Card className="space-y-2">
        <h2 className="font-bold">Layout</h2>
        <p className="text-sm text-stone-600">Auto shows the farmer view on phones and the dashboard on wide screens.</p>
        <nav aria-label="Layout" className="flex flex-wrap gap-2">
          {LAYOUTS.map(([m, label]) => (
            <a key={m} href={MODE_HASH[m]} aria-current={s.mode === m ? "true" : undefined}
              className={`inline-flex min-h-11 items-center rounded-full border px-4 text-sm font-semibold ${s.mode === m ? "border-brand-900 bg-brand-900 text-white" : "border-stone-300 bg-white text-stone-700"}`}>
              {label}
            </a>
          ))}
        </nav>
      </Card>

      <Card className="space-y-2 text-sm text-stone-700">
        <h2 className="text-base font-bold text-stone-900">About the data</h2>
        <p>Prices are monthly wholesale market prices from the World Food Programme (WFP), published on the Humanitarian Data Exchange (HDX), shown in GHS per {data.bag_kg}-kg bag.</p>
        <p>The latest prices are from {monthLabel(data.data_as_of)}, so the advice is for {monthLabel(data.advice_for)}. This is historical data, not today’s prices.</p>
        <p>Farm-gate prices are usually lower than these market prices.</p>
      </Card>
    </div>
  );
}

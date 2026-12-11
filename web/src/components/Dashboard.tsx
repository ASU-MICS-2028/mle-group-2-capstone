import { Storehouse } from "../assets/illustrations";
import type { Sel } from "../App";
import { money, range, netGainText, pct, VERDICT_TEXT } from "../lib/advice";
import { CostExpander, noHoldText, SimpleExplain, TONE, verdictFor, WhyButton } from "./Advice";
import { PriceChart } from "./PriceChart";
import { AsOf, Card, CropPicker, DataWarning, marketOptions, Select, StatusPill } from "./ui";

/** Desktop aggregator dashboard. */
export function Dashboard({ s }: { s: Sel }) {
  const { data, crop, market, row } = s;
  const v = verdictFor(crop, row);
  const tone = TONE[v];
  const simple = s.explain === "simple" && row;
  const rows = data.advice.filter((a) => a.crop === crop.id).sort((a, b) => a.market.localeCompare(b.market));

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold text-stone-900">Aggregator Dashboard</h1>
          <AsOf data={data} />
        </div>
        <Select label="Market" value={market} options={marketOptions(crop.markets)} onChange={s.setMarket} className="w-56" />
      </header>

      <CropPicker crops={data.crops} value={crop.id} onChange={s.setCrop} variant="tab" />

      <div className="grid gap-6 lg:grid-cols-5">
        <Card className="min-w-0 lg:col-span-3">
          <h2 className="text-lg font-bold">{crop.label} Price Outlook <span className="font-normal text-stone-500">· {market}</span></h2>
          <dl className="mt-3 flex flex-wrap gap-x-8 gap-y-2">
            <div><dt className="text-xs text-stone-500">Current</dt><dd className="text-2xl font-bold">{money(row?.price_now ?? null)}</dd></div>
            <div className="border-l border-stone-200 pl-8">
              <dt className="text-xs text-stone-500">Forecast (80% range)</dt>
              <dd className="text-2xl font-bold">
                {range(row?.range_low ?? null, row?.range_high ?? null, row?.forecast ?? null)}
              </dd>
            </div>
          </dl>
          <div className="mt-4">
            <PriceChart history={s.history} forecastMonth={data.advice_for} forecast={row?.forecast ?? null}
              low={row?.range_low ?? null} high={row?.range_high ?? null} suspectFrom={row?.suspect_from} height={260}
              label={`${crop.label} price per ${data.bag_kg}kg bag in ${market}, with next month's forecast range`} />
          </div>
          <p className="text-xs text-stone-500">GHS per {data.bag_kg}-kg bag, last 24 months. Dashed: forecast; shaded: 80% range; dotted: months with no recorded price. Amber: prices flagged as unreliable (D-7), not used to set the scale.</p>
        </Card>

        <Card className="flex flex-col gap-3 lg:col-span-2">
          <h2 className="text-lg font-bold">Recommendation</h2>
          <Storehouse className="mx-auto h-auto w-48" />
          <p className={`flex items-center gap-2 font-extrabold ${v === "hold" || v === "sell" ? "text-4xl" : "text-xl"} ${tone.text}`}>
            <tone.Icon className="h-8 w-8 shrink-0" /> {VERDICT_TEXT[v].title}
          </p>
          {simple ? <SimpleExplain s={s} /> : (
            <>
              <p className="text-sm text-stone-700">{v === "none" ? noHoldText(crop) : VERDICT_TEXT[v].reason}</p>
              {row && v !== "none" && <p className="text-sm font-semibold text-stone-800">{netGainText(row)}</p>}
              {row && <p className={`self-start rounded-full px-3 py-1 text-sm font-semibold ${tone.tint}`}>{pct(row.p_rise)} chance of &gt;10% rise</p>}
            </>
          )}
          <DataWarning text={row?.data_warning} />
          <DataWarning text={row?.reliability_note} />
          {!simple && <CostExpander s={s} />}
          <WhyButton s={s} />
        </Card>
      </div>

      <Card className="overflow-x-auto">
        <h2 className="mb-3 text-lg font-bold">Market Snapshot · {crop.label}</h2>
        <table className="w-full min-w-[640px] text-left text-sm">
          <thead className="text-xs uppercase text-stone-500">
            <tr><th className="py-2">Market</th><th>Region</th><th>Current price</th><th>Forecast</th><th>Chance of rise</th><th>Status</th></tr>
          </thead>
          <tbody>
            {rows.map((a) => (
              <tr key={a.market} onClick={() => s.setMarket(a.market)}
                className={`cursor-pointer border-t border-stone-100 hover:bg-stone-50 ${a.market === market ? "bg-green-50" : ""}`}>
                <td>
                  <button type="button" aria-pressed={a.market === market} onClick={(e) => { e.stopPropagation(); s.setMarket(a.market); }}
                    className="min-h-11 font-semibold text-stone-900">{a.market}</button>
                </td>
                <td>{a.region}</td>
                <td>{money(a.price_now)}</td>
                <td>{money(a.forecast)}</td>
                <td>{pct(a.p_rise)}</td>
                <td><StatusPill v={verdictFor(crop, a)} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}

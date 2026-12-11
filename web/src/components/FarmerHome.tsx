import { CropIcon, Logo, TrendUp } from "../assets/icons";
import { FarmerAvatar } from "../assets/illustrations";
import type { Sel } from "../App";
import { money, range, monthLabel, netGainText, pct, VERDICT_TEXT } from "../lib/advice";
import { CostExpander, noHoldText, SimpleExplain, TONE, verdictFor, WhyButton } from "./Advice";
import { PriceChart } from "./PriceChart";
import { AsOf, Card, CropPicker, DataWarning, marketOptions, Select } from "./ui";

function greeting() {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
}

/** Mobile farmer view. */
export function FarmerHome({ s }: { s: Sel }) {
  const { data, crop, market, row } = s;
  const v = verdictFor(crop, row);
  const tone = TONE[v];
  const net = row && v !== "none" ? netGainText(row) : null;
  const simple = s.explain === "simple" && row; // no row: nothing to explain, keep the standard card

  return (
    <div className="space-y-4">
      <header className="flex items-center justify-between gap-3">
        <Logo />
        <Select label="Market" value={market} options={marketOptions(crop.markets)} onChange={s.setMarket} className="max-w-[55%]" />
      </header>

      <div className="flex items-center gap-3">
        <FarmerAvatar className="h-14 w-14 shrink-0" />
        <div>
          <h1 className="text-xl font-bold text-stone-900">{greeting()}, Farmer!</h1>
          <AsOf data={data} />
        </div>
      </div>

      <CropPicker crops={data.crops} value={crop.id} onChange={s.setCrop} variant="tile" />

      <Card className={`space-y-4 ${v === "none" ? "bg-stone-100" : ""}`}>
        <div className="flex items-start gap-3">
          <CropIcon id={crop.id} className="h-12 w-12 shrink-0" />
          <div className="min-w-0 flex-1">
            <p className="text-xs font-medium text-stone-500">{crop.label} · {market}</p>
            <h2 className={`font-extrabold leading-tight ${v === "hold" || v === "sell" ? "text-3xl" : "text-xl"} ${tone.text}`}>
              {VERDICT_TEXT[v].title}
            </h2>
            {!simple && <p className="text-sm text-stone-700">{v === "none" ? noHoldText(crop) : VERDICT_TEXT[v].reason}</p>}
          </div>
          <tone.Icon className={`h-7 w-7 shrink-0 ${tone.text}`} />
        </div>
        {simple ? (
          <>
            <SimpleExplain s={s} />
            <DataWarning text={simple.data_warning} />
            <DataWarning text={simple.reliability_note} />
          </>
        ) : row && (
          <>
            <hr className="border-stone-200" />
            <dl className="grid grid-cols-2 gap-3">
              <div>
                <dt className="text-xs text-stone-500">Current ({monthLabel(data.data_as_of, true)})</dt>
                <dd className="font-bold text-stone-900">{money(row.price_now)} <span className="text-xs font-normal text-stone-500">/ {data.bag_kg}kg</span></dd>
              </div>
              <div>
                <dt className="text-xs text-stone-500">Next month ({monthLabel(data.advice_for, true)})</dt>
                <dd className="font-bold text-stone-900">
                  {range(row.range_low, row.range_high, row.forecast)}
                </dd>
                <dd className="text-xs text-stone-500">likely range (8 in 10)</dd>
              </div>
            </dl>
            <p className={`inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-sm font-semibold ${tone.tint}`}>
              <TrendUp className="h-4 w-4" /> {pct(row.p_rise)} chance of &gt;10% rise
            </p>
            {net && <p className="text-sm text-stone-700">{net}</p>}
            <DataWarning text={row.data_warning} />
            <DataWarning text={row.reliability_note} />
          </>
        )}
        {!simple && <CostExpander s={s} />}
      </Card>

      <WhyButton s={s} />

      <Card>
        <h2 className="mb-2 font-bold text-stone-900">{crop.label} price, last 2 years</h2>
        <PriceChart history={s.history} forecastMonth={data.advice_for} forecast={row?.forecast ?? null}
          low={row?.range_low ?? null} high={row?.range_high ?? null} suspectFrom={row?.suspect_from} width={360} height={210}
          label={`${crop.label} price per ${data.bag_kg}kg bag in ${market}, with next month's forecast range`} />
        <p className="mt-1 text-xs text-stone-500">GHS per {data.bag_kg}-kg bag. Dashed: forecast; shaded: likely range; dotted: months with no recorded price.</p>
      </Card>
    </div>
  );
}
